"""Ciclo do mês, parte do I1: coleta do SGS e do IPCA, deflação, estados e checagem (T1.1–T1.4).

    python -m raiox_pessoas ciclo --mes AAAA-MM [--saida DIR] [--se-disponivel]

Grava em DIR/AAAA-MM/: fatos.json (ARQUITETURA 9.1), checagem.json (alertas da validação) e
brutos.json (as respostas das APIs). Uma fonte que falha não derruba o ciclo (RNF07): o fato sai
"indisponivel" e a checagem avisa.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from . import fontes as F
from .datas import ant, validar_mes

MESES_BUSCA = 17  # 12 pontos da série + 1 para a variação + até 3 de defasagem + folga


class Gravador:
    """Embrulha um cliente e guarda cada resposta (vai para brutos.json e para as fixtures)."""

    def __init__(self, cliente):
        self.cliente = cliente
        self.registro: list[dict] = []

    def get_json(self, url, params=None):
        resp = self.cliente.get_json(url, params)
        self.registro.append({"url": url, "params": params or {}, "resposta": resp})
        return resp


class Reprodutor:
    """Cliente que responde com o que um Gravador guardou (testes e reprodutibilidade)."""

    def __init__(self, registro: list[dict]):
        self.mapa = {(r["url"], json.dumps(r["params"], sort_keys=True)): r["resposta"] for r in registro}

    def get_json(self, url, params=None):
        chave = (url, json.dumps(params or {}, sort_keys=True))
        if chave not in self.mapa:
            raise F.ErroFonte(f"sem resposta gravada para {url} {params}")
        return self.mapa[chave]


def _arred(v: float) -> float:
    return round(v, 4)


def _variacao(ult: float, pen: float, unidade: str) -> float:
    return round(ult - pen, 2) if unidade == "p.p." else round((ult / pen - 1) * 100, 2)


def _contigua(serie: F.Serie) -> bool:
    return all(serie[k + 1][0] == ant(serie[k][0], -1) for k in range(len(serie) - 1))


def calcular(iid: str, c: dict, bruta: F.Serie | None, indice: F.Serie | None, mes: str, natureza: str):
    """Monta o fato de um indicador e os alertas. Funções puras: testadas sem rede."""
    fonte = f"BCB_SGS_{c['codigo']}" if c["fonte"] == "BCB_SGS" else f"IBGE_SIDRA_{c['tabela']}"
    esperada = ant(mes, c["defasagem"])
    base = {"id": iid, "unidade": c["unidade"], "fonte": fonte, "natureza": natureza}
    alertas = []

    def indisponivel(tipo, detalhe):
        alertas.append({"id": iid, "tipo": tipo, "detalhe": detalhe})
        return {**base, "ref": esperada, "estado": "indisponivel"}, alertas

    if bruta is None:
        return indisponivel("fonte_indisponivel", f"{fonte} não respondeu")
    serie = [(r, v * c.get("escala", 1)) for r, v in bruta if r <= mes]
    base_ipca = None
    if c.get("deflacionar"):
        if not indice:
            return indisponivel("fonte_indisponivel", "sem IPCA para deflacionar")
        idx = dict(indice)
        serie = [(r, v) for r, v in serie if r in idx]
        if not serie:
            return indisponivel("sem_dados", "nenhum mês com IPCA")
        base_ipca = serie[-1][0]
        serie = [(r, v * idx[base_ipca] / idx[r]) for r, v in serie]
    serie = serie[-12:]
    if len(serie) < 2:
        return indisponivel("sem_dados", "menos de 2 meses na série")
    ref, ult = serie[-1]
    lo, hi = c["faixa"]
    if not lo <= ult <= hi:
        return indisponivel("fora_da_faixa", f"{ult:.4g} fora de [{lo}, {hi}] em {ref}")
    var = _variacao(ult, serie[-2][1], c["var"])
    fato = {**base, "valor": _arred(ult), "ref": ref, "estado": "ok" if ref >= esperada else "defasado",
            "var": {"valor": var, "unidade": c["var"], "periodo": "mes"},
            "serie": [{"ref": r, "valor": _arred(v)} for r, v in serie]}
    if base_ipca:
        fato["base_ipca"] = base_ipca
    if fato["estado"] == "defasado":
        alertas.append({"id": iid, "tipo": "defasado", "detalhe": f"último dado {ref}; esperado {esperada}"})
    if abs(var) > c["variacao_maxima"]:
        alertas.append({"id": iid, "tipo": "variacao_atipica", "detalhe": f"{var:+} {c['var']} no mês (limite {c['variacao_maxima']})"})
    if not _contigua(serie):
        alertas.append({"id": iid, "tipo": "lacuna", "detalhe": "a série tem mês faltando"})
    return fato, alertas


def coletar(cliente, mes: str, cfg: dict) -> dict:
    """Baixa tudo o que o I1 usa. Uma falha vira None naquela série, sem derrubar as demais."""
    inicio = ant(mes, MESES_BUSCA)
    coleta, ii = cfg["fontes"]["coleta"], cfg["fontes"]["ipca_indice"]
    out = {"sgs": {}, "sidra": {}, "erros": {}}
    codigos = sorted({c["codigo"] for c in coleta.values() if c["fonte"] == "BCB_SGS"}
                     | {x for c in coleta.values() for x in c.get("extras", [])})
    for cod in codigos:
        try:
            out["sgs"][cod] = F.sgs(cliente, cod, inicio, mes)
        except F.ErroFonte as e:
            out["sgs"][cod] = None
            out["erros"][f"SGS {cod}"] = str(e)
    vars_ipca = sorted({c["variavel"] for c in coleta.values() if c["fonte"] == "IBGE_SIDRA"} | {ii["variavel"]})
    try:
        out["sidra"] = F.sidra(cliente, ii["tabela"], vars_ipca, inicio, mes)
    except F.ErroFonte as e:
        out["sidra"] = {v: None for v in vars_ipca}
        out["erros"][f"SIDRA {ii['tabela']}"] = str(e)
    return out


def rodar(cliente, mes: str, cfg: dict, agora: datetime | None = None) -> tuple[dict, dict, dict]:
    """Devolve (fatos, checagem, brutos). Os fatos são validados contra o contrato antes de sair."""
    from .edicao import validar_fatos

    validar_mes(mes)
    gravador = Gravador(cliente)
    dados = coletar(gravador, mes, cfg)
    indice = dados["sidra"].get(cfg["fontes"]["ipca_indice"]["variavel"])
    cat = cfg["indicadores"]["indicadores"]
    fatos, alertas = [], [{"id": None, "tipo": "erro_de_fonte", "detalhe": f"{k}: {v}"} for k, v in sorted(dados["erros"].items())]
    for iid, c in cfg["fontes"]["coleta"].items():
        bruta = dados["sgs"].get(c["codigo"]) if c["fonte"] == "BCB_SGS" else dados["sidra"].get(c["variavel"])
        fato, al = calcular(iid, c, bruta, indice, mes, cat[iid]["natureza"])
        fatos.append(fato)
        alertas += al
    quando = (agora or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M:%SZ")
    doc = {"edicao": mes, "gerado_em": quando, "fatos": fatos}
    validar_fatos(doc, cfg, mes)
    return doc, {"edicao": mes, "gerado_em": quando, "alertas": alertas}, {"edicao": mes, "respostas": gravador.registro}


def disponibilidade(cliente, mes: str, cfg: dict) -> dict[str, dict]:
    """Rodada leve (T1.4, ARQUITETURA 9.4): só a data da última observação de cada fonte."""
    validar_mes(mes)
    ii = cfg["fontes"]["ipca_indice"]
    try:
        ultimo_ipca = F.ultima_sidra(cliente, ii["tabela"], ii["variavel"])
    except F.ErroFonte:
        ultimo_ipca = None
    res = {}
    for iid, c in cfg["fontes"]["coleta"].items():
        try:
            if c["fonte"] == "BCB_SGS":
                ultima = F.ultima_sgs(cliente, c["codigo"])
                if c.get("deflacionar"):
                    ultima = min(ultima, ultimo_ipca) if ultimo_ipca else None
            else:
                ultima = ultimo_ipca
        except F.ErroFonte:
            ultima = None
        esperada = ant(mes, c["defasagem"])
        res[iid] = {"ultima": ultima, "esperada": esperada, "disponivel": bool(ultima and ultima >= esperada)}
    return res


def gravar(saida: Path, fatos: dict, checagem: dict, brutos: dict) -> Path:
    pasta = saida / fatos["edicao"]
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, doc in (("fatos.json", fatos), ("checagem.json", checagem), ("brutos.json", brutos)):
        (pasta / nome).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return pasta
