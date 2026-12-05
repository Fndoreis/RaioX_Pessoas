"""C-SGS e C-SIDRA: as APIs reais respondem no formato esperado.

Rodam só com RAIOX_CONTRATO_REAL=1 (workflow `contratos`, semanal). Sem a variável, ficam de fora:
o CI de todo push usa as respostas gravadas (tests/test_ciclo.py).
"""

import os

import pytest

from raiox_pessoas import config
from raiox_pessoas import fontes as F
from raiox_pessoas.datas import ant, distancia, mes_atual

pytestmark = [
    pytest.mark.contrato,
    pytest.mark.skipif(os.environ.get("RAIOX_CONTRATO_REAL") != "1", reason="contrato contra a API real: RAIOX_CONTRATO_REAL=1"),
]

CFG = config.carregar()
SGS = sorted({c["codigo"] for c in CFG["fontes"]["coleta"].values() if c["fonte"] == "BCB_SGS"}
             | {x for c in CFG["fontes"]["coleta"].values() for x in c.get("extras", [])})


@pytest.fixture(scope="module")
def cliente():
    return F.Cliente()


@pytest.mark.parametrize("codigo", SGS)
def test_sgs_responde_no_formato(cliente, codigo):
    hoje = mes_atual()
    serie = F.sgs(cliente, codigo, ant(hoje, 18), hoje)
    assert len(serie) >= 12
    assert distancia(hoje, serie[-1][0]) <= 6  # a série está viva


def test_sidra_ipca_responde_no_formato(cliente):
    hoje = mes_atual()
    ii = CFG["fontes"]["ipca_indice"]
    out = F.sidra(cliente, ii["tabela"], [2265, ii["variavel"]], ant(hoje, 18), hoje)
    assert len(out[2265]) >= 12 and len(out[ii["variavel"]]) >= 12
    assert 1000 < out[ii["variavel"]][-1][1] < 100000  # número-índice, base dez/1993 = 100


def test_sidra_pnad_e_populacao(cliente):
    """C-SIDRA do I2: 6390 (renda, trimestre móvel) e 6407 (população por UF e idade)."""
    from raiox_pessoas import ibge

    hoje = mes_atual()
    out = F.sidra(cliente, 6390, [5933, 8837], ant(hoje, 18), hoje)
    assert len(out[5933]) >= 12 and 500 < out[5933][-1][1] < 20000
    a = ibge.adultos(cliente)
    assert a["ano"] >= int(hoje[:4]) - 3 and 100 < a["brasil"] < 250


def test_scr_data_layout(cliente, tmp_path):
    """C-SCR: o .zip do ano traz o CSV do mês com as colunas e os portes esperados."""
    from raiox_pessoas import scr

    hoje = mes_atual()
    ult = scr.ultimo_mes(cliente, hoje)
    assert ult and distancia(hoje, ult) <= 4
    r = scr.coletar(cliente, hoje, tmp_path)
    assert r["ref"] == ult and 1 < r["brasil"] < 20 and len(r["por_uf"]) == 27
    assert not list(tmp_path.iterdir())  # o arquivo foi apagado


def test_tesouro_colunas(cliente):
    """C-TD: o catálogo traz os arquivos anuais e o CSV do ano tem as colunas do dicionário.

    Lê só os primeiros 64 KB do .zip e descomprime o começo do CSV (cabeçalho local do zip).
    """
    import struct
    import zlib

    from raiox_pessoas import tesouro

    rec = tesouro.recursos(cliente)
    ano = max(rec)
    assert ano >= int(mes_atual()[:4]) - 1
    r = cliente.sessao.get(rec[ano]["url"], headers={"Range": "bytes=0-65535"}, timeout=(10, 60))
    assert r.status_code in (200, 206) and r.content[:4] == b"PK"
    metodo, = struct.unpack("<H", r.content[8:10])
    n_nome, n_extra = struct.unpack("<HH", r.content[26:30])
    dados = r.content[30 + n_nome + n_extra:]
    texto = zlib.decompressobj(-zlib.MAX_WBITS).decompress(dados) if metodo == 8 else dados
    cab = [c.strip() for c in texto.decode("utf-8-sig", errors="replace").splitlines()[0].split(";")]
    assert all(c in cab for c in tesouro.COLUNAS)


def test_cvm_colunas(cliente, tmp_path):
    """C-CVM: o perfil mensal de três meses atrás tem as colunas de cotistas PF."""
    from raiox_pessoas import cvm

    m = ant(mes_atual(), 3)
    r = cvm.ler_mes(cliente, m, tmp_path)
    assert r and r["classes"] > 1000 and r["cotistas_pf"] > 1_000_000
