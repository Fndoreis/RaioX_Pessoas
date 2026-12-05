"""IBGE: população adulta por UF (denominador do Tesouro por mil adultos, A7_POR_MIL).

SIDRA 6407 (PNAD Contínua anual), população residente em mil pessoas, soma dos grupos de 18 anos ou mais.
A renda da PNAD (A9, SIDRA 6390) usa o coletor genérico `fontes.sidra`.
"""

from __future__ import annotations

from .fontes import Cliente, ErroFonte, _num, sidra_linhas
from .ufs import CODIGO_IBGE, UFS

TABELA_POP = 6407
GRUPOS_18_MAIS = (2793, 1144, 1145, 3299, 3300, 3301, 3302)  # 18–19, 20–24, 25–29, 30–39, 40–49, 50–59, 60+


def adultos(cliente: Cliente) -> dict:
    """{"ano", "unidade": "milhões de adultos", "valores": {UF: milhões}, "brasil": milhões}."""
    grupos = ",".join(str(g) for g in GRUPOS_18_MAIS)
    linhas = sidra_linhas(cliente, f"t/{TABELA_POP}/n3/all/v/606/p/last%201/c2/6794/c58/{grupos}")
    soma: dict[str, float] = {}
    anos = set()
    for x in linhas:
        uf = CODIGO_IBGE.get(int(x.get("D1C", 0) or 0))
        if uf is None or x.get("D2C") != "606":
            raise ErroFonte(f"SIDRA {TABELA_POP}: linha fora do formato ({x.get('D1C')!r}, {x.get('D2C')!r})")
        anos.add(x.get("D3C"))
        soma[uf] = soma.get(uf, 0.0) + _num(x["V"])
    if set(soma) != set(UFS) or len(anos) != 1 or len(linhas) != len(UFS) * len(GRUPOS_18_MAIS):
        raise ErroFonte(f"SIDRA {TABELA_POP}: esperadas 27 UFs × {len(GRUPOS_18_MAIS)} grupos num só ano")
    ano = int(anos.pop())
    valores = {u: round(soma[u] / 1000, 3) for u in UFS}  # mil pessoas -> milhões
    return {"ano": ano, "unidade": "milhões de adultos", "valores": valores, "brasil": round(sum(soma.values()) / 1000, 3)}
