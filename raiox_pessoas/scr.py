"""SCR.data do Banco Central: inadimplência das pessoas físicas por UF e por faixa de renda (T2.1; H02, RN13).

Arquivo anual compactado (https://www.bcb.gov.br/pda/desig/scrdata_AAAA.zip), um CSV por mês,
versão 2 da metodologia (quebra em jan/2025, RN12). Inadimplência = carteira com alguma parcela
vencida há mais de 90 dias (`carteira_inadimplencia`) ÷ carteira ativa (`carteira_ativa`).

Só os recortes da RN13: UF e porte (faixa de renda) das pessoas físicas. As faixas "2 a 3" e
"3 a 5 salários" do BCB somam-se na faixa "2 a 5" do painel (soma das carteiras, não média das taxas).
"Sem rendimento" e "Indisponível" entram no total do Brasil, mas não nas faixas.
"""

from __future__ import annotations

import csv
import io
import re
import zipfile
from collections import defaultdict
from pathlib import Path

from .fontes import Cliente, ErroFonte
from .ufs import UFS

URL = "https://www.bcb.gov.br/pda/desig/scrdata_{ano}.zip"
RE_ARQ = re.compile(rb"scrdata_(\d{4})(\d{2})\.csv")
COLUNAS = ["data_base", "uf", "cliente", "porte", "carteira_ativa", "carteira_inadimplencia"]

# porte do SCR.data (pessoas físicas) -> faixa de config/indicadores.yaml
FAIXAS = {
    "Até 1 salário-mínimo": "ate_1",
    "Mais de 1 a 2 salários-mínimos": "de_1_a_2",
    "Mais de 2 a 3 salários-mínimos": "de_2_a_5",
    "Mais de 3 a 5 salários-mínimos": "de_2_a_5",
    "Mais de 5 a 10 salários-mínimos": "de_5_a_10",
    "Mais de 10 a 20 salários-mínimos": "de_10_a_20",
    "Acima de 20 salários-mínimos": "acima_20",
}
FORA_DAS_FAIXAS = {"Sem rendimento", "Indisponível"}


def _norm(texto: str) -> str:
    # o arquivo grafa "salários mínimos" com espaço; a metodologia, com hífen
    return " ".join(texto.replace("-", " ").split()).lower()


_FAIXAS_N = {_norm(k): v for k, v in FAIXAS.items()}
_FORA_N = {_norm(k) for k in FORA_DAS_FAIXAS}


def _valor(texto: str) -> float:
    try:
        return float(texto.replace(".", "").replace(",", ".")) if "," in texto else float(texto or 0)
    except ValueError as e:
        raise ErroFonte(f"SCR.data: valor não numérico {texto!r}") from e


def agregar(texto: io.TextIOBase) -> dict:
    """Lê o CSV de um mês e devolve {ref, brasil, por_uf, por_renda} em %."""
    leitor = csv.reader(texto, delimiter=";")
    cab = [c.strip().lstrip("﻿") for c in next(leitor, [])]
    faltam = [c for c in COLUNAS if c not in cab]
    if faltam:
        raise ErroFonte(f"SCR.data: colunas ausentes {faltam}")
    i = {c: cab.index(c) for c in COLUNAS}
    soma: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])  # chave -> [ativa, inadimplida]
    datas = set()
    portes_novos = set()
    for row in leitor:
        if len(row) < len(cab) or row[i["cliente"]] != "PF":
            continue
        datas.add(row[i["data_base"]][:7])
        ativa, inad = _valor(row[i["carteira_ativa"]]), _valor(row[i["carteira_inadimplencia"]])
        porte = _norm(row[i["porte"]])
        faixa = _FAIXAS_N.get(porte)
        if faixa is None and porte not in _FORA_N:
            portes_novos.add(row[i["porte"]])
        for chave in ("BR", "uf:" + row[i["uf"]], "faixa:" + faixa if faixa else None):
            if chave:
                soma[chave][0] += ativa
                soma[chave][1] += inad
    if portes_novos:
        raise ErroFonte(f"SCR.data: porte fora da lista {sorted(portes_novos)}")
    if len(datas) != 1:
        raise ErroFonte(f"SCR.data: o arquivo devia ter um mês, tem {sorted(datas)}")

    def taxa(chave):
        ativa, inad = soma.get(chave, (0.0, 0.0))
        if ativa <= 0:
            raise ErroFonte(f"SCR.data: carteira vazia em {chave}")
        return round(inad / ativa * 100, 2)

    ref = datas.pop()
    faixas = list(dict.fromkeys(FAIXAS.values()))
    return {"ref": ref, "brasil": taxa("BR"), "por_uf": {u: taxa("uf:" + u) for u in UFS},
            "por_renda": [{"faixa": f, "valor": taxa("faixa:" + f)} for f in faixas],
            "carteira_pf_brl": round(soma["BR"][0], 2)}


def meses_publicados(cliente: Cliente, ano: int) -> list[str]:
    """Rodada leve: lê só o índice do .zip (fim do arquivo) e devolve os meses que ele tem."""
    try:
        cauda = cliente.cauda(URL.format(ano=ano))
    except ErroFonte:
        return []
    return sorted({f"{a.decode()}-{m.decode()}" for a, m in RE_ARQ.findall(cauda)})


def ultimo_mes(cliente: Cliente, mes_edicao: str) -> str | None:
    ano = int(mes_edicao[:4])
    for a in (ano, ano - 1):
        meses = [m for m in meses_publicados(cliente, a) if m <= mes_edicao]
        if meses:
            return meses[-1]
    return None


def coletar(cliente: Cliente, mes_edicao: str, pasta: Path) -> dict:
    """Baixa o .zip do ano do último mês publicado, agrega esse mês e apaga o arquivo."""
    ref = ultimo_mes(cliente, mes_edicao)
    if ref is None:
        raise ErroFonte("SCR.data: nenhum mês publicado")
    destino = pasta / f"scrdata_{ref[:4]}.zip"
    cliente.baixar(URL.format(ano=ref[:4]), destino)
    try:
        with zipfile.ZipFile(destino) as z:
            nome = f"scrdata_{ref.replace('-', '')}.csv"
            if nome not in z.namelist():
                raise ErroFonte(f"SCR.data: {nome} não está no arquivo")
            with z.open(nome) as f:
                return agregar(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))
    finally:
        destino.unlink(missing_ok=True)
