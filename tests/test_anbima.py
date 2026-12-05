"""I3 / T3.4: comando anbima (U-ANB). Planilhas fictícias com o layout da ANBIMA, geradas pelo openpyxl.

As planilhas reais ficam fora do git (dados_manuais/**/*.xlsx); a conferência com elas é manual (TESTS).
"""

import zipfile
from pathlib import Path

import openpyxl
import pytest

from raiox_pessoas import __main__ as cli
from raiox_pessoas import anbima
from raiox_pessoas.edicao import ler_json

REG = ["TOTAL", "SP", "RJ", "MG", "ES", "SUL", "CENTRO-OESTE", "NORDESTE", "NORTE"]
PESO = [0, 0.4, 0.15, 0.1, 0.02, 0.13, 0.08, 0.09, 0.03]  # o TOTAL é a soma das regiões


def _linha(rotulo, br):
    vals = [round(br * p, 1) for p in PESO[1:]]
    return [rotulo, round(sum(vals), 1), *vals]


def _bloco(cab, escala, layout):
    """Linhas de um segmento; partes somam o total."""
    f, e, t, pp, cx, pv = (100 * escala, 20 * escala, 300 * escala, 50 * escala, 10 * escala, 40 * escala)
    if layout == "varejo":
        pp, cx = pp + cx, 0
    total = f + e + t + pp + cx + pv
    linhas = [_linha(cab, total), [None],
              _linha("1. FUNDOS DE INVESTIMENTO 555 / FMP [1]", f), _linha("RENDA FIXA", f / 2),
              _linha("ACOES [1]", f / 4),
              _linha("2. FUNDOS ESTRUTURADOS / ETF", e),
              _linha("3. TÍTULOS E VALORES MOBILIÁRIOS", t), _linha("RENDA VARIÁVEL", t / 3), _linha("AÇÕES", t / 4),
              _linha("RENDA FIXA", 2 * t / 3), _linha("TÍTULOS PÚBLICOS", t / 5), _linha("TÍTULOS PRIVADOS", t / 3),
              _linha("CDB/RDB", t / 6), _linha("LETRAS DE CRÉDITO AGRÍCOLA (LCA)", t / 20),
              _linha("CERTIFICADO DE RECEBÍVEIS AGRÍCOLAS (CRA)", t / 30), _linha("LETRAS DE CRÉDITO IMOBILIÁRIO (LCI)", t / 25),
              _linha("CERTIFICADO DE RECEBÍVEIS IMOBILIÁRIOS (CRI)", t / 35), _linha("DEBÊNTURES", t / 15)]
    if layout == "varejo":
        linhas += [_linha("4. POUPANÇA [2]", pp)]
    else:
        linhas += [_linha("4. CAIXA", pp + cx), _linha("POUPANÇA", pp), _linha("CAIXA", cx)]
    linhas += [_linha("5. PREVIDÊNCIA", pv), [None]]
    return linhas


def _aba(ws, titulo, blocos):
    ws.title = titulo
    ws.append(["ANBIMA | ESTATÍSTICAS"])
    ws.append([None])
    ws.append([None, *REG])
    for b in blocos:
        for r in b:
            ws.append(r)


def _planilha(pasta: Path, seg: str, nome: str, extra=None) -> Path:
    wb = openpyxl.Workbook()
    for i, (titulo, esc) in enumerate((("Pág. 1 - Volume Financeiro", 1000), ("Pág. 2 - Número de Contas", 7))):
        ws = wb.active if i == 0 else wb.create_sheet()
        if seg == "varejo":
            blocos = [_bloco("VAREJO TRADICIONAL[1] [2]", esc, "varejo"), _bloco("VAREJO ALTA RENDA [1] [2]", 2 * esc, "varejo"),
                      [["1 Não incluem ..."]]]
        else:
            blocos = [_bloco("TOTAL", 3 * esc, "private")]
        _aba(ws, titulo, blocos)
    if extra:
        extra(wb)
    (pasta / seg).mkdir(parents=True, exist_ok=True)
    p = pasta / seg / nome
    wb.save(p)
    return p


