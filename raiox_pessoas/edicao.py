"""Leitura e validação de edicoes/AAAA-MM/ (fatos.json e leitura.json) e de manual/anbima/.

O contrato de fatos.json é o da ARQUITETURA 9.1, detalhado pelo DEV:
- só ids da lista fechada (config/indicadores.yaml), números, unidades, datas e códigos;
- 'serie' (opcional): até 12 pares {ref, valor} para os gráficos dos números do mês;
- 'var' (opcional): variação {valor, unidade, periodo};
- 'ref_inicio' (opcional): início de uma referência em janela (ex.: trimestre móvel);
- 'base_ipca' (opcional): mês do IPCA usado como base de um valor deflacionado (RN03);
- um fato 'indisponivel' não tem valor nem série.
- 'por_renda' e 'por_uf': recortes, com os mesmos tipos.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .config import RAIZ

PASTA_EDICOES = RAIZ / "edicoes"
PASTA_ANBIMA = RAIZ / "manual" / "anbima"

RE_MES = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
ESTADOS = {"ok", "defasado", "indisponivel"}
PERIODOS = {"mes", "trimestre", "12m"}
CHAVES_FATO = {"id", "valor", "unidade", "ref", "ref_inicio", "fonte", "natureza", "estado", "var", "serie", "base_ipca"}
NUMERO = (int, float)


class ErroEdicao(ValueError):
    """Arquivo de edição inválido."""


def _mes(valor, onde: str) -> None:
    if not isinstance(valor, str) or not RE_MES.match(valor):
        raise ErroEdicao(f"{onde}: mês inválido {valor!r} (use AAAA-MM)")


def _num(valor, onde: str) -> None:
    if isinstance(valor, bool) or not isinstance(valor, NUMERO):
        raise ErroEdicao(f"{onde}: esperado número, veio {valor!r}")


def validar_fatos(dados: dict, cfg: dict, edicao: str) -> None:
    catalogo = cfg["indicadores"]
    ids = set(catalogo["indicadores"])
    unidades = set(catalogo["unidades"])
    if dados.get("edicao") != edicao:
        raise ErroEdicao(f"{edicao}: campo 'edicao' = {dados.get('edicao')!r}")
    vistos = set()
    for f in dados.get("fatos", []):
        iid = f.get("id")
        onde = f"{edicao}/{iid}"
        if iid not in ids:
            raise ErroEdicao(f"{onde}: id fora da lista fechada")
        if iid in vistos:
            raise ErroEdicao(f"{onde}: id repetido")
        vistos.add(iid)
        extras = set(f) - CHAVES_FATO
        if extras:
            raise ErroEdicao(f"{onde}: campos não previstos {sorted(extras)}")
        if f.get("estado") not in ESTADOS:
            raise ErroEdicao(f"{onde}: estado {f.get('estado')!r}")
        if f["estado"] != "indisponivel":
            _num(f.get("valor"), onde)
        elif "valor" in f or "serie" in f:
            raise ErroEdicao(f"{onde}: fato indisponível não tem valor nem série")
        if "base_ipca" in f:
            _mes(f["base_ipca"], onde + ".base_ipca")
            if f["base_ipca"] < f.get("ref", ""):
                raise ErroEdicao(f"{onde}: base do IPCA anterior à referência")
        if f.get("unidade") not in unidades:
            raise ErroEdicao(f"{onde}: unidade {f.get('unidade')!r} fora da lista")
        if f.get("natureza") != catalogo["indicadores"][iid]["natureza"]:
            raise ErroEdicao(f"{onde}: natureza diferente da do catálogo")
        _mes(f.get("ref"), onde)
        if "ref_inicio" in f:
            _mes(f["ref_inicio"], onde)
            if f["ref_inicio"] > f["ref"]:
                raise ErroEdicao(f"{onde}: ref_inicio depois de ref")
        if f["ref"] > edicao:
            raise ErroEdicao(f"{onde}: referência depois do mês da edição")
        if "var" in f:
            v = f["var"]
            _num(v.get("valor"), onde + ".var")
            if v.get("unidade") not in ("%", "p.p.") or v.get("periodo") not in PERIODOS:
                raise ErroEdicao(f"{onde}: var com unidade ou período inválido")
        if "serie" in f:
            serie = f["serie"]
            if not 2 <= len(serie) <= 12:
                raise ErroEdicao(f"{onde}: série precisa ter de 2 a 12 pontos")
            refs = [p.get("ref") for p in serie]
            for p in serie:
                _mes(p.get("ref"), onde + ".serie")
                _num(p.get("valor"), onde + ".serie")
            if refs != sorted(set(refs)):
                raise ErroEdicao(f"{onde}: série fora de ordem ou com mês repetido")
            if refs[-1] != f["ref"] or serie[-1]["valor"] != f["valor"]:
                raise ErroEdicao(f"{onde}: último ponto da série diferente do valor do mês")
    for par in (m.get("par") for m in catalogo["indicadores"].values() if m.get("par")):
        donos = [k for k, m in catalogo["indicadores"].items() if m.get("par") == par]
        if any(d in vistos for d in donos) and par not in vistos:
            raise ErroEdicao(f"{edicao}: falta {par}, par de {donos}")
    _validar_por_renda(dados.get("por_renda", {}), catalogo, edicao)
    _validar_por_uf(dados.get("por_uf", {}), catalogo, edicao)


def _validar_por_renda(por_renda: dict, catalogo: dict, edicao: str) -> None:
    faixas = [f["id"] for f in catalogo["faixas_renda"]]
    for iid, r in por_renda.items():
        onde = f"{edicao}/por_renda/{iid}"
        if iid not in catalogo["indicadores"]:
            raise ErroEdicao(f"{onde}: id fora da lista")
        _mes(r.get("ref"), onde)
        _num(r.get("brasil"), onde)
        if [x.get("faixa") for x in r.get("faixas", [])] != faixas:
            raise ErroEdicao(f"{onde}: faixas diferentes da lista fechada")
        for x in r["faixas"]:
            _num(x.get("valor"), onde)


def _validar_por_uf(por_uf: dict, catalogo: dict, edicao: str) -> None:
    from .ufs import UFS

    ids = set(catalogo["por_uf"]) | {"A7_PERFIL", "ADULTOS"}
    for uid, r in por_uf.items():
        onde = f"{edicao}/por_uf/{uid}"
        if uid not in ids:
            raise ErroEdicao(f"{onde}: recorte fora da lista")
        if uid == "ADULTOS":
            if not isinstance(r.get("ano"), int):
                raise ErroEdicao(f"{onde}: 'ano' inteiro")
        else:
            _mes(r.get("ref"), onde)
        valores = r.get("valores", {})
        if set(valores) != set(UFS):
            raise ErroEdicao(f"{onde}: precisa das 27 UFs")
        for uf, v in valores.items():
            if uid == "A7_PERFIL":
                _perfil(v, f"{onde}/{uf}")
            else:
                _num(v, f"{onde}/{uf}")
        if uid == "A7_PERFIL":
            _perfil(r.get("brasil", {}), f"{onde}/brasil")
            _num(r["brasil"].get("total"), f"{onde}/brasil.total")
        elif uid != "ADULTOS":
            _num(r.get("brasil"), onde)


def _perfil(p: dict, onde: str) -> None:
    _num(p.get("mulheres"), onde)
    idades = p.get("idades", [])
    if len(idades) != 5:
        raise ErroEdicao(f"{onde}: 5 faixas de idade")
    for x in idades:
        _num(x, onde)
    if abs(sum(idades) - 1) > 0.001 or not 0 <= p["mulheres"] <= 1:
        raise ErroEdicao(f"{onde}: proporções precisam somar 1")


def validar_leitura(dados: dict, edicao: str, apelidos: set[str]) -> None:
    if dados.get("edicao") != edicao:
        raise ErroEdicao(f"{edicao}/leitura: campo 'edicao'")
    if dados.get("estado") not in ("rascunho", "assinada"):
        raise ErroEdicao(f"{edicao}/leitura: estado inválido")
    if dados.get("estado") == "assinada" and dados.get("autor") not in apelidos:
        raise ErroEdicao(f"{edicao}/leitura: autor precisa ser um apelido de config/socios.yaml")
    if not isinstance(dados.get("manchete"), str) or not dados["manchete"].strip():
        raise ErroEdicao(f"{edicao}/leitura: manchete vazia")
    if "@" in json.dumps(dados, ensure_ascii=False):
        raise ErroEdicao(f"{edicao}/leitura: nenhum e-mail no repositório (DEC-032)")


def validar_anbima(dados: dict, mes: str) -> None:
    if dados.get("ref") != mes:
        raise ErroEdicao(f"anbima {mes}: campo 'ref'")
    if "ANBIMA" not in dados.get("credito", ""):
        raise ErroEdicao(f"anbima {mes}: crédito à ANBIMA obrigatório")
    for chave in ("volume", "contas"):
        for seg in ("trad", "alta", "private"):
            bloco = dados.get(chave, {}).get(seg)
            if not isinstance(bloco, dict) or "total" not in bloco:
                raise ErroEdicao(f"anbima {mes}: {chave}/{seg} sem total")


def ler_json(caminho: Path) -> dict:
    with caminho.open(encoding="utf-8") as f:
        return json.load(f)


def listar_edicoes(pasta: Path = PASTA_EDICOES) -> list[str]:
    return sorted(p.name for p in pasta.iterdir() if p.is_dir() and RE_MES.match(p.name))


def carregar_tudo(cfg: dict, pasta: Path = PASTA_EDICOES, pasta_anbima: Path = PASTA_ANBIMA) -> dict:
    """Lê e valida todas as edições e o mês mais recente da ANBIMA."""
    apelidos = {s["apelido"] for s in cfg["socios"]["socios"]}
    edicoes = {}
    for ed in listar_edicoes(pasta):
        fatos = ler_json(pasta / ed / "fatos.json")
        validar_fatos(fatos, cfg, ed)
        leitura = ler_json(pasta / ed / "leitura.json")
        validar_leitura(leitura, ed, apelidos)
        edicoes[ed] = {"fatos": fatos, "leitura": leitura}
    if not edicoes:
        raise ErroEdicao("nenhuma edição em edicoes/")
    meses = sorted(p.stem for p in pasta_anbima.glob("*.json") if RE_MES.match(p.stem))
    anbima = None
    if meses:
        anbima = ler_json(pasta_anbima / f"{meses[-1]}.json")
        validar_anbima(anbima, meses[-1])
    return {"edicoes": edicoes, "anbima": anbima}
