"""Ciclo do mês: coleta, deflação, estados e checagem (I1: T1.1–T1.4; I2: T2.1–T2.4).

    python -m raiox_pessoas ciclo --mes AAAA-MM [--saida DIR] [--se-disponivel]

Grava em DIR/AAAA-MM/: fatos.json (ARQUITETURA 9.1), checagem.json (alertas da validação) e
brutos.json (as respostas das APIs e os agregados dos arquivos grandes; nunca microdados, RN10).
Uma fonte que falha não derruba o ciclo (RNF07): o fato sai "indisponivel" e a checagem avisa.
"""

from __future__ import annotations

import csv
import json
import tempfile
import zipfile
from datetime import UTC, datetime
from pathlib import Path

from . import cvm, ibge, manual, scr, tesouro
from . import fontes as F
from .datas import ant, validar_mes
from .manual import fatos_manuais
from .ufs import UFS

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

    def baixar(self, url, destino, limite_bytes=3 * 1024**3):
        return self.cliente.baixar(url, destino, limite_bytes=limite_bytes)  # arquivos grandes não vão para brutos

    def cauda(self, url, n=65536):
        return self.cliente.cauda(url, n)


class Reprodutor:
    """Cliente que responde com o que um Gravador guardou (testes e reprodutibilidade)."""

    def __init__(self, registro: list[dict]):
        self.mapa = {(r["url"], json.dumps(r["params"], sort_keys=True)): r["resposta"] for r in registro}

    def get_json(self, url, params=None):
        chave = (url, json.dumps(params or {}, sort_keys=True))
        if chave not in self.mapa:
            raise F.ErroFonte(f"sem resposta gravada para {url} {params}")
        return self.mapa[chave]

    def baixar(self, url, destino, limite_bytes=0):
        raise F.ErroFonte(f"sem arquivo gravado para {url}")

    def cauda(self, url, n=0):
        raise F.ErroFonte(f"sem arquivo gravado para {url}")


def _arred(v: float) -> float:
    return round(v, 4)


def _variacao(ult: float, pen: float, unidade: str) -> float:
    return round(ult - pen, 2) if unidade == "p.p." else round((ult / pen - 1) * 100, 2)


def _contigua(serie: F.Serie) -> bool:
    return all(serie[k + 1][0] == ant(serie[k][0], -1) for k in range(len(serie) - 1))


def nome_fonte(c: dict) -> str:
    if c["fonte"] == "BCB_SGS":
        return f"BCB_SGS_{c['codigo']}"
    if c["fonte"] == "IBGE_SIDRA":
        return f"IBGE_SIDRA_{c['tabela']}"
    return c["fonte"]


def calcular(iid: str, c: dict, bruta: F.Serie | None, indice: F.Serie | None, mes: str, natureza: str,
             var12: F.Serie | None = None):
    """Monta o fato de um indicador e os alertas. Funções puras: testadas sem rede.

    `var12`: variação em 12 meses publicada pela fonte (A9), usada no lugar da variação no mês.
    """
    fonte = nome_fonte(c)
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
    if len(serie) < c.get("serie_minima", 2):
        return indisponivel("sem_dados", "menos meses na série do que o mínimo")
    ref, ult = serie[-1]
    lo, hi = c["faixa"]
    if not lo <= ult <= hi:
        return indisponivel("fora_da_faixa", f"{ult:.4g} fora de [{lo}, {hi}] em {ref}")
    fato = {**base, "valor": _arred(ult), "ref": ref, "estado": "ok" if ref >= esperada else "defasado"}
    var, periodo = None, "mes"
    if c.get("var_12m"):
        v12 = dict(var12 or [])
        if ref in v12:
            var, periodo = round(v12[ref], 2), "12m"
    elif len(serie) >= 2:
        var = _variacao(ult, serie[-2][1], c["var"])
    if var is not None:
        fato["var"] = {"valor": var, "unidade": c["var"], "periodo": periodo}
    if len(serie) >= 2:
        fato["serie"] = [{"ref": r, "valor": _arred(v)} for r, v in serie]
    if c.get("janela"):
        fato["ref_inicio"] = ant(ref, c["janela"] - 1)
    if base_ipca:
        fato["base_ipca"] = base_ipca
    if fato["estado"] == "defasado":
        alertas.append({"id": iid, "tipo": "defasado", "detalhe": f"último dado {ref}; esperado {esperada}"})
    if var is not None and abs(var) > c["variacao_maxima"]:
        quando = "em 12 meses" if periodo == "12m" else "no mês"
        alertas.append({"id": iid, "tipo": "variacao_atipica", "detalhe": f"{var:+} {c['var']} {quando} (limite {c['variacao_maxima']})"})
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
    tabelas: dict[int, set[int]] = {ii["tabela"]: {ii["variavel"]}}
    for c in coleta.values():
        if c["fonte"] == "IBGE_SIDRA":
            tabelas.setdefault(c["tabela"], set()).update({c["variavel"], *([c["var_12m"]] if c.get("var_12m") else [])})
    for tab, vs in sorted(tabelas.items()):
        try:
            for v, serie in F.sidra(cliente, tab, sorted(vs), inicio, mes).items():
                out["sidra"][(tab, v)] = serie
        except F.ErroFonte as e:
            out["sidra"].update({(tab, v): None for v in vs})
            out["erros"][f"SIDRA {tab}"] = str(e)
    return out


