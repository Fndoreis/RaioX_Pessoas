"""IA em produção (I5: T5.1, T5.3–T5.5; ARQUITETURA 6; H07, H08, H09, H17; RN06, RN07, RN11, RN15).

Três chamadas, todas com saída estruturada, sem ferramentas e sem web:
- conferência da digitação (H07): valores digitados na camada manual + histórico -> alertas;
- checagem do mês (H08): fatos + até 15 meses de histórico -> alertas;
- rascunho (H09): fatos + checagem -> {veredito, texto, numeros_citados, indicadores_do_veredito}.

Contra injeção de prompt (ARQUITETURA 6.1, S-INJ): o prompt leva só o que `_seguro` aceita: ids da lista
fechada, números, unidades e estados do catálogo, meses AAAA-MM, códigos de fonte e de UF. Notas, nomes de
fonte, links e rótulos de planilha nunca entram.

Teto (RN11, ARQUITETURA 6.2): antes de cada chamada, o pior caso (entrada contada + folga + max_tokens, nas
duas tentativas: a do modelo e a do reserva) é somado ao acumulado de custos/AAAA-MM.json. Se passar do teto
em reais, a chamada não acontece. Depois, o custo real (`usage`) é gravado. Se a API falhar, a chamada sai com
aviso e o ciclo continua: o sócio escreve o texto (a IA nunca publica, RN06).

O transporte é injetável: os testes usam um falso, sem rede e sem chave. O real usa o SDK oficial `anthropic`.
"""

from __future__ import annotations

import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path

from . import numeros
from .config import RAIZ
from .ufs import UFS

PASTA_CUSTOS = RAIZ / "custos"
BETA_FALLBACK = "server-side-fallback-2026-07-01"
TIPOS_ALERTA = ["variacao_atipica", "incoerencia", "valor_suspeito", "defasagem", "serie_quebrada", "outro"]
LIMITES = {"mensagem": 400, "veredito": 300, "texto": 6000, "alertas": 30, "citados": 80}
ESTADOS = {"ok", "defasado", "indisponivel"}
NATUREZAS = {"R", "RP", "P"}
PERIODOS = {"mes", "trimestre", "12m"}
# Tipos dos alertas que o próprio ciclo gera (ciclo.py): vão ao prompt só o id e o tipo, nunca o detalhe
ALERTAS_CICLO = {"defasado", "variacao_atipica", "lacuna", "fonte_indisponivel", "fora_da_faixa", "sem_dados",
                 "grupo_pequeno", "fonte_desatualizada", "erro_de_fonte"}
RE_MES = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
RE_CODIGO = re.compile(r"^[A-Z][A-Z0-9_]{0,40}$")


class ErroIA(RuntimeError):
    """A chamada não aconteceu ou não deu resultado utilizável. O ciclo continua sem ela."""


class TetoExcedido(ErroIA):
    """O pior caso da chamada levaria o mês acima do teto (RN11)."""


# ---------------------------------------------------------------- teto (T5.3)

def _brl(usd: float, ia: dict) -> float:
    return usd * ia["cambio_brl_por_usd"]


def custo_usd(uso: list[dict], ia: dict) -> float:
    """Custo das tentativas de uma chamada. A do reserva ('fallback_message') vai ao preço do reserva."""
    total = 0.0
    for it in uso:
        preco = ia["preco_fallback_usd_por_milhao"] if it.get("tipo") == "fallback_message" else ia["preco_usd_por_milhao"]
        entrada = it.get("entrada", 0) + 1.25 * it.get("cache_escrita", 0) + 0.1 * it.get("cache_leitura", 0)
        total += (entrada * preco["entrada"] + it.get("saida", 0) * preco["saida"]) / 1e6
    return total


def pior_caso_usd(tokens_entrada: int, max_tokens: int, ia: dict) -> float:
    entrada = tokens_entrada + ia["margem_entrada"]
    return custo_usd([{"entrada": entrada, "saida": max_tokens},
                      {"tipo": "fallback_message", "entrada": entrada, "saida": max_tokens}], ia)


