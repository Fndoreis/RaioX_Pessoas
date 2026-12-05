// Entrada das Functions do painel (PLAN T3.1; ARQUITETURA 7.1 e 9.3; RNF03; TESTS S-FN).
//
// Fica fora de functions/ para não virar rota. As rotas em functions/api/ só reexportam o que está aqui.
//
// Toda rota:
//  1. falha fechada se faltar configuração (503);
//  2. aceita só o método previsto (405) e, se for POST, só com Origin igual ao do painel (403);
//  3. valida o JWT do Cloudflare Access (Cf-Access-Jwt-Assertion): assinatura RS256 pelas chaves do time,
//     aud, iss, exp e nbf (401);
//  4. converte o e-mail do Access no apelido do sócio pela lista AUTORIZADOS (403 se não estiver nela).
//     O e-mail nunca sai daqui: não vai ao GitHub, ao log nem à resposta (DEC-032);
//  5. limita o tamanho do corpo (413) e dispara o workflow com um token só de actions:write (RN16).
//
// Variáveis da Function (cadastradas pelo sócio na Cloudflare; o agente nunca as vê):
//   ACCESS_TEAM_DOMAIN  ex.: "seu-time.cloudflareaccess.com"
//   ACCESS_AUD          a "Application Audience (AUD) Tag" do aplicativo do Access
//   AUTORIZADOS         secreta: JSON {"e-mail": "apelido", ...}
//   PAINEL_ORIGIN       ex.: "https://raiox.exemplo.com.br"
//   GITHUB_REPO         "dono/repositorio"
//   GITHUB_TOKEN        secreta: token fine-grained, só este repositório, só actions:write (T3.2)
//   GITHUB_REF          opcional; padrão "main"

const OBRIGATORIAS = ['ACCESS_TEAM_DOMAIN', 'ACCESS_AUD', 'AUTORIZADOS', 'PAINEL_ORIGIN', 'GITHUB_REPO', 'GITHUB_TOKEN'];
const RE_MES = /^\d{4}-(0[1-9]|1[0-2])$/;
const RE_TIME = /^[a-z0-9-]+\.cloudflareaccess\.com$/;
const RE_REPO = /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/;
const RE_APELIDO = /^[a-z0-9_-]{1,32}$/;
const RE_SHA = /^[0-9a-f]{64}$/;
const FOLGA = 60; // segundos de tolerância de relógio
const CACHE_CHAVES = 3600; // segundos

const enc = new TextEncoder();
const dec = new TextDecoder();
let cacheChaves = { time: null, ate: 0, chaves: [] };

export class Recusa extends Error {
  constructor(status, msg) {
    super(msg);
    this.status = status;
  }
}

export function resposta(status, corpo) {
  return new Response(JSON.stringify(corpo), {
    status,
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff' },
  });
}

// ---------- configuração ----------

export function lerConfig(env) {
  const falta = OBRIGATORIAS.filter((k) => typeof env?.[k] !== 'string' || !env[k].trim());
  if (falta.length) throw new Recusa(503, 'API sem configuração: falha fechada');
  let autorizados;
  try {
    autorizados = JSON.parse(env.AUTORIZADOS);
  } catch {
    throw new Recusa(503, 'API sem configuração: falha fechada');
  }
  if (!autorizados || typeof autorizados !== 'object' || Array.isArray(autorizados)) throw new Recusa(503, 'API sem configuração: falha fechada');
  const mapa = new Map();
  for (const [email, apelido] of Object.entries(autorizados)) {
    if (typeof apelido !== 'string' || !RE_APELIDO.test(apelido)) throw new Recusa(503, 'API sem configuração: falha fechada');
    mapa.set(email.trim().toLowerCase(), apelido);
  }
  if (!RE_TIME.test(env.ACCESS_TEAM_DOMAIN) || !RE_REPO.test(env.GITHUB_REPO) || !mapa.size) {
    throw new Recusa(503, 'API sem configuração: falha fechada');
  }
  let origem;
  try {
    origem = new URL(env.PAINEL_ORIGIN);
  } catch {
    throw new Recusa(503, 'API sem configuração: falha fechada');
  }
  if (origem.protocol !== 'https:' || origem.origin !== env.PAINEL_ORIGIN.replace(/\/$/, '')) {
    throw new Recusa(503, 'API sem configuração: falha fechada');
  }
  return {
    time: env.ACCESS_TEAM_DOMAIN,
    aud: env.ACCESS_AUD,
    autorizados: mapa,
    origem: origem.origin,
    repo: env.GITHUB_REPO,
    token: env.GITHUB_TOKEN,
    ref: env.GITHUB_REF || 'main',
  };
}

// ---------- JWT do Access ----------

function b64url(s) {
  if (!/^[A-Za-z0-9_-]*$/.test(s)) throw new Recusa(401, 'login inválido');
  const b = atob(s.replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - (s.length % 4)) % 4));
  return Uint8Array.from(b, (c) => c.charCodeAt(0));
}