ERROS_ARQUIVO = (F.ErroFonte, OSError, zipfile.BadZipFile, csv.Error, UnicodeDecodeError)


def coletar_arquivos(cliente, mes: str, cfg: dict, pasta: Path) -> dict:
    """I2: SCR.data, CVM e Tesouro (arquivos grandes, baixados e apagados) e a população adulta do IBGE."""
    coleta, rec = cfg["fontes"]["coleta"], cfg["fontes"].get("recortes", {})
    fontes_usadas = {c["fonte"] for c in coleta.values()}
    tarefas = []
    if "A4" in rec:
        tarefas.append(("scr", "SCR.data", lambda: scr.coletar(cliente, mes, pasta)))
    if "CVM_PERFIL" in fontes_usadas:
        tarefas.append(("cvm", "CVM Perfil Mensal", lambda: cvm.coletar(cliente, mes, pasta)))
    if "ADULTOS" in rec:
        tarefas.append(("adultos", f"SIDRA {ibge.TABELA_POP}", lambda: ibge.adultos(cliente)))
    if "TESOURO_TD" in fontes_usadas:
        tarefas.append(("tesouro", "Tesouro Direto", lambda: tesouro.coletar(cliente, pasta)))
    out: dict = {"erros": {}}
    for chave, nome, fazer in tarefas:
        try:
            out[chave] = fazer()
        except ERROS_ARQUIVO as e:
            out[chave] = None
            out["erros"][nome] = f"{type(e).__name__}: {e}"
    return out