class Teto:
    """custos/AAAA-MM.json: o acumulado do mês do calendário (não o da edição)."""

    def __init__(self, ia: dict, pasta: Path = PASTA_CUSTOS, agora: datetime | None = None):
        self.ia, self.pasta = ia, pasta
        self.agora = agora
        self.mes = (agora or datetime.now(UTC)).strftime("%Y-%m")
        self.arquivo = pasta / f"{self.mes}.json"

    def _quando(self) -> str:
        return (self.agora or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def ler(self) -> dict:
        if self.arquivo.exists():
            dados = json.loads(self.arquivo.read_text(encoding="utf-8"))
            if dados.get("mes") != self.mes or not isinstance(dados.get("chamadas"), list):
                raise ErroIA(f"{self.arquivo.name}: arquivo de custos inválido")
            return dados
        return {"mes": self.mes, "chamadas": []}

    def total_brl(self) -> float:
        return round(sum(c.get("custo_brl", 0) for c in self.ler()["chamadas"]), 4)

    def _anotar(self, registro: dict) -> None:
        dados = self.ler()
        dados["chamadas"].append({"quando": self._quando(), **registro})
        dados.update({"teto_brl": self.ia["teto_brl"], "cambio_brl_por_usd": self.ia["cambio_brl_por_usd"],
                      "cambio_data": self.ia.get("cambio_data"),
                      "total_brl": round(sum(c.get("custo_brl", 0) for c in dados["chamadas"]), 4)})
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.arquivo.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    def reservar(self, tipo: str, edicao: str, tokens_entrada: int, max_tokens: int) -> float:
        """Pior caso em R$. Se o mês passaria do teto, anota a recusa e levanta TetoExcedido."""
        pior = round(_brl(pior_caso_usd(tokens_entrada, max_tokens, self.ia), self.ia), 4)
        acumulado = self.total_brl()
        if acumulado + pior > self.ia["teto_brl"]:
            self._anotar({"tipo": tipo, "edicao": edicao, "pior_caso_brl": pior, "custo_brl": 0,
                          "situacao": "bloqueada_pelo_teto"})
            raise TetoExcedido(f"teto de IA: R$ {acumulado:.2f} gastos no mês + pior caso R$ {pior:.2f} "
                               f"passaria de R$ {self.ia['teto_brl']:.2f} (RN11)")
        return pior

    def registrar(self, tipo: str, edicao: str, pior: float, uso: list[dict] | None, situacao: str) -> float:
        """Soma o custo real; sem `usage` (falha no meio), soma o pior caso e marca como estimado."""
        if uso:
            custo, como = round(_brl(custo_usd(uso, self.ia), self.ia), 4), "real"
        else:
            custo, como = pior, "estimado"
        reg = {"tipo": tipo, "edicao": edicao, "pior_caso_brl": pior, "custo_brl": custo, "custo": como,
               "situacao": situacao}
        if uso:
            reg["tokens"] = {"entrada": sum(i.get("entrada", 0) for i in uso), "saida": sum(i.get("saida", 0) for i in uso),
                             "tentativas": len(uso)}
        self._anotar(reg)
        return custo


# ---------------------------------------------------------------- transporte (T5.1)

class TransporteAnthropic:
    """API da Anthropic pelo SDK oficial. A chave vem de ANTHROPIC_API_KEY (segredo do GitHub, T5.2)."""

    def __init__(self, ia: dict):
        self.ia = ia
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise ErroIA("sem ANTHROPIC_API_KEY: o sócio cadastra a chave como segredo do GitHub (T5.2)")
        try:
            import anthropic
        except ImportError as e:
            raise ErroIA("pacote 'anthropic' não instalado (requirements.txt)") from e
        self._sdk = anthropic
        self.cliente = anthropic.Anthropic(timeout=600.0, max_retries=2)

    def _erro(self, e: Exception) -> ErroIA:
        a = self._sdk
        if isinstance(e, a.RateLimitError):
            return ErroIA("limite de uso da API (429); tente mais tarde")
        if isinstance(e, a.AuthenticationError):
            return ErroIA("chave da API recusada (401)")
        if isinstance(e, a.APIStatusError):
            return ErroIA(f"API respondeu {e.status_code}")
        if isinstance(e, a.APIConnectionError):
            return ErroIA("sem conexão com a API")
        return ErroIA(f"{type(e).__name__}")

    def contar(self, pedido: dict) -> int:
        try:
            r = self.cliente.messages.count_tokens(model=pedido["modelo"], system=pedido["sistema"],
                                                   messages=[{"role": "user", "content": pedido["usuario"]}])
        except self._sdk.APIError as e:
            raise self._erro(e) from e
        return int(r.input_tokens)

    def enviar(self, pedido: dict) -> dict:
        try:
            r = self.cliente.beta.messages.create(
                model=pedido["modelo"],
                max_tokens=pedido["max_tokens"],
                betas=[BETA_FALLBACK],
                fallbacks=self.ia.get("fallbacks", "default"),
                output_config={"effort": self.ia["esforco"],
                               "format": {"type": "json_schema", "schema": pedido["esquema"]}},
                system=pedido["sistema"],
                messages=[{"role": "user", "content": pedido["usuario"]}],
            )
        except self._sdk.APIError as e:
            raise self._erro(e) from e
        uso = []
        for it in getattr(r.usage, "iterations", None) or [r.usage]:
            uso.append({"tipo": getattr(it, "type", "message"), "entrada": getattr(it, "input_tokens", 0) or 0,
                        "saida": getattr(it, "output_tokens", 0) or 0,
                        "cache_escrita": getattr(it, "cache_creation_input_tokens", 0) or 0,
                        "cache_leitura": getattr(it, "cache_read_input_tokens", 0) or 0})
        texto = next((b.text for b in r.content if getattr(b, "type", "") == "text"), "")
        return {"stop_reason": r.stop_reason, "texto": texto, "uso": uso, "modelo": r.model}


# ---------------------------------------------------------------- entrada segura (S-INJ)

def permitidos(cfg: dict) -> set[str]:
    ind = cfg["indicadores"]
    return (set(ind["indicadores"]) | set(ind["por_uf"]) | {"A7_PERFIL", "ADULTOS"} | set(ind["unidades"])
            | {f["id"] for f in ind["faixas_renda"]} | set(UFS) | ESTADOS | NATUREZAS | PERIODOS | set(TIPOS_ALERTA) | ALERTAS_CICLO)


CHAVES_PROMPT = {"id", "valor", "unidade", "ref", "ref_inicio", "estado", "natureza", "var", "serie", "periodo", "fonte",
                 "base_ipca", "edicao", "fatos", "por_uf", "por_renda", "brasil", "valores", "faixas", "faixa",
                 "historico", "alertas", "tipo", "digitados", "ids_registro"}


def _seguro(obj, ok: set[str], onde: str = "entrada") -> None:
    """Toda string do que vai ao prompt é de uma lista fechada, um mês ou um código de fonte."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            _seguro(k, ok | CHAVES_PROMPT, onde)
            _seguro(v, ok, f"{onde}.{k}")
    elif isinstance(obj, list):
        for x in obj:
            _seguro(x, ok, onde)
    elif isinstance(obj, str):
        if obj not in ok and not RE_MES.match(obj) and not RE_CODIGO.match(obj):
            raise ErroIA(f"S-INJ: texto fora da lista fechada em {onde}")
    elif obj is not None and not isinstance(obj, (int, float)):
        raise ErroIA(f"S-INJ: tipo {type(obj).__name__} em {onde}")


CHAVES_FATO = ("id", "valor", "unidade", "ref", "ref_inicio", "estado", "natureza", "fonte", "base_ipca")


def fato_limpo(f: dict) -> dict:
    out = {k: f[k] for k in CHAVES_FATO if k in f}
    if "var" in f:
        out["var"] = {k: f["var"][k] for k in ("valor", "unidade", "periodo") if k in f["var"]}
    if "serie" in f:
        out["serie"] = [{"ref": p["ref"], "valor": p["valor"]} for p in f["serie"]]
    return out


def historico(fatos: dict, anteriores: list[dict], n: int = 15) -> dict[str, list[dict]]:
    """Até n meses por indicador, juntando a série do mês e as edições anteriores (sem repetir mês)."""
    pontos: dict[str, dict[str, float]] = {}
    for doc in [*anteriores, fatos]:
        for f in doc.get("fatos", []):
            if f.get("estado") == "indisponivel":
                continue
            serie = f.get("serie") or [{"ref": f["ref"], "valor": f["valor"]}]
            for p in serie:
                pontos.setdefault(f["id"], {})[p["ref"]] = p["valor"]
    return {iid: [{"ref": r, "valor": v} for r, v in sorted(ps.items())[-n:]] for iid, ps in sorted(pontos.items())}


# ---------------------------------------------------------------- esquemas

def esquema_alertas(ids: list[str]) -> dict:
    return {"type": "object", "additionalProperties": False, "required": ["alertas"],
            "properties": {"alertas": {"type": "array", "items": {
                "type": "object", "additionalProperties": False, "required": ["id", "tipo", "mensagem"],
                "properties": {"id": {"type": "string", "enum": sorted(ids)},
                               "tipo": {"type": "string", "enum": TIPOS_ALERTA},
                               "mensagem": {"type": "string"}}}}}}


def esquema_rascunho(ids_registro: list[str]) -> dict:
    return {"type": "object", "additionalProperties": False,
            "required": ["veredito", "texto", "numeros_citados", "indicadores_do_veredito"],
            "properties": {
                "veredito": {"type": "string"},
                "texto": {"type": "string"},
                "numeros_citados": {"type": "array", "items": {
                    "type": "object", "additionalProperties": False, "required": ["id_fato", "valor_exibido"],
                    "properties": {"id_fato": {"type": "string"}, "valor_exibido": {"type": "string"}}}},
                "indicadores_do_veredito": {"type": "array", "items": {"type": "string", "enum": sorted(ids_registro)}}}}


def conferir_esquema(valor, esq: dict, onde: str = "resposta") -> None:
    """Confere de novo o que a API devolveu (defesa em profundidade; só o subconjunto usado aqui)."""
    t = esq.get("type")
    if t == "object":
        if not isinstance(valor, dict):
            raise ErroIA(f"{onde}: esperado objeto")
        faltam = set(esq.get("required", [])) - set(valor)
        sobram = set(valor) - set(esq.get("properties", {})) if esq.get("additionalProperties") is False else set()
        if faltam or sobram:
            raise ErroIA(f"{onde}: campos faltando {sorted(faltam)} ou a mais {sorted(sobram)}")
        for k, sub in esq.get("properties", {}).items():
            if k in valor:
                conferir_esquema(valor[k], sub, f"{onde}.{k}")
    elif t == "array":
        if not isinstance(valor, list):
            raise ErroIA(f"{onde}: esperado lista")
        for i, x in enumerate(valor):
            conferir_esquema(x, esq["items"], f"{onde}[{i}]")
    elif t == "string":
        if not isinstance(valor, str):
            raise ErroIA(f"{onde}: esperado texto")
        if "enum" in esq and valor not in esq["enum"]:
            raise ErroIA(f"{onde}: valor fora da lista")


# ---------------------------------------------------------------- chamada

SISTEMA_BASE = (
    "Você trabalha no Raio-X PF, um painel mensal com dados públicos sobre se o brasileiro está investindo "
    "ou se endividando. Os dados chegam em JSON, com ids de indicadores de uma lista fechada, valores, "
    "unidades, meses de referência (AAAA-MM), estados e natureza (R = registro administrativo, "
    "RP = registro privado, P = pesquisa). Use só esses dados: não invente números nem meses. "
    "Escreva em português do Brasil, frases curtas, sem jargão."
)
SISTEMA = {
    "checagem": SISTEMA_BASE + (
        " Tarefa: checar a qualidade dos fatos do mês. Compare cada valor com o histórico do próprio indicador "
        "e com os indicadores relacionados. Aponte variação atípica, incoerência entre indicadores, valor "
        "suspeito (por exemplo, escala errada), defasagem relevante e quebra de série. Não repita alertas que "
        "já estão em 'alertas'. Se nada chamar atenção, devolva a lista vazia. Cada mensagem tem até 2 frases."),
    "conferencia": SISTEMA_BASE + (
        " Tarefa: conferir valores digitados à mão em 'digitados', contra o histórico de cada indicador. "
        "Aponte provável erro de digitação (vírgula ou escala trocada, dígito a mais ou a menos), salto "
        "improvável e mês de referência estranho. Se nada chamar atenção, devolva a lista vazia. Cada mensagem "
        "tem até 2 frases."),
    "rascunho": SISTEMA_BASE + (
        " Tarefa: escrever o rascunho da leitura do mês, que um sócio vai revisar e assinar. Devolva: "
        "'veredito', uma frase que responde se o brasileiro está investindo ou se endividando, apoiada só em "
        "indicadores de natureza R (liste-os em 'indicadores_do_veredito'); 'texto', um parágrafo sobre "
        "Dívidas e outro sobre Investimentos, separados por uma linha em branco. Regras dos números: escreva "
        "cada número exatamente como em 'valor_exibido' e liste todos em 'numeros_citados', com 'id_fato' "
        "igual ao id do indicador (ou 'ID.var' para a variação, 'ID.serie.AAAA-MM' para um mês da série, "
        "'por_uf.ID.UF' e 'por_renda.ID.FAIXA' para recortes). Use vírgula decimal e no máximo 2 casas, "
        "arredondando (nunca truncando). Taxas variam em 'p.p.'; valores variam em '%'. Meses só como "
        "'outubro de 2026' ou 'out/26', e só meses que estão nos dados. Não cite indicador indisponível. "
        "Pesquisas (P) e registros privados (RP) só como contexto, nunca no veredito."),
}


def chamar(tipo: str, edicao: str, dados: dict, esquema: dict, cfg: dict, transporte, teto: Teto) -> dict:
    """Uma chamada com teto. Devolve o JSON já conferido. Levanta ErroIA (inclusive TetoExcedido)."""
    ia = cfg["ia"]
    _seguro(dados, permitidos(cfg))
    pedido = {"modelo": ia["modelo"], "max_tokens": ia["max_tokens"][tipo], "sistema": SISTEMA[tipo],
              "usuario": "DADOS (JSON):\n" + json.dumps(dados, ensure_ascii=False, sort_keys=True),
              "esquema": esquema}
    pior = teto.reservar(tipo, edicao, transporte.contar(pedido), pedido["max_tokens"])
    try:
        r = transporte.enviar(pedido)
    except ErroIA as e:
        teto.registrar(tipo, edicao, pior, None, "falhou")
        raise ErroIA(f"{tipo}: {e}") from e
    if r["stop_reason"] == "refusal":
        teto.registrar(tipo, edicao, pior, r.get("uso"), "recusada")
        raise ErroIA(f"{tipo}: a IA recusou o pedido")
    if r["stop_reason"] == "max_tokens":
        teto.registrar(tipo, edicao, pior, r.get("uso"), "cortada")
        raise ErroIA(f"{tipo}: resposta cortada no limite de tokens")
    teto.registrar(tipo, edicao, pior, r.get("uso"), "ok")
    try:
        resposta = json.loads(r["texto"])
    except (TypeError, json.JSONDecodeError) as e:
        raise ErroIA(f"{tipo}: resposta não é JSON") from e
    conferir_esquema(resposta, esquema)
    return resposta


def _alertas_limpos(resposta: dict) -> list[dict]:
    out = []
    for a in resposta["alertas"][: LIMITES["alertas"]]:
        out.append({"id": a["id"], "tipo": a["tipo"], "mensagem": a["mensagem"].strip()[: LIMITES["mensagem"]],
                    "origem": "ia"})
    return out


def checagem(fatos: dict, alertas: list[dict], anteriores: list[dict], cfg: dict, transporte, teto: Teto) -> dict:
    """H08: alertas da IA sobre os fatos do mês. Nunca levanta: falha vira aviso."""
    ids = [f["id"] for f in fatos["fatos"]] + ["GERAL"]
    dados = {"edicao": fatos["edicao"], "fatos": [fato_limpo(f) for f in fatos["fatos"]],
             "historico": historico(fatos, anteriores),
             "alertas": [{"id": a["id"], "tipo": a["tipo"]} for a in alertas if a.get("id")]}
    try:
        r = chamar("checagem", fatos["edicao"], dados, esquema_alertas(ids), cfg, transporte, teto)
    except ErroIA as e:
        return {"alertas": [], "aviso": str(e)}
    return {"alertas": _alertas_limpos(r)}


def conferencia(mes: str, registros: dict, historico_manual: dict[str, list[dict]], cfg: dict, transporte,
                teto: Teto) -> dict:
    """H07: confere os valores digitados (só id, valor, unidade, ref e a tabela por UF). Nunca levanta."""
    digitados = []
    for iid, r in sorted(registros.items()):
        d = {"id": iid, "valor": r["valor"], "unidade": r["unidade"], "ref": r["ref"]}
        ufs = [[c, v] for rec, c, v in r.get("tabela", []) if rec == "uf"]
        if ufs:
            d["por_uf"] = ufs
        digitados.append(d)
    dados = {"edicao": mes, "digitados": digitados,
             "historico": {k: v for k, v in historico_manual.items() if k in registros}}
    try:
        r = chamar("conferencia", mes, dados, esquema_alertas(list(registros) + ["GERAL"]), cfg, transporte, teto)
    except ErroIA as e:
        return {"alertas": [], "aviso": str(e)}
    return {"alertas": _alertas_limpos(r)}


def historico_manual(todos: dict[str, dict], n: int = 15) -> dict[str, list[dict]]:
    """Valores já digitados de cada indicador manual (manual/AAAA-MM.json), por referência."""
    pontos: dict[str, dict[str, float]] = {}
    for mes in sorted(todos):
        for iid, r in todos[mes]["registros"].items():
            pontos.setdefault(iid, {})[r["ref"]] = r["valor"]
    return {iid: [{"ref": r, "valor": v} for r, v in sorted(ps.items())[-n:]] for iid, ps in sorted(pontos.items())}


def ids_registro(fatos: dict) -> list[str]:
    return sorted(f["id"] for f in fatos["fatos"] if f.get("natureza") == "R" and f.get("estado") != "indisponivel")


def checar_rascunho(r: dict, fatos: dict, cfg: dict) -> list[dict]:
    """RN07 no texto e no veredito; RN15: o veredito só cita números de indicadores R."""
    cat = cfg["indicadores"]
    probs = numeros.validar(r["veredito"] + "\n\n" + r["texto"], r["numeros_citados"], fatos, cat)
    registro = set(ids_registro(fatos))

    def base(idf: str) -> str:
        p = idf.split(".")
        return p[1] if p[0] in ("por_uf", "por_renda") and len(p) > 1 else p[0]

    so_r = [c for c in r["numeros_citados"] if base(str(c.get("id_fato", ""))) in registro]
    for p in numeros.validar(r["veredito"], so_r, fatos, cat):
        if p["tipo"] == "numero_sem_citacao":
            probs.append({"tipo": "veredito_fora_de_registro", "trecho": p["trecho"],
                          "detalhe": "o veredito só usa indicadores de registro (RN15)"})
    fora = [i for i in r["indicadores_do_veredito"] if i not in registro]
    if fora:
        probs.append({"tipo": "veredito_fora_de_registro", "trecho": ", ".join(fora),
                      "detalhe": "o veredito só usa indicadores de registro (RN15)"})
    return probs


def rascunho(fatos: dict, alertas: list[dict], cfg: dict, transporte, teto: Teto) -> dict:
    """H09: rascunho e veredito, com a trava de números já aplicada. Nunca levanta."""
    registro = ids_registro(fatos)
    dados = {"edicao": fatos["edicao"], "fatos": [fato_limpo(f) for f in fatos["fatos"]],
             "ids_registro": registro, "alertas": [{"id": a["id"], "tipo": a["tipo"]} for a in alertas if a.get("id")]}
    for chave in ("por_uf", "por_renda"):
        if chave in fatos:
            dados[chave] = {k: v for k, v in fatos[chave].items() if k not in ("A7_PERFIL", "ADULTOS")}
    try:
        r = chamar("rascunho", fatos["edicao"], dados, esquema_rascunho(registro), cfg, transporte, teto)
    except ErroIA as e:
        return {"aviso": str(e)}
    r["veredito"] = r["veredito"].strip()[: LIMITES["veredito"]]
    r["texto"] = r["texto"].strip()[: LIMITES["texto"]]
    r["numeros_citados"] = r["numeros_citados"][: LIMITES["citados"]]
    return {"estado": "rascunho gerado por IA", **r, "problemas": checar_rascunho(r, fatos, cfg)}


def rodar_ciclo(fatos: dict, checagem_doc: dict, anteriores: list[dict], cfg: dict, transporte, teto: Teto) -> dict:
    """Checagem e rascunho do mês. Sem transporte (sem chave ou sem SDK), sai só o aviso."""
    alertas = checagem_doc.get("alertas", [])
    chk = checagem(fatos, alertas, anteriores, cfg, transporte, teto)
    ras = rascunho(fatos, alertas + chk["alertas"], cfg, transporte, teto)
    return {"edicao": fatos["edicao"], "modelo": cfg["ia"]["modelo"], "checagem": chk, "rascunho": ras,
            "custo_mes_brl": teto.total_brl(), "teto_brl": cfg["ia"]["teto_brl"]}


# ---------------------------------------------------------------- linha de comando

PASTA_CONFERENCIA = RAIZ / "manual" / "conferencia"


def _transporte(cfg: dict):
    try:
        return TransporteAnthropic(cfg["ia"]), None
    except ErroIA as e:
        return None, str(e)


def _sem_arroba(doc):
    """Texto da IA vai ao repositório só na conferência: nada que pareça e-mail (DEC-032)."""
    if isinstance(doc, dict):
        return {k: _sem_arroba(v) for k, v in doc.items()}
    if isinstance(doc, list):
        return [_sem_arroba(x) for x in doc]
    return doc.replace("@", " ") if isinstance(doc, str) else doc


def comando_ciclo(pasta_mes: Path, cfg: dict, transporte=None, teto: Teto | None = None) -> dict:
    """Lê fatos.json e checagem.json do ciclo e grava ia.json ao lado (artefato do workflow)."""
    from .edicao import PASTA_EDICOES, ler_json, listar_edicoes

    fatos = ler_json(pasta_mes / "fatos.json")
    chk = ler_json(pasta_mes / "checagem.json")
    anteriores = [ler_json(PASTA_EDICOES / m / "fatos.json") for m in listar_edicoes() if m < fatos["edicao"]]
    aviso = None
    if transporte is None:
        transporte, aviso = _transporte(cfg)
    teto = teto or Teto(cfg["ia"])
    if transporte is None:
        doc = {"edicao": fatos["edicao"], "modelo": cfg["ia"]["modelo"], "checagem": {"alertas": [], "aviso": aviso},
               "rascunho": {"aviso": aviso}, "custo_mes_brl": teto.total_brl(), "teto_brl": cfg["ia"]["teto_brl"]}
    else:
        doc = rodar_ciclo(fatos, chk, anteriores, cfg, transporte, teto)
    (pasta_mes / "ia.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
                                       newline="\n")
    return doc


def comando_conferir(mes: str, cfg: dict, transporte=None, teto: Teto | None = None,
                     pasta_manual: Path | None = None) -> tuple[dict, Path] | None:
    """H07: confere manual/AAAA-MM.json e grava manual/conferencia/AAAA-MM.json. None se não há o mês."""
    from . import manual

    pasta = pasta_manual or manual.PASTA_MANUAL
    todos = manual.carregar(cfg, pasta)
    if mes not in todos:
        return None
    aviso = None
    if transporte is None:
        transporte, aviso = _transporte(cfg)
    teto = teto or Teto(cfg["ia"])
    if transporte is None:
        res = {"alertas": [], "aviso": aviso}
    else:
        anteriores = {m: d for m, d in todos.items() if m < mes}
        res = conferencia(mes, todos[mes]["registros"], historico_manual(anteriores), cfg, transporte, teto)
    quando = (teto.agora or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M:%SZ")
    doc = _sem_arroba({"mes": mes, "gerado_em": quando, **res})
    destino = pasta / "conferencia" / f"{mes}.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return doc, destino
