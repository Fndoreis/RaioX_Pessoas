"""Leitura e validação de config/ (fontes, ia, socios, indicadores)."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
PASTA_CONFIG = RAIZ / "config"

NATUREZAS = {"R", "RP", "P"}
FREQUENCIAS = {"mensal", "trimestral", "semestral", "anual"}
BLOCOS = {"dividas", "investimentos", "contexto"}
FORMATOS = {"pct", "brl_tri", "milhoes", "brl", "pct_par"}


class ErroConfig(ValueError):
    """Configuração inválida."""


def _ler(nome: str, pasta: Path = PASTA_CONFIG) -> dict:
    caminho = pasta / nome
    with caminho.open(encoding="utf-8") as f:
        dados = yaml.safe_load(f)
    if not isinstance(dados, dict):
        raise ErroConfig(f"{nome}: esperado um mapa no topo")
    return dados


def carregar(pasta: Path = PASTA_CONFIG) -> dict:
    """Lê os quatro arquivos e valida. Devolve {'fontes','ia','socios','indicadores'}."""
    cfg = {
        "fontes": _ler("fontes.yaml", pasta),
        "ia": _ler("ia.yaml", pasta),
        "socios": _ler("socios.yaml", pasta),
        "indicadores": _ler("indicadores.yaml", pasta),
    }
    validar(cfg)
    return cfg


def validar(cfg: dict) -> None:
    _validar_indicadores(cfg["indicadores"])
    _validar_ia(cfg["ia"])
    _validar_socios(cfg["socios"])
    _validar_fontes(cfg["fontes"], cfg["indicadores"])


def _validar_indicadores(ind: dict) -> None:
    lista = ind.get("indicadores")
    if not isinstance(lista, dict) or not lista:
        raise ErroConfig("indicadores.yaml: 'indicadores' vazio")
    for iid, m in lista.items():
        for campo in ("nome", "bloco", "natureza", "fonte", "freq", "formato"):
            if campo not in m:
                raise ErroConfig(f"{iid}: falta '{campo}'")
        for q in m.get("quebras", []):
            if not (isinstance(q, dict) and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", str(q.get("ref", "")))
                    and str(q.get("nota", "")).strip()):
                raise ErroConfig(f"{iid}: cada quebra precisa de 'ref' AAAA-MM e 'nota' (RN12)")
        if m["natureza"] not in NATUREZAS:
            raise ErroConfig(f"{iid}: natureza '{m['natureza']}' fora de {sorted(NATUREZAS)}")
        if m["freq"] not in FREQUENCIAS:
            raise ErroConfig(f"{iid}: frequência '{m['freq']}' inválida")
        if m["bloco"] not in BLOCOS:
            raise ErroConfig(f"{iid}: bloco '{m['bloco']}' inválido")
        if m["formato"] not in FORMATOS:
            raise ErroConfig(f"{iid}: formato '{m['formato']}' inválido")
        if m["formato"] == "pct_par" and m.get("par") not in lista:
            raise ErroConfig(f"{iid}: 'par' precisa apontar para outro indicador")
    for uid, m in ind.get("por_uf", {}).items():
        if m.get("natureza") not in NATUREZAS:
            raise ErroConfig(f"por_uf {uid}: natureza inválida")
    if len(ind.get("faixas_renda", [])) == 0:
        raise ErroConfig("indicadores.yaml: 'faixas_renda' vazio")


def _validar_ia(ia: dict) -> None:
    if not ia.get("modelo"):
        raise ErroConfig("ia.yaml: falta 'modelo'")
    teto = ia.get("teto_brl")
    if not isinstance(teto, (int, float)) or teto <= 0:
        raise ErroConfig("ia.yaml: 'teto_brl' precisa ser positivo")
    cambio = ia.get("cambio_brl_por_usd")
    if not isinstance(cambio, (int, float)) or cambio <= 0:
        raise ErroConfig("ia.yaml: 'cambio_brl_por_usd' precisa ser positivo")
    if ia.get("ferramentas") or ia.get("web"):
        raise ErroConfig("ia.yaml: a IA roda sem ferramentas e sem web (ARQUITETURA E8)")
    # I5 (RN11): o pior caso precisa de preço, do preço do reserva e do limite de saída de cada chamada
    for chave in ("preco_usd_por_milhao", "preco_fallback_usd_por_milhao"):
        preco = ia.get(chave) or {}
        if not all(isinstance(preco.get(k), (int, float)) and preco[k] > 0 for k in ("entrada", "saida")):
            raise ErroConfig(f"ia.yaml: '{chave}' precisa de 'entrada' e 'saida' positivos")
    mt = ia.get("max_tokens") or {}
    if not all(isinstance(mt.get(k), int) and 0 < mt[k] <= 64000 for k in ("conferencia", "checagem", "rascunho")):
        raise ErroConfig("ia.yaml: 'max_tokens' de conferencia, checagem e rascunho, inteiros até 64000")
    if not isinstance(ia.get("margem_entrada"), int) or ia["margem_entrada"] < 0:
        raise ErroConfig("ia.yaml: 'margem_entrada' inteiro, zero ou mais")


def _validar_socios(soc: dict) -> None:
    lista = soc.get("socios")
    if not isinstance(lista, list) or not lista:
        raise ErroConfig("socios.yaml: lista vazia")
    vistos = set()
    for s in lista:
        apelido = str(s.get("apelido", ""))
        for valor in (apelido, str(s.get("exibicao", ""))):
            if "@" in valor:
                raise ErroConfig("socios.yaml: só apelidos, nunca e-mail (DEC-032)")
        if not apelido or apelido in vistos:
            raise ErroConfig(f"socios.yaml: apelido vazio ou repetido: '{apelido}'")
        vistos.add(apelido)


def _validar_fontes(fon: dict, ind: dict) -> None:
    ids = set(ind["indicadores"])
    for fid, f in fon.get("fontes", {}).items():
        if not str(f.get("link", "")).startswith("https://"):
            raise ErroConfig(f"fontes.yaml {fid}: 'link' https da página da fonte (T4.6)")
        refs = list(f.get("series", {})) + list(f.get("tabelas", {})) + list(f.get("indicadores", []))
        for iid in refs:
            if iid not in ids:
                raise ErroConfig(f"fontes.yaml {fid}: indicador '{iid}' fora da lista fechada")
    for iid, c in fon.get("coleta", {}).items():
        if iid not in ids:
            raise ErroConfig(f"fontes.yaml coleta: '{iid}' fora da lista fechada")
        faltam = {"fonte", "unidade", "var", "defasagem", "faixa", "variacao_maxima"} - set(c)
        if faltam:
            raise ErroConfig(f"fontes.yaml coleta {iid}: faltam {sorted(faltam)}")
        if c["fonte"] == "BCB_SGS" and not isinstance(c.get("codigo"), int):
            raise ErroConfig(f"fontes.yaml coleta {iid}: 'codigo' do SGS")
        if c["fonte"] == "IBGE_SIDRA" and not (isinstance(c.get("tabela"), int) and isinstance(c.get("variavel"), int)):
            raise ErroConfig(f"fontes.yaml coleta {iid}: 'tabela' e 'variavel' do SIDRA")
        if c["fonte"] not in ("BCB_SGS", "IBGE_SIDRA", "TESOURO_TD", "CVM_PERFIL"):
            raise ErroConfig(f"fontes.yaml coleta {iid}: fonte '{c['fonte']}' sem coletor")
        if c.get("serie_minima", 2) not in (1, 2):
            raise ErroConfig(f"fontes.yaml coleta {iid}: serie_minima é 1 ou 2")
        if c["var"] not in ("%", "p.p.") or c["unidade"] not in ind["unidades"]:
            raise ErroConfig(f"fontes.yaml coleta {iid}: unidade ou var inválida")
        lo, hi = c["faixa"]
        if not lo < hi or c["variacao_maxima"] <= 0 or not 0 <= c["defasagem"] <= 12:
            raise ErroConfig(f"fontes.yaml coleta {iid}: faixa, variacao_maxima ou defasagem inválida")
    rec = fon.get("recortes", {})
    for chave in ("A4", "ADULTOS"):
        if chave in rec and not 0 <= rec[chave].get("defasagem", -1) <= 24:
            raise ErroConfig(f"fontes.yaml recortes {chave}: defasagem inválida")
    if fon.get("coleta") and not fon.get("ipca_indice"):
        raise ErroConfig("fontes.yaml: falta 'ipca_indice' para a deflação")
    if not fon.get("dominios_proibidos"):
        raise ErroConfig("fontes.yaml: 'dominios_proibidos' vazio (RN05)")
