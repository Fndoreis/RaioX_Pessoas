"""U-NUM (TESTS.md): trava de números (RN07; ARQUITETURA 6.3).

Os casos ficam em tests/fixtures/u_num.json e rodam também em JS (tests/functions/numeros.test.mjs).
Aqui, além dos casos, conferimos que Python e JS dão exatamente a mesma resposta (tipo, trecho e detalhe).
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from raiox_pessoas import numeros

RAIZ = Path(__file__).resolve().parents[1]
DADOS = json.loads((RAIZ / "tests" / "fixtures" / "u_num.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("caso", DADOS["casos"], ids=[c["nome"] for c in DADOS["casos"]])
def test_u_num(caso):
    tipos = [p["tipo"] for p in numeros.validar(caso["texto"], caso["citados"], DADOS["fatos"])]
    assert tipos == caso["esperado"]


@pytest.mark.skipif(not shutil.which("node"), reason="node ausente")
def test_u_num_python_e_js_dao_o_mesmo_resultado():
    script = (
        "const v=require(process.argv[1]);const d=JSON.parse(require('fs').readFileSync(process.argv[2],'utf8'));"
        "process.stdout.write(JSON.stringify(d.casos.map(c=>v.validar(c.texto,c.citados,d.fatos))));"
    )
    saida = subprocess.run(["node", "-e", script, str(RAIZ / "site" / "numeros.js"),
                            str(RAIZ / "tests" / "fixtures" / "u_num.json")],
                           capture_output=True, text=True, encoding="utf-8", check=True).stdout
    py = [numeros.validar(c["texto"], c["citados"], DADOS["fatos"]) for c in DADOS["casos"]]
    assert json.loads(saida) == py


def test_u_num_fatos_reais_do_repositorio_aceitam_citacao_correta():
    fatos = json.loads((RAIZ / "tests" / "fixtures" / "edicoes_teste" / "2027-02" / "fatos.json").read_text(encoding="utf-8"))
    texto = "Em nov/2026, as dívidas tomavam 28,1% da renda; o crédito somava R$ 3,9 tri."
    citados = [{"id_fato": "A2", "valor_exibido": "28,1%"}, {"id_fato": "A5", "valor_exibido": "R$ 3,9 tri"}]
    assert numeros.validar(texto, citados, fatos) == []


@pytest.mark.parametrize("caso", DADOS["citar"], ids=[c["nome"] for c in DADOS["citar"]])
def test_u_num_citacao_automatica(caso):
    citados = numeros.citar(caso["texto"], DADOS["fatos"])
    assert citados == caso["esperado"]
    assert [p["tipo"] for p in numeros.validar(caso["texto"], citados, DADOS["fatos"])] == caso["problemas"]


@pytest.mark.skipif(not shutil.which("node"), reason="node ausente")
def test_u_num_citacao_igual_em_python_e_js():
    script = (
        "const v=require(process.argv[1]);const d=JSON.parse(require('fs').readFileSync(process.argv[2],'utf8'));"
        "const f=JSON.parse(require('fs').readFileSync(process.argv[3],'utf8'));"
        "process.stdout.write(JSON.stringify([d.citar.map(c=>v.citar(c.texto,d.fatos)),"
        "v.citar('Em nov/2026, 28,1% da renda; crédito de R$ 3,9 tri; 3,41 milhões no Tesouro; 81% endividadas.',f)]));"
    )
    real = RAIZ / "tests" / "fixtures" / "edicoes_teste" / "2027-02" / "fatos.json"
    saida = subprocess.run(["node", "-e", script, str(RAIZ / "site" / "numeros.js"),
                            str(RAIZ / "tests" / "fixtures" / "u_num.json"), str(real)],
                           capture_output=True, text=True, encoding="utf-8", check=True).stdout
    fatos_real = json.loads(real.read_text(encoding="utf-8"))
    py = [[numeros.citar(c["texto"], DADOS["fatos"]) for c in DADOS["citar"]],
          numeros.citar("Em nov/2026, 28,1% da renda; crédito de R$ 3,9 tri; 3,41 milhões no Tesouro; 81% endividadas.",
                        fatos_real)]
    assert json.loads(saida) == py
    assert len(py[1]) == 4