VAR = "Estatistica_de_Varejo_202609_b658f63ba8.xlsx"
PRI = "Estatistica_de_Private_V2_202609_b11cdf2276.xlsx"


@pytest.fixture
def pasta(tmp_path):
    _planilha(tmp_path, "varejo", VAR)
    _planilha(tmp_path, "private", PRI)
    return tmp_path


def test_extrai_e_soma_fecha(pasta):
    d = anbima.processar(pasta)
    assert d["ref"] == "2026-09" and "ANBIMA" in d["credito"]
    assert set(d["volume"]) == set(d["contas"]) == {"trad", "alta", "private"}
    v = d["volume"]
    assert v["trad"]["fundos"]["BR"] == pytest.approx(100_000, rel=1e-3)
    assert v["alta"]["fundos"]["BR"] == pytest.approx(200_000, rel=1e-3)
    assert v["trad"]["caixa"] == dict.fromkeys(anbima.REGIOES.values(), 0.0)  # Varejo não tem caixa
    assert v["private"]["caixa"]["BR"] == pytest.approx(30_000, rel=1e-3)
    assert v["private"]["poup"]["BR"] == pytest.approx(150_000, rel=1e-3)
    assert v["trad"]["acoes"]["BR"] == pytest.approx(75_000, rel=1e-3)  # AÇÕES de TVM, não ACOES de fundos
    assert v["trad"]["deb"]["BR"] == pytest.approx(20_000, rel=1e-2)
    assert anbima.conferir_somas(d) == []


def test_soma_que_nao_fecha_recusa(tmp_path):
    def estraga(wb):
        ws = wb.worksheets[0]
        for row in ws.iter_rows():
            if row[0].value == "2. FUNDOS ESTRUTURADOS / ETF":
                row[1].value = row[1].value * 3
                break
    _planilha(tmp_path, "varejo", VAR, extra=estraga)
    _planilha(tmp_path, "private", PRI)
    with pytest.raises(anbima.ErroAnbima, match="soma"):
        anbima.processar(tmp_path)


def test_rotulo_ausente_recusa(tmp_path):
    def tira(wb):
        for ws in wb.worksheets:
            for row in ws.iter_rows():
                if row[0].value == "5. PREVIDÊNCIA":
                    row[0].value = "5. OUTRA COISA"
    _planilha(tmp_path, "varejo", VAR)
    _planilha(tmp_path, "private", PRI, extra=tira)
    with pytest.raises(anbima.ErroAnbima, match="prev: rótulo não encontrado"):
        anbima.processar(tmp_path)


def test_nome_fora_do_padrao_e_meses_diferentes(tmp_path):
    _planilha(tmp_path, "varejo", "planilha.xlsx")
    with pytest.raises(anbima.ErroAnbima, match="nome fora do padrão"):
        anbima.achar_planilhas(tmp_path)
    (tmp_path / "varejo" / "planilha.xlsx").unlink()
    _planilha(tmp_path, "varejo", VAR)
    _planilha(tmp_path, "private", "Estatistica_de_Private_V2_202608_aa.xlsx")
    with pytest.raises(anbima.ErroAnbima, match="meses diferentes"):
        anbima.processar(tmp_path)


def _com_entrada(p: Path, nome: str, conteudo: bytes = b"x") -> Path:
    with zipfile.ZipFile(p, "a") as z:
        z.writestr(nome, conteudo)
    return p


@pytest.mark.parametrize("entrada", ["xl/vbaProject.bin", "xl/activeX/activeX1.bin", "xl/embeddings/obj.bin",
                                     "../fora.txt", "xl/externalLinks/externalLink1.bin", "xl/outro.xlsm"])
def test_pre_checagem_recusa(pasta, entrada):
    p = _com_entrada(pasta / "varejo" / VAR, entrada)
    with pytest.raises(anbima.ErroAnbima, match="conteúdo proibido"):
        anbima.pre_checar(p)


