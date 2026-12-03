"""T0.2: S-SEG (e-mail e segredo), S-B3 (RN05) e S-WF (ARQUITETURA 7.2)."""

from pathlib import Path

import pytest

from raiox_pessoas import seguranca

# Montados em partes para que este arquivo não dispare a própria varredura.
DOMINIO = "b3" + ".com" + ".br"
EMAIL = "fulano" + "@" + "exemplo.com"
CHAVE_ANT = "sk-" + "ant-" + "a" * 30
TOKEN_GH = "ghp" + "_" + "A" * 36


def test_repositorio_limpo():
    """Nenhum arquivo versionado tem e-mail, segredo, domínio proibido ou workflow inseguro."""
    achados = seguranca.varrer_tudo()
    assert achados == [], "\n".join(map(str, achados))


@pytest.mark.parametrize("conteudo,tipo", [
    (f"contato: {EMAIL}", "e-mail"),
    (f"key = '{CHAVE_ANT}'", "chave Anthropic"),
    (f"token: {TOKEN_GH}", "token GitHub"),
    ("-----BEGIN " + "PRIVATE KEY-----", "chave privada"),
])
def test_detecta_segredos(tmp_path: Path, conteudo, tipo):
    (tmp_path / "x.py").write_text(conteudo, encoding="utf-8")
    achados = seguranca.varrer_segredos(["x.py"], tmp_path)
    assert any(a.tipo == tipo for a in achados)


def test_detecta_dominio_proibido_em_codigo_mas_nao_em_doc(tmp_path: Path):
    (tmp_path / "a.py").write_text(f"URL = 'https://www.{DOMINIO}/x'", encoding="utf-8")
    (tmp_path / "b.md").write_text(f"Fonte: {DOMINIO}", encoding="utf-8")
    (tmp_path / "c.js").write_text(f"// {DOMINIO.upper()}", encoding="utf-8")
    achados = seguranca.varrer_dominios(["a.py", "b.md", "c.js"], [DOMINIO], [], tmp_path)
    assert {a.arquivo for a in achados} == {"a.py", "c.js"}
    assert seguranca.varrer_dominios(["a.py"], [DOMINIO], ["a.py"], tmp_path) == []


WF_BOM = """
on: push
permissions:
  contents: read
jobs:
  j:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@0123456789abcdef0123456789abcdef01234567
      - run: echo "$ALGO"
        env:
          ALGO: ${{ inputs.x }}
"""


def test_workflow_bom_passa():
    assert seguranca.checar_workflow(WF_BOM, "bom.yml") == []


@pytest.mark.parametrize("trocar,por,trecho", [
    ("permissions:\n  contents: read\n", "", "sem 'permissions'"),
    ("contents: read", "contents: write", "além de contents: read"),
    ("@0123456789abcdef0123456789abcdef01234567", "@v4", "sem SHA"),
    ('echo "$ALGO"', "echo ${{ inputs.x }}", "dentro de run"),
    ('echo "$ALGO"', "echo ${{ github.event.issue.title }}", "dentro de run"),
])
def test_workflow_inseguro_e_apontado(trocar, por, trecho):
    achados = seguranca.checar_workflow(WF_BOM.replace(trocar, por), "ruim.yml")
    assert any(trecho in a.tipo for a in achados), achados
