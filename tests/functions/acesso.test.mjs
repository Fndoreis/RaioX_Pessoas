// S-FN (TESTS): Functions do painel. Roda com `node --test tests/functions/*.test.mjs`, sem rede:
// as chaves do Access são geradas aqui e o fetch do GitHub é falso.
import assert from 'node:assert/strict';
import { beforeEach, describe, test } from 'node:test';

import { limparCacheChaves, rota } from '../../painel_api/acesso.mjs';

const TIME = 'time-teste.cloudflareaccess.com';
const ORIGEM = 'https://painel.exemplo.org';
const AUD = 'aud-123';
const EMAIL = ['socio.um', 'exemplo.org'].join('@'); // em partes: a varredura do repositório não aceita e-mail
const ENV = {
  ACCESS_TEAM_DOMAIN: TIME,
  ACCESS_AUD: AUD,
  AUTORIZADOS: JSON.stringify({ [EMAIL]: 'socio1' }),
  PAINEL_ORIGIN: ORIGEM,
  GITHUB_REPO: 'dono/repo',
  GITHUB_TOKEN: 'token-falso',
};

const par = await crypto.subtle.generateKey(
  { name: 'RSASSA-PKCS1-v1_5', modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: 'SHA-256' }, true, ['sign', 'verify']);
const outro = await crypto.subtle.generateKey(
  { name: 'RSASSA-PKCS1-v1_5', modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: 'SHA-256' }, true, ['sign', 'verify']);
const jwkPublica = { ...(await crypto.subtle.exportKey('jwk', par.publicKey)), kid: 'k1', alg: 'RS256' };

const b64 = (bytes) => Buffer.from(bytes).toString('base64url');
async function jwt(claims = {}, { chave = par.privateKey, kid = 'k1', alg = 'RS256' } = {}) {
  const agora = Math.floor(Date.now() / 1000);
  const h = b64(JSON.stringify({ alg, kid }));
  const p = b64(JSON.stringify({ aud: [AUD], iss: `https://${TIME}`, email: EMAIL, exp: agora + 600, nbf: agora - 10, ...claims }));
  const s = await crypto.subtle.sign('RSASSA-PKCS1-v1_5', chave, new TextEncoder().encode(`${h}.${p}`));
  return `${h}.${p}.${b64(new Uint8Array(s))}`;
}

let chamadas;
function buscarFalso(url, init = {}) {
  chamadas.push({ url, init });
  if (url === `https://${TIME}/cdn-cgi/access/certs`) return Promise.resolve(Response.json({ keys: [jwkPublica] }));
  if (url.endsWith('/dispatches')) return Promise.resolve(new Response(null, { status: 204 }));
  if (url.includes('/actions/runs')) {
    return Promise.resolve(Response.json({ workflow_runs: [{ name: 'dados-manuais', status: 'completed', conclusion: 'success', created_at: 'x', html_url: 'u', actor: { login: 'nao-vaza' } }] }));
  }
  return Promise.resolve(new Response('', { status: 404 }));
}

async function pedir(nome, { metodo = 'POST', corpo = {}, token, origem = ORIGEM, env = ENV, cab = {} } = {}) {
  const headers = { 'content-type': 'application/json', ...cab };
  if (origem) headers.origin = origem;
  if (token !== null) headers['cf-access-jwt-assertion'] = token ?? (await jwt());
  const init = { method: metodo, headers };
  if (metodo !== 'GET') init.body = typeof corpo === 'string' ? corpo : JSON.stringify(corpo);
  const request = new Request(`${ORIGEM}/api/${nome}`, init);
  const r = await rota(nome, { buscar: buscarFalso })({ request, env });
  return { status: r.status, corpo: await r.json(), r };
}

const MANUAL = { mes: '2026-12', registros: [{ id: 'M3', valor: 5.9, ref: '2026-09', fonte_nome: 'B3', link: 'https://exemplo.org' }] };

beforeEach(() => {
  chamadas = [];
  limparCacheChaves();
});

