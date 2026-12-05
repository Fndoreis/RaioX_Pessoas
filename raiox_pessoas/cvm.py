"""CVM, Perfil Mensal dos fundos: cotistas pessoas físicas (T2.3; H04).

Arquivo mensal https://dados.cvm.gov.br/dados/FI/DOC/PERFIL_MENSAL/DADOS/perfil_mensal_fi_AAAAMM.csv.
A8 = soma de `NR_COTST_PF_VAREJO` e `NR_COTST_PF_PB` de todas as classes, como no Raio-X Fundos PF
(lógica copiada, sem importar o projeto). A soma conta posições: quem tem cotas de dois fundos conta duas vezes.

Os administradores entregam o perfil ao longo do mês seguinte, e o arquivo cresce por semanas.
Por isso um mês só vale quando tem pelo menos `COMPLETO` das classes do mês anterior (DEC-040).
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

from .datas import ant
from .fontes import Cliente, ErroFonte

URL = "https://dados.cvm.gov.br/dados/FI/DOC/PERFIL_MENSAL/DADOS/perfil_mensal_fi_{aaaamm}.csv"
COLUNAS = ["CNPJ_FUNDO_CLASSE", "DT_COMPTC", "VERSAO", "NR_COTST_PF_VAREJO", "NR_COTST_PF_PB"]
COMPLETO = 0.98

csv.field_size_limit(1 << 30)  # há campos de texto longos (justificativas de voto)


def _int(texto: str) -> int:
    t = texto.strip()
    if not t:
        return 0
    try:
        v = float(t.replace(",", "."))
    except ValueError as e:
        raise ErroFonte(f"CVM: número inválido {texto!r}") from e
    if v < 0 or v != int(v):
        raise ErroFonte(f"CVM: contagem inválida {texto!r}")
    return int(v)


def somar(texto: io.TextIOBase) -> dict:
    """{ref, cotistas_pf, varejo, private, classes}. Se a classe aparece mais de uma vez, vale a maior versão."""
    leitor = csv.reader(texto, delimiter=";")
    cab = [c.strip().lstrip("﻿") for c in next(leitor, [])]
    faltam = [c for c in COLUNAS if c not in cab]
    if faltam:
        raise ErroFonte(f"CVM: colunas ausentes {faltam}")
    i = {c: cab.index(c) for c in COLUNAS}
    por_classe: dict[str, tuple[int, int, int]] = {}
    datas = set()
    for row in leitor:
        if len(row) < len(cab):
            continue
        datas.add(row[i["DT_COMPTC"]][:7])
        cnpj = row[i["CNPJ_FUNDO_CLASSE"]].strip()
        versao = _int(row[i["VERSAO"]])
        atual = por_classe.get(cnpj)
        if atual is None or versao > atual[0]:
            por_classe[cnpj] = (versao, _int(row[i["NR_COTST_PF_VAREJO"]]), _int(row[i["NR_COTST_PF_PB"]]))
    if len(datas) != 1:
        raise ErroFonte(f"CVM: o arquivo devia ter um mês, tem {sorted(datas)}")
    varejo = sum(v for _, v, _ in por_classe.values())
    private = sum(p for _, _, p in por_classe.values())
    return {"ref": datas.pop(), "cotistas_pf": varejo + private, "varejo": varejo, "private": private, "classes": len(por_classe)}


def ler_mes(cliente: Cliente, mes: str, pasta: Path) -> dict | None:
    """Soma de um mês, ou None se o arquivo ainda não existe."""
    destino = pasta / f"perfil_{mes}.csv"
    try:
        cliente.baixar(URL.format(aaaamm=mes.replace("-", "")), destino, limite_bytes=200 * 1024**2)
    except ErroFonte as e:
        if "HTTP 404" in str(e):
            return None
        raise
    try:
        with destino.open(encoding="latin-1", newline="") as f:
            out = somar(f)
    finally:
        destino.unlink(missing_ok=True)
    if out["ref"] != mes:
        raise ErroFonte(f"CVM: arquivo de {mes} traz {out['ref']}")
    return out


def coletar(cliente: Cliente, mes_edicao: str, pasta: Path, meses: int = 13) -> dict:
    """Série dos últimos `meses` meses completos até o mês da edição.

    Devolve {"serie": [(ref, cotistas_pf)], "meses": {ref: soma}, "incompletos": [ref]}.
    """
    lidos: dict[str, dict] = {}
    m = mes_edicao
    vazios = 0
    while len(lidos) < meses + 3 and vazios < 4:  # +3: meses ainda incompletos no começo
        r = ler_mes(cliente, m, pasta)
        if r is None:
            vazios += 1
        else:
            lidos[m] = r
        m = ant(m, 1)
    refs = sorted(lidos)
    incompletos = [r for k, r in enumerate(refs[1:], 1) if lidos[r]["classes"] < COMPLETO * lidos[refs[k - 1]]["classes"]]
    # um mês incompleto invalida ele e todos os posteriores (o atraso das entregas é cumulativo)
    corte = min(incompletos) if incompletos else None
    validos = [r for r in refs if corte is None or r < corte][-meses:]
    if not validos:
        raise ErroFonte("CVM: nenhum mês completo")
    return {"serie": [(r, float(lidos[r]["cotistas_pf"])) for r in validos],
            "meses": {r: lidos[r] for r in refs}, "incompletos": [r for r in refs if corte and r >= corte]}