async function chavesDoTime(time, buscar, agora) {
  if (cacheChaves.time === time && cacheChaves.ate > agora) return cacheChaves.chaves;
  const r = await buscar(`https://${time}/cdn-cgi/access/certs`);
  if (!r.ok) throw new Recusa(503, 'chaves do Access indisponíveis');
  const j = await r.json();
  const chaves = Array.isArray(j?.keys) ? j.keys.filter((k) => k.kty === 'RSA' && k.kid && k.n && k.e) : [];
  if (!chaves.length) throw new Recusa(503, 'chaves do Access indisponíveis');
  cacheChaves = { time, ate: agora + CACHE_CHAVES, chaves };
  return chaves;
}

export function limparCacheChaves() {
  cacheChaves = { time: null, ate: 0, chaves: [] };
}

export async function verificarJwt(token, cfg, { buscar = fetch, agora = Date.now() / 1000 } = {}) {
  if (typeof token !== 'string' || token.length > 8192) throw new Recusa(401, 'login do Access ausente');
  const partes = token.split('.');
  if (partes.length !== 3) throw new Recusa(401, 'login inválido');
  const [h, p, s] = partes;
  let cab, claims;
  try {
    cab = JSON.parse(dec.decode(b64url(h)));
    claims = JSON.parse(dec.decode(b64url(p)));
  } catch (e) {
    if (e instanceof Recusa) throw e;
    throw new Recusa(401, 'login inválido');
  }
  if (cab?.alg !== 'RS256' || typeof cab.kid !== 'string') throw new Recusa(401, 'login inválido');
  const jwk = (await chavesDoTime(cfg.time, buscar, agora)).find((k) => k.kid === cab.kid);
  if (!jwk) throw new Recusa(401, 'login inválido');
  const chave = await crypto.subtle.importKey('jwk', { kty: 'RSA', n: jwk.n, e: jwk.e, ext: true },
    { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
  const ok = await crypto.subtle.verify('RSASSA-PKCS1-v1_5', chave, b64url(s), enc.encode(`${h}.${p}`));
  if (!ok) throw new Recusa(401, 'login inválido');
  const auds = Array.isArray(claims.aud) ? claims.aud : [claims.aud];
  if (!auds.includes(cfg.aud)) throw new Recusa(401, 'login inválido');
  if (claims.iss !== `https://${cfg.time}`) throw new Recusa(401, 'login inválido');
  if (typeof claims.exp !== 'number' || claims.exp + FOLGA < agora) throw new Recusa(401, 'login expirado');
  if (typeof claims.nbf === 'number' && claims.nbf - FOLGA > agora) throw new Recusa(401, 'login inválido');
  return claims;
}

export async function identificar(request, cfg, opcoes) {
  const claims = await verificarJwt(request.headers.get('cf-access-jwt-assertion'), cfg, opcoes);
  const email = typeof claims.email === 'string' ? claims.email.trim().toLowerCase() : '';
  const apelido = cfg.autorizados.get(email);
  if (!apelido) throw new Recusa(403, 'usuário sem autorização para esta ação');
  return apelido;
}

// ---------- corpo ----------

export async function lerCorpo(request, limite) {
  const declarado = Number(request.headers.get('content-length') || 0);
  if (declarado > limite) throw new Recusa(413, `corpo acima de ${limite} bytes`);
  const bytes = new Uint8Array(await request.arrayBuffer());
  if (bytes.length > limite) throw new Recusa(413, `corpo acima de ${limite} bytes`);
  let corpo;
  try {
    corpo = JSON.parse(dec.decode(bytes));
  } catch {
    throw new Recusa(400, 'corpo não é JSON');
  }
  if (!corpo || typeof corpo !== 'object' || Array.isArray(corpo)) throw new Recusa(400, 'corpo precisa ser um objeto JSON');
  return corpo;
}

export function mes(v, vazioOk = false) {
  if (vazioOk && (v === undefined || v === '')) return '';
  if (typeof v !== 'string' || !RE_MES.test(v)) throw new Recusa(400, 'mes precisa ser AAAA-MM');
  return v;
}

// ---------- GitHub ----------

function cabecalhosGitHub(cfg) {
  return {
    authorization: `Bearer ${cfg.token}`,
    accept: 'application/vnd.github+json',
    'x-github-api-version': '2022-11-28',
    'user-agent': 'raiox-pf-painel',
  };
}

export async function disparar(cfg, workflow, inputs, buscar = fetch) {
  const url = `https://api.github.com/repos/${cfg.repo}/actions/workflows/${workflow}/dispatches`;
  const r = await buscar(url, {
    method: 'POST',
    headers: { ...cabecalhosGitHub(cfg), 'content-type': 'application/json' },
    body: JSON.stringify({ ref: cfg.ref, inputs }),
  });
  if (r.status < 200 || r.status >= 300) throw new Recusa(502, `o GitHub recusou o disparo (HTTP ${r.status})`);
}

export async function ultimosDisparos(cfg, buscar = fetch) {
  const r = await buscar(`https://api.github.com/repos/${cfg.repo}/actions/runs?per_page=10&event=workflow_dispatch`, {
    headers: cabecalhosGitHub(cfg),
  });
  if (!r.ok) throw new Recusa(502, `o GitHub não respondeu (HTTP ${r.status})`);
  const j = await r.json();
  return (j.workflow_runs || []).map((x) => ({
    workflow: x.name, status: x.status, conclusao: x.conclusion, criado_em: x.created_at, url: x.html_url,
  }));
}

// ---------- rotas ----------

// cada ação: método, limite do corpo, workflow e como montar os inputs a partir do corpo e do apelido
export const ACOES = {
  gerar: {
    metodo: 'POST', limite: 1024, workflow: 'ciclo-mensal.yml',
    inputs: (c) => ({ mes: mes(c.mes, true) }),
  },
  manual: {
    metodo: 'POST', limite: 64 * 1024, workflow: 'dados-manuais.yml',
    inputs: (c, apelido) => {
      if (!Array.isArray(c.registros) || !c.registros.length || c.registros.length > 20) {
        throw new Recusa(400, 'registros: lista de 1 a 20 itens');
      }
      return { mes: mes(c.mes), autor: apelido, registros: JSON.stringify(c.registros) };
    },
  },
  // I6 (T6.2–T6.5): o navegador só pede; tudo é validado de novo no workflow (raiox_pessoas/publicacao.py)
  assinar: {
    metodo: 'POST', limite: 32 * 1024, workflow: 'assinar.yml',
    inputs: (c, apelido) => {
      if (typeof c.texto !== 'string' || !c.texto.trim() || c.texto.length > 6000) throw new Recusa(400, 'texto: de 1 a 6000 caracteres');
      if (c.video !== undefined && (typeof c.video !== 'string' || c.video.length > 200)) throw new Recusa(400, 'video: link até 200 caracteres');
      return { mes: mes(c.mes), autor: apelido, texto: c.texto, video: c.video || '' };
    },
  },
  publicar: {
    metodo: 'POST', limite: 4 * 1024, workflow: 'publicar.yml',
    inputs: (c, apelido) => {
      if (typeof c.sha256_leitura !== 'string' || !RE_SHA.test(c.sha256_leitura)) throw new Recusa(400, 'sha256_leitura inválido');
      if (typeof c.video_confirmado !== 'boolean') throw new Recusa(400, 'video_confirmado: verdadeiro ou falso');
      const j = c.justificativas ?? {};
      if (!j || typeof j !== 'object' || Array.isArray(j) || Object.keys(j).length > 20) throw new Recusa(400, 'justificativas: objeto {id: texto}');
      return {
        mes: mes(c.mes), autor: apelido, sha256_leitura: c.sha256_leitura,
        video_confirmado: String(c.video_confirmado), justificativas: JSON.stringify(j),
      };
    },
  },
  erro: {
    metodo: 'POST', limite: 4 * 1024, workflow: 'registrar-erro.yml',
    inputs: (c, apelido) => {
      if (!c.registro || typeof c.registro !== 'object' || Array.isArray(c.registro)) throw new Recusa(400, 'registro: objeto');
      return { mes: mes(c.mes), autor: apelido, registro: JSON.stringify(c.registro) };
    },
  },
  rascunho: {
    metodo: 'POST', limite: 1024, workflow: 'rascunho.yml',
    inputs: (c) => ({ mes: mes(c.mes) }),
  },
  situacao: { metodo: 'GET' },
};

export function rota(nome, opcoes = {}) {
  const acao = ACOES[nome];
  return async ({ request, env }) => {
    try {
      const cfg = lerConfig(env);
      if (request.method !== acao.metodo) throw new Recusa(405, 'método não permitido');
      if (acao.metodo === 'POST' && request.headers.get('origin') !== cfg.origem) throw new Recusa(403, 'origem não permitida');
      const apelido = await identificar(request, cfg, opcoes);
      const buscar = opcoes.buscar || fetch;
      if (nome === 'situacao') return resposta(200, { disparos: await ultimosDisparos(cfg, buscar) });
      const corpo = await lerCorpo(request, acao.limite);
      await disparar(cfg, acao.workflow, acao.inputs(corpo, apelido), buscar);
      return resposta(202, { ok: true, por: apelido, workflow: acao.workflow });
    } catch (e) {
      if (e instanceof Recusa) {
        const r = resposta(e.status, { erro: e.message });
        if (e.status === 405) r.headers.set('allow', acao.metodo);
        return r;
      }
      return resposta(500, { erro: 'erro interno' }); // sem detalhes: nada de segredo ou e-mail em resposta
    }
  };
}