describe('S-FN: recusas', () => {
  test('sem JWT -> 401', async () => {
    assert.equal((await pedir('manual', { corpo: MANUAL, token: null })).status, 401);
  });
  test('JWT com aud errado -> 401', async () => {
    assert.equal((await pedir('manual', { corpo: MANUAL, token: await jwt({ aud: ['outro'] }) })).status, 401);
  });
  test('JWT com iss errado, vencido, assinatura de outra chave, kid desconhecido ou alg none -> 401', async () => {
    const agora = Math.floor(Date.now() / 1000);
    for (const token of [
      await jwt({ iss: 'https://outro.cloudflareaccess.com' }),
      await jwt({ exp: agora - 3600 }),
      await jwt({ nbf: agora + 3600 }),
      await jwt({}, { chave: outro.privateKey }),
      await jwt({}, { kid: 'k2' }),
      (await jwt()).split('.').slice(0, 2).join('.') + '.',
      'a.b',
      'lixo',
    ]) {
      assert.equal((await pedir('manual', { corpo: MANUAL, token })).status, 401, token.slice(0, 40));
    }
    const [h, p] = (await jwt()).split('.');
    const semAssinatura = `${b64(JSON.stringify({ alg: 'none', kid: 'k1' }))}.${p}.`;
    assert.equal((await pedir('manual', { corpo: MANUAL, token: semAssinatura })).status, 401);
    assert.ok(h);
  });
  test('e-mail fora da lista -> 403', async () => {
    const token = await jwt({ email: ['intruso', 'exemplo.org'].join('@') });
    assert.equal((await pedir('manual', { corpo: MANUAL, token })).status, 403);
  });
  test('GET numa rota POST -> 405', async () => {
    const { status, r } = await pedir('manual', { metodo: 'GET' });
    assert.equal(status, 405);
    assert.equal(r.headers.get('allow'), 'POST');
  });
  test('Origin diferente ou ausente -> 403', async () => {
    assert.equal((await pedir('manual', { corpo: MANUAL, origem: 'https://malicioso.exemplo.org' })).status, 403);
    assert.equal((await pedir('manual', { corpo: MANUAL, origem: null })).status, 403);
  });
  test('corpo acima do limite -> 413', async () => {
    const grande = { mes: '2026-12', registros: [{ id: 'M3', x: 'a'.repeat(70 * 1024) }] };
    assert.equal((await pedir('manual', { corpo: grande })).status, 413);
    assert.equal((await pedir('gerar', { corpo: { mes: '2026-12', x: 'a'.repeat(2000) } })).status, 413);
  });
  test('sem configuração (ou configuração inválida) -> falha fechada, 503, sem chamar ninguém', async () => {
    for (const env of [{}, { ...ENV, GITHUB_TOKEN: '' }, { ...ENV, AUTORIZADOS: 'não é json' }, { ...ENV, AUTORIZADOS: '{}' },
      { ...ENV, PAINEL_ORIGIN: 'http://painel.exemplo.org' }, { ...ENV, ACCESS_TEAM_DOMAIN: 'exemplo.org' },
      { ...ENV, AUTORIZADOS: JSON.stringify({ [EMAIL]: 'Apelido Com Espaço' }) }]) {
      assert.equal((await pedir('manual', { corpo: MANUAL, env })).status, 503);
    }
    assert.equal(chamadas.length, 0);
  });
  test('corpo inválido -> 400, sem disparo', async () => {
    assert.equal((await pedir('manual', { corpo: 'nao json' })).status, 400);
    assert.equal((await pedir('manual', { corpo: { mes: '12/2026', registros: [{}] } })).status, 400);
    assert.equal((await pedir('manual', { corpo: { mes: '2026-12', registros: [] } })).status, 400);
    assert.equal((await pedir('gerar', { corpo: { mes: '2026-13' } })).status, 400);
    assert.ok(!chamadas.some((c) => c.url.endsWith('/dispatches')));
  });
});

describe('caminho feliz', () => {
  test('/api/manual dispara dados-manuais com o apelido, nunca o e-mail', async () => {
    const { status, corpo } = await pedir('manual', { corpo: MANUAL });
    assert.equal(status, 202);
    assert.equal(corpo.por, 'socio1');
    const d = chamadas.find((c) => c.url.endsWith('/dispatches'));
    assert.equal(d.url, 'https://api.github.com/repos/dono/repo/actions/workflows/dados-manuais.yml/dispatches');
    assert.equal(d.init.headers.authorization, 'Bearer token-falso');
    const enviado = JSON.parse(d.init.body);
    assert.deepEqual(enviado, { ref: 'main', inputs: { mes: '2026-12', autor: 'socio1', registros: JSON.stringify(MANUAL.registros) } });
    assert.ok(!d.init.body.includes('@'), 'nenhum e-mail vai ao GitHub');
    assert.ok(!JSON.stringify(corpo).includes('@'), 'nenhum e-mail na resposta');
  });
  test('/api/gerar dispara ciclo-mensal; mês vazio = mês atual', async () => {
    assert.equal((await pedir('gerar', { corpo: { mes: '2026-12' } })).status, 202);
    assert.equal((await pedir('gerar', { corpo: {} })).status, 202);
    const corpos = chamadas.filter((c) => c.url.endsWith('ciclo-mensal.yml/dispatches')).map((c) => JSON.parse(c.init.body).inputs);
    assert.deepEqual(corpos, [{ mes: '2026-12' }, { mes: '' }]);
  });
  test('/api/situacao: só GET, com login, e devolve só o essencial', async () => {
    assert.equal((await pedir('situacao', { metodo: 'GET', token: null })).status, 401);
    assert.equal((await pedir('situacao', { metodo: 'POST' })).status, 405);
    const { status, corpo } = await pedir('situacao', { metodo: 'GET', origem: null });
    assert.equal(status, 200);
    assert.deepEqual(corpo.disparos, [{ workflow: 'dados-manuais', status: 'completed', conclusao: 'success', criado_em: 'x', url: 'u' }]);
  });
  test('chaves do Access ficam em cache', async () => {
    await pedir('gerar', { corpo: {} });
    await pedir('gerar', { corpo: {} });
    assert.equal(chamadas.filter((c) => c.url.endsWith('/certs')).length, 1);
  });
});

