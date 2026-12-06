"""T0.3: contrato de edicoes/AAAA-MM/ (ARQUITETURA 9.1): só ids da lista fechada, números, datas e códigos."""

import copy

import pytest

from raiox_pessoas import config, edicao
from raiox_pessoas.config import RAIZ


FIXTURES = RAIZ / "tests" / "fixtures" / "edicoes_teste"  # as 3 edições de teste saíram de edicoes/ (DEC-050)


@pytest.fixture(scope="module")
def cfg():
    return config.carregar()


@pytest.fixture(scope="module")
def tudo(cfg):
    return edicao.carregar_tudo(cfg, FIXTURES)


def test_edicoes_ficticias_validas(tudo):
    # as três de teste continuam lá; edições reais (a partir de 2026-11, T7.1) entram ao lado delas
    ficticias = [e for e, d in tudo["edicoes"].items() if d["fatos"].get("ficticio")]
    assert ficticias == ["2026-12", "2027-01", "2027-02"]
    assert tudo["anbima"]["ref"] == "2026-09"


def test_valores_iguais_aos_do_prototipo(tudo):
    """Os fatos gravados reproduzem o que o protótipo v0.9 calculava no navegador."""
    fev = {f["id"]: f for f in tudo["edicoes"]["2027-02"]["fatos"]["fatos"]}
    jan = {f["id"]: f for f in tudo["edicoes"]["2027-01"]["fatos"]["fatos"]}
    assert (fev["A2"]["valor"], fev["A2"]["ref"]) == (28.1, "2026-11")
    assert (jan["A2"]["valor"], jan["A2"]["ref"]) == (27.8, "2026-10")
    assert (fev["A7"]["valor"], fev["A7"]["ref"]) == (3.41, "2027-01")
    assert fev["A2"]["serie"][0] == {"ref": "2025-12", "valor": 27.2}
    assert (fev["A9"]["ref_inicio"], fev["A9"]["ref"]) == ("2026-10", "2026-12")


def test_anbima_total_bate_com_o_prototipo(tudo):
    vol = tudo["anbima"]["volume"]
    total_tri = sum(vol[s]["total"]["BR"] for s in ("trad", "alta", "private")) / 1e6
    assert round(total_tri, 2) == 9.47


def _fatos(tudo, ed="2027-02"):
    return copy.deepcopy(tudo["edicoes"][ed]["fatos"])


def _fato(d, iid):
    return next(f for f in d["fatos"] if f["id"] == iid)


CASOS = [
    ("id fora da lista", lambda d: _fato(d, "A1").update(id="Z1"), "lista fechada"),
    ("texto livre", lambda d: _fato(d, "A1").update(comentario="qualquer coisa"), "não previstos"),
    ("estado inválido", lambda d: _fato(d, "A1").update(estado="talvez"), "estado"),
    ("valor não numérico", lambda d: _fato(d, "A1").update(valor="49,6"), "número"),
    ("valor booleano", lambda d: _fato(d, "A1").update(valor=True), "número"),
    ("unidade fora da lista", lambda d: _fato(d, "A1").update(unidade="porcento"), "unidade"),
    ("natureza trocada", lambda d: _fato(d, "A1").update(natureza="P"), "natureza"),
    ("mês inválido", lambda d: _fato(d, "A1").update(ref="2026-13"), "mês inválido"),
    ("referência no futuro", lambda d: _fato(d, "A1").update(ref="2027-03"), "depois do mês da edição"),
    ("série com último ponto diferente", lambda d: _fato(d, "A2")["serie"][-1].update(valor=1.0), "último ponto"),
    ("série fora de ordem", lambda d: _fato(d, "A2")["serie"].reverse(), "ordem"),
    ("var com período inválido", lambda d: _fato(d, "A1")["var"].update(periodo="ano"), "var"),
    ("par ausente", lambda d: d["fatos"].remove(_fato(d, "M1_ATRASO")), "falta M1_ATRASO"),
    ("UF faltando", lambda d: d["por_uf"]["A4"]["valores"].pop("SP"), "27 UFs"),
    ("faixa de renda errada", lambda d: d["por_renda"]["A4"]["faixas"].pop(), "faixas"),
    ("perfil que não soma 1", lambda d: d["por_uf"]["A7_PERFIL"]["valores"]["SP"].update(idades=[0.5] * 5), "somar 1"),
    ("edição trocada", lambda d: d.update(edicao="2027-01"), "edicao"),
]


@pytest.mark.parametrize("nome,mudar,trecho", CASOS, ids=[c[0] for c in CASOS])
def test_fatos_invalidos_sao_recusados(cfg, tudo, nome, mudar, trecho):
    d = _fatos(tudo)
    mudar(d)
    with pytest.raises(edicao.ErroEdicao, match=trecho):
        edicao.validar_fatos(d, cfg, "2027-02")


def test_leitura_exige_apelido_e_nao_aceita_email(cfg, tudo):
    apelidos = {s["apelido"] for s in cfg["socios"]["socios"]}
    lei = copy.deepcopy(tudo["edicoes"]["2027-02"]["leitura"])
    edicao.validar_leitura(lei, "2027-02", apelidos)
    with pytest.raises(edicao.ErroEdicao, match="apelido"):
        edicao.validar_leitura({**lei, "autor": "desconhecido"}, "2027-02", apelidos)
    with pytest.raises(edicao.ErroEdicao, match="e-mail"):
        edicao.validar_leitura({**lei, "manchete": "fale com alguem" + "@" + "exemplo.invalido"}, "2027-02", apelidos)


def test_anbima_sem_credito_e_recusada(tudo):
    d = copy.deepcopy(tudo["anbima"])
    d["credito"] = "sem fonte"
    with pytest.raises(edicao.ErroEdicao, match="crédito"):
        edicao.validar_anbima(d, "2026-09")