def test_vinculo_externo_tolerado_e_nao_seguido(pasta):
    """DEC-041: as planilhas reais trazem xl/externalLinks/; o arquivo é aceito e o vínculo nunca é aberto."""
    rels = (b'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            b'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/externalLinkPath"'
            b' Target="file:///F:/nao/existe.xls" TargetMode="External"/></Relationships>')
    p = _com_entrada(pasta / "varejo" / VAR, "xl/externalLinks/externalLink1.xml", b"<externalLink/>")
    _com_entrada(p, "xl/externalLinks/_rels/externalLink1.xml.rels", rels)
    anbima.pre_checar(p)
    assert anbima.processar(pasta)["ref"] == "2026-09"


def test_limites_de_tamanho(pasta, monkeypatch):
    p = pasta / "varejo" / VAR
    monkeypatch.setattr(anbima, "MAX_ARQUIVO", 100)
    with pytest.raises(anbima.ErroAnbima, match="bytes, acima"):
        anbima.pre_checar(p)
    monkeypatch.setattr(anbima, "MAX_ARQUIVO", 10**7)
    monkeypatch.setattr(anbima, "MAX_ENTRADAS", 3)
    with pytest.raises(anbima.ErroAnbima, match="entradas"):
        anbima.pre_checar(p)
    monkeypatch.setattr(anbima, "MAX_ENTRADAS", 200)
    monkeypatch.setattr(anbima, "MAX_DESCOMPACTADO", 100)
    with pytest.raises(anbima.ErroAnbima, match="descompactados"):
        anbima.pre_checar(p)


def test_nao_e_zip(tmp_path):
    p = tmp_path / VAR
    p.write_bytes(b"nao sou zip")
    with pytest.raises(anbima.ErroAnbima, match="zip"):
        anbima.pre_checar(p)


def test_comando_grava_sem_commit(pasta, tmp_path, monkeypatch, capsys):
    saida = tmp_path / "manual"
    monkeypatch.setattr(anbima, "PASTA_ANBIMA", saida)
    monkeypatch.setattr(anbima, "destino", lambda d, pasta=saida: pasta / f"{d['ref']}.json")
    monkeypatch.setattr(anbima, "gravar", lambda d, f=anbima.gravar: f(d, saida))
    monkeypatch.setattr(cli.config, "RAIZ", tmp_path)
    monkeypatch.setattr(anbima, "commitar", lambda destino: pytest.fail("não deveria commitar"))
    assert cli.main(["anbima", "--pasta", str(pasta), "--sem-commit"]) == 0
    gravado = ler_json(saida / "2026-09.json")
    assert gravado["ref"] == "2026-09"
    assert cli.main(["anbima", "--pasta", str(pasta), "--sem-commit"]) == 0
    assert "já está igual" in capsys.readouterr().out


def test_comando_erro_nao_grava(tmp_path, monkeypatch):
    monkeypatch.setattr(anbima, "gravar", lambda d: pytest.fail("não deveria gravar"))
    assert cli.main(["anbima", "--pasta", str(tmp_path)]) == 2


def test_xxe_nao_e_expandido(pasta):
    """S-XLSX: XML com entidade externa é recusado pelo defusedxml, sem ler o arquivo apontado."""
    p = pasta / "varejo" / VAR
    with zipfile.ZipFile(p) as z:
        partes = {i.filename: z.read(i.filename) for i in z.infolist()}
    assert partes["xl/workbook.xml"].startswith(b"<workbook")
    partes["xl/workbook.xml"] = b'<!DOCTYPE x [<!ENTITY e SYSTEM "file:///C:/Windows/win.ini">]>' + partes["xl/workbook.xml"]
    with zipfile.ZipFile(p, "w") as z:
        for nome, dados in partes.items():
            z.writestr(nome, dados)
    with pytest.raises(anbima.ErroAnbima, match="ilegível") as e:
        anbima.ler(p)
    cadeia, x = [], e.value
    while x is not None:
        cadeia.append(type(x))
        x = x.__cause__ or x.__context__
    assert any(c.__module__.startswith("defusedxml") for c in cadeia), cadeia
