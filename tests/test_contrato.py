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
