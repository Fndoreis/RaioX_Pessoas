"""T0.3: site/dados/edicoes.js é gerado de edicoes/ e está em dia no git."""

import json

from raiox_pessoas import site


def test_arquivo_do_site_em_dia():
    assert site.em_dia(), "rode `python -m raiox_pessoas site` e faça o commit de site/dados/edicoes.js"


def test_geracao_reprodutivel():
    assert site.gerar_texto(site.montar()) == site.gerar_texto(site.montar())


def test_conteudo_gerado():
    texto = site.gerar_texto(site.montar())
    corpo = texto.split("window.RAIOX=", 1)[1].rstrip(";\n")
    dados = json.loads(corpo.replace("<\\/", "</"))
    assert sorted(dados["edicoes"]) == ["2026-12", "2027-01", "2027-02"]
    assert dados["socios"]["socio1"] == "Sócio 1"
    assert dados["anbima"]["ref"] == "2026-09"
    assert "@" not in corpo


def test_fecha_script_escapado():
    dados = {"x": "</script><script>alert(1)</script>"}
    assert "</script>" not in site.gerar_texto(dados)