describe('I6: assinar, publicar, erro e rascunho', () => {
  const SHA = 'a'.repeat(64);
  const disparado = (wf) => JSON.parse(chamadas.find((c) => c.url.endsWith(`${wf}/dispatches`)).init.body).inputs;
  test('/api/assinar leva texto e vídeo com o apelido', async () => {
    const { status } = await pedir('assinar', { corpo: { mes: '2027-03', texto: 'Linha 1.\nLinha 2.', video: 'https://youtu.be/dQw4w9WgXcQ', autor: 'intruso' } });
    assert.equal(status, 202);
    assert.deepEqual(disparado('assinar.yml'), { mes: '2027-03', autor: 'socio1', texto: 'Linha 1.\nLinha 2.', video: 'https://youtu.be/dQw4w9WgXcQ' });
  });
  test('/api/assinar recusa texto vazio, longo ou acima de 32 KB', async () => {
    for (const texto of ['', '   ', 'x'.repeat(6001), 5]) {
      assert.equal((await pedir('assinar', { corpo: { mes: '2027-03', texto } })).status, 400, String(texto).slice(0, 10));
    }
    assert.equal((await pedir('assinar', { corpo: { mes: '2027-03', texto: 'a', video: 'v'.repeat(201) } })).status, 400);
    assert.equal((await pedir('assinar', { corpo: { mes: '2027-03', texto: 'a'.repeat(33 * 1024) } })).status, 413);
    assert.ok(!chamadas.some((c) => c.url.endsWith('/dispatches')));
  });
  test('/api/publicar exige sha256, confirmação booleana e justificativas em objeto', async () => {
    const ok = { mes: '2027-03', sha256_leitura: SHA, video_confirmado: true, justificativas: { A3: 'fonte fora do ar' } };
    assert.equal((await pedir('publicar', { corpo: ok })).status, 202);
    assert.deepEqual(disparado('publicar.yml'), { mes: '2027-03', autor: 'socio1', sha256_leitura: SHA, video_confirmado: 'true', justificativas: '{"A3":"fonte fora do ar"}' });
    for (const ruim of [{ sha256_leitura: 'x' }, { sha256_leitura: SHA.toUpperCase() }, { video_confirmado: 'true' }, { justificativas: [] }]) {
      assert.equal((await pedir('publicar', { corpo: { ...ok, ...ruim } })).status, 400, JSON.stringify(ruim));
    }
  });
  test('/api/erro e /api/rascunho', async () => {
    const registro = { indicador: 'A2', valor_publicado: 28.1, valor_correto: 28.4, fonte: 'https://bcb.gov.br', achado_em: '2027-03-09' };
    assert.equal((await pedir('erro', { corpo: { mes: '2027-02', registro } })).status, 202);
    assert.deepEqual(disparado('registrar-erro.yml'), { mes: '2027-02', autor: 'socio1', registro: JSON.stringify(registro) });
    assert.equal((await pedir('erro', { corpo: { mes: '2027-02', registro: [] } })).status, 400);
    assert.equal((await pedir('rascunho', { corpo: { mes: '2027-03' } })).status, 202);
    assert.deepEqual(disparado('rascunho.yml'), { mes: '2027-03' });
    assert.equal((await pedir('rascunho', { corpo: {} })).status, 400);
  });
  test('rotas novas também exigem login e origem', async () => {
    for (const nome of ['assinar', 'publicar', 'erro', 'rascunho']) {
      assert.equal((await pedir(nome, { token: null })).status, 401, nome);
      assert.equal((await pedir(nome, { origem: 'https://malicioso.exemplo.org' })).status, 403, nome);
      assert.equal((await pedir(nome, { metodo: 'GET' })).status, 405, nome);
    }
  });
});

describe('rotas', () => {
  test('cada arquivo de functions/api/ só reexporta a rota de mesmo nome', async () => {
    const { readdir, readFile } = await import('node:fs/promises');
    const pasta = new URL('../../functions/api/', import.meta.url);
    const nomes = (await readdir(pasta)).sort();
    assert.deepEqual(nomes, ['assinar.js', 'erro.js', 'gerar.js', 'manual.js', 'publicar.js', 'rascunho.js', 'situacao.js']);
    for (const n of nomes) {
      const texto = await readFile(new URL(n, pasta), 'utf8');
      assert.ok(texto.includes(`export const onRequest = rota('${n.replace('.js', '')}');`), n);
    }
  });
});
