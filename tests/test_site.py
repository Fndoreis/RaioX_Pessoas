"""T0.3 e I4: site/dados/edicoes.js é gerado de edicoes/ e está em dia no git."""

import json

from raiox_pessoas import site
from raiox_pessoas.config import RAIZ

FIXTURES = RAIZ / "tests" / "fixtures" / "edicoes_teste"  # as 3 edições de teste saíram de edicoes/ (DEC-050)


def test_arquivo_do_site_em_dia():
    assert site.em_dia(), "rode `python -m raiox_pessoas site` e faça o commit de site/dados/edicoes.js"


def test_geracao_reprodutivel():
    assert site.gerar_texto(site.montar()) == site.gerar_texto(site.montar())


def test_conteudo_gerado():
    texto = site.gerar_texto(site.montar(pasta=FIXTURES))
    corpo = texto.split("window.RAIOX=", 1)[1].rstrip(";\n")
    dados = json.loads(corpo.replace("<\\/", "</"))
    assert sorted(dados["edicoes"]) == ["2026-12", "2027-01", "2027-02"]
    assert dados["socios"]["socio1"] == "Sócio 1"
    assert dados["anbima"]["ref"] == "2026-09"
    assert "@" not in corpo


def test_fecha_script_escapado():
    dados = {"x": "</script><script>alert(1)</script>"}
    assert "</script>" not in site.gerar_texto(dados)


def test_fontes_com_link_https():
    dados = site.montar()
    assert dados["fontes"]["BCB_SGS"]["link"].startswith("https://www3.bcb.gov.br/")
    assert all(f["link"].startswith("https://") and f["nome"] and f["licenca"] for f in dados["fontes"].values())


def test_link_manual_fora_dos_dominios_nao_vai_ao_painel():
    """T4.6: arquivo de manual/ editado à mão com link ruim: o painel recebe só o nome da fonte."""
    cfg = site.cfgmod.carregar()
    regs = {"M5": {"link": "https://www.anbima.com.br/raio-x", "fonte_nome": "ANBIMA"},
            "M6": {"link": "javascript:alert(1)", "fonte_nome": "BCB"},
            "M1": {"link": "https://outro.exemplo.org/x", "fonte_nome": "CNC"}}
    out = site._links_permitidos(regs, cfg)
    assert out["M5"]["link"] == "https://www.anbima.com.br/raio-x"
    assert out["M6"]["link"] is None and out["M1"]["link"] is None
    assert out["M6"]["fonte_nome"] == "BCB"