def rodar(cliente, mes: str, cfg: dict, agora: datetime | None = None,
          pasta_manual: Path = manual.PASTA_MANUAL) -> tuple[dict, dict, dict]:
    """Devolve (fatos, checagem, brutos). Os fatos são validados contra o contrato antes de sair."""
    from .edicao import validar_fatos

    validar_mes(mes)
    gravador = Gravador(cliente)
    dados = coletar(gravador, mes, cfg)
    with tempfile.TemporaryDirectory(prefix="raiox_") as tmp:
        arquivos = coletar_arquivos(gravador, mes, cfg, Path(tmp))
    ii = cfg["fontes"]["ipca_indice"]
    indice = dados["sidra"].get((ii["tabela"], ii["variavel"]))
    cat = cfg["indicadores"]["indicadores"]
    erros = {**dados["erros"], **arquivos["erros"]}
    fatos, alertas = [], [{"id": None, "tipo": "erro_de_fonte", "detalhe": f"{k}: {v}"} for k, v in sorted(erros.items())]
    for iid, c in cfg["fontes"]["coleta"].items():
        var12 = None
        if c["fonte"] == "BCB_SGS":
            bruta = dados["sgs"].get(c["codigo"])
        elif c["fonte"] == "IBGE_SIDRA":
            bruta = dados["sidra"].get((c["tabela"], c["variavel"]))
            var12 = dados["sidra"].get((c["tabela"], c["var_12m"])) if c.get("var_12m") else None
        elif c["fonte"] == "CVM_PERFIL":
            bruta = arquivos["cvm"]["serie"] if arquivos.get("cvm") else None
        else:  # TESOURO_TD: um ponto por edição (a base não tem histórico)
            t = arquivos.get("tesouro")
            bruta = [(t["ref"], float(t["ativos"]["total"]))] if t else None
        fato, al = calcular(iid, c, bruta, indice, mes, cat[iid]["natureza"], var12)
        fatos.append(fato)
        alertas += al
    por_uf, por_renda, al = recortes(arquivos, mes, cfg)
    alertas += al
    # Camada manual (T3.3): o último valor digitado de cada indicador; antigo demais sai "defasado" (H06)
    fm, uf_manual = fatos_manuais(manual.carregar(cfg, pasta_manual), mes, cfg)
    fatos += fm
    por_uf.update(uf_manual)
    alertas += [{"id": f["id"], "tipo": "defasado", "detalhe": f"último valor digitado é de {f['ref']}"}
                for f in fm if f["estado"] == "defasado"]
    quando = (agora or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M:%SZ")
    doc = {"edicao": mes, "gerado_em": quando, "fatos": fatos}
    if por_renda:
        doc["por_renda"] = por_renda
    if por_uf:
        doc["por_uf"] = por_uf
    validar_fatos(doc, cfg, mes)
    agregados = {k: v for k, v in arquivos.items() if k != "erros"}
    brutos = {"edicao": mes, "respostas": gravador.registro, "agregados": agregados}
    return doc, {"edicao": mes, "gerado_em": quando, "alertas": alertas}, brutos


def recortes(arquivos: dict, mes: str, cfg: dict) -> tuple[dict, dict, list]:
    """por_uf e por_renda de fatos.json a partir dos agregados do I2. Recorte sem fonte fica de fora."""
    rec = cfg["fontes"].get("recortes", {})
    por_uf, por_renda, alertas = {}, {}, []

    def defasado(uid, ref, defasagem):
        esperada = ant(mes, defasagem)
        if ref < esperada:
            alertas.append({"id": uid, "tipo": "defasado", "detalhe": f"último dado {ref}; esperado {esperada}"})

    s = arquivos.get("scr")
    if s:
        por_uf["A4"] = {"ref": s["ref"], "brasil": s["brasil"], "valores": s["por_uf"]}
        por_renda["A4"] = {"ref": s["ref"], "brasil": s["brasil"], "faixas": s["por_renda"]}
        defasado("A4", s["ref"], rec["A4"]["defasagem"])
    a, t = arquivos.get("adultos"), arquivos.get("tesouro")
    if a:
        por_uf["ADULTOS"] = {"ano": a["ano"], "unidade": a["unidade"], "valores": a["valores"]}
    if t and t.get("arquivos_desatualizados"):
        anos = ", ".join(f"{x['ano']} ({x['modificado']})" for x in t["arquivos_desatualizados"])
        alertas.append({"id": "A7", "tipo": "fonte_desatualizada",
                        "detalhe": f"arquivos do Tesouro sem atualização recente: {anos}; "
                                   "esses investidores entram com a situação daquela data"})
    if t:
        perfis = {u: tesouro.perfil(t["por_uf"][u]) for u in UFS}
        br = tesouro.perfil(t["ativos"])
        pequenos = [u for u, p in perfis.items() if p is None]
        if pequenos or br is None:
            alertas.append({"id": "A7_PERFIL", "tipo": "grupo_pequeno",
                            "detalhe": f"menos de 20 investidores em algum grupo de {pequenos or ['Brasil']}; perfil omitido (RN10)"})
        else:
            por_uf["A7_PERFIL"] = {"ref": t["ref"], "brasil": {**br, "total": t["ativos"]["total"]}, "valores": perfis}
        if a:
            por_uf["A7_POR_MIL"] = {"ref": t["ref"], "brasil": round(t["ativos"]["total"] / (a["brasil"] * 1000), 2),
                                    "valores": {u: round(t["por_uf"][u]["total"] / (a["valores"][u] * 1000), 2) for u in UFS}}
    return por_uf, por_renda, alertas


def disponibilidade(cliente, mes: str, cfg: dict) -> dict[str, dict]:
    """Rodada leve (T1.4, ARQUITETURA 9.4): só a data da última observação de cada fonte.

    Não baixa os arquivos grandes: o SCR.data pelo índice do .zip, o Tesouro pela data do catálogo.
    A CVM baixa os dois últimos meses (~13 MB cada) para saber se o mais novo está completo.
    """
    validar_mes(mes)
    ii = cfg["fontes"]["ipca_indice"]
    try:
        ultimo_ipca = F.ultima_sidra(cliente, ii["tabela"], ii["variavel"])
    except F.ErroFonte:
        ultimo_ipca = None

    def ultima_cvm(esperada):
        with tempfile.TemporaryDirectory(prefix="raiox_") as tmp:
            for m in (esperada, ant(esperada, 1), ant(esperada, 2)):
                atual, anterior = cvm.ler_mes(cliente, m, Path(tmp)), cvm.ler_mes(cliente, ant(m, 1), Path(tmp))
                if atual and anterior and atual["classes"] >= cvm.COMPLETO * anterior["classes"]:
                    return m
        return None

    res = {}
    for iid, c in cfg["fontes"]["coleta"].items():
        esperada = ant(mes, c["defasagem"])
        try:
            if c["fonte"] == "BCB_SGS":
                ultima = F.ultima_sgs(cliente, c["codigo"])
                if c.get("deflacionar"):
                    ultima = min(ultima, ultimo_ipca) if ultimo_ipca else None
            elif c["fonte"] == "IBGE_SIDRA":
                ultima = ultimo_ipca if c["tabela"] == ii["tabela"] else F.ultima_sidra(cliente, c["tabela"], c["variavel"])
            elif c["fonte"] == "TESOURO_TD":
                ultima = tesouro.ref_publicada(tesouro.recursos(cliente))
            else:
                ultima = ultima_cvm(esperada)
        except ERROS_ARQUIVO:
            ultima = None
        res[iid] = {"ultima": ultima, "esperada": esperada, "disponivel": bool(ultima and ultima >= esperada)}
    rec = cfg["fontes"].get("recortes", {})
    if "A4" in rec:
        esperada = ant(mes, rec["A4"]["defasagem"])
        try:
            ultima = scr.ultimo_mes(cliente, mes)
        except ERROS_ARQUIVO:
            ultima = None
        res["A4"] = {"ultima": ultima, "esperada": esperada, "disponivel": bool(ultima and ultima >= esperada)}
    return res


def gravar(saida: Path, fatos: dict, checagem: dict, brutos: dict) -> Path:
    pasta = saida / fatos["edicao"]
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, doc in (("fatos.json", fatos), ("checagem.json", checagem), ("brutos.json", brutos)):
        (pasta / nome).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return pasta
