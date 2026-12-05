"""I2: SCR.data (U-AGR), Tesouro Direto (U-TD), CVM, PNAD e população adulta, e o ciclo com tudo junto.

Sem rede: os arquivos grandes são substituídos por arquivos pequenos e fictícios com o mesmo layout.
"""

import io
import json
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import pytest

from raiox_pessoas import ciclo, config, cvm, edicao, ibge, scr, tesouro
from raiox_pessoas import fontes as F
from raiox_pessoas.datas import ant
from raiox_pessoas.ufs import CODIGO_IBGE, UFS

AGORA = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
FIXTURE = Path(__file__).parent / "fixtures" / "ciclo_2026-12_brutos.json"


@pytest.fixture(scope="module")
def cfg():
    return config.carregar()


# ---------- SCR.data (U-AGR) ----------

CAB_SCR = ("data_base;uf;segmento;cliente;cnae_ocupacao;porte;modalidade;submodalidade;origem;indexador;numero_de_operacoes;"
           "a_vencer_ate_90_dias;a_vencer_de_91_ate_360_dias;a_vencer_de_361_ate_1080_dias;a_vencer_de_1081_ate_1800_dias;"
           "a_vencer_de_1801_ate_5400_dias;a_vencer_acima_de_5400_dias;carteira_a_vencer;vencido_de_15_ate_90_dias;"
           "vencido_acima_de_90_dias;carteira_vencida;carteira_ativa;carteira_inadimplencia;ativo_problematico")
PORTES = ["Até 1 salário mínimo", "Mais de 1 a 2 salários mínimos", "Mais de 2 a 3 salários mínimos",
          "Mais de 3 a 5 salários mínimos", "Mais de 5 a 10 salários mínimos", "Mais de 10 a 20 salários mínimos",
          "Acima de 20 salários mínimos", "Sem rendimento", "Indisponível"]


def _br(v):
    return f"{v:.2f}".replace(".", ",")


def _linha_scr(uf, cliente, porte, ativa, inad, data="2026-10-31"):
    zeros = ";".join(['"0,00"'] * 10)
    return (f'"{data}";"{uf}";"Banco";"{cliente}";"Outros";"{porte}";"Empréstimos";"x";"Sem destinação específica";'
            f'"Prefixado";"-1";{zeros};"{_br(ativa)}";"{_br(inad)}";"0,00"')


def csv_scr(data="2026-10-31", portes=PORTES):
    linhas = [CAB_SCR]
    for k, uf in enumerate(UFS):
        for j, porte in enumerate(portes):
            linhas.append(_linha_scr(uf, "PF", porte, 1000.0 + 10 * k, (j + 1) * 10.0 if uf != "SP" else 0.0, data))
        linhas.append(_linha_scr(uf, "PJ", "Grande", 5000.0, 4000.0, data))
    return "\n".join(linhas) + "\n"


def test_scr_agrega_pf_por_uf_e_faixa():
    r = scr.agregar(io.StringIO(csv_scr()))
    assert r["ref"] == "2026-10"
    assert r["por_uf"]["SP"] == 0.0  # PJ fica de fora: em SP a carteira PF não tem atraso
    ativa_ac = 1010.0 * 9
    assert r["por_uf"]["AC"] == round(sum((j + 1) * 10.0 for j in range(9)) / ativa_ac * 100, 2)
    faixas = {x["faixa"]: x["valor"] for x in r["por_renda"]}
    assert list(faixas) == ["ate_1", "de_1_a_2", "de_2_a_5", "de_5_a_10", "de_10_a_20", "acima_20"]
    # "2 a 3" e "3 a 5" somam carteiras: (30 + 40) por UF, sobre 2 carteiras por UF (SP sem atraso)
    tot_ativa = sum(1000.0 + 10 * k for k in range(27))
    assert faixas["de_2_a_5"] == round((30 + 40) * 26 / (2 * tot_ativa) * 100, 2)


def test_scr_recusa_porte_novo_e_mes_misturado():
    with pytest.raises(F.ErroFonte, match="porte fora da lista"):
        scr.agregar(io.StringIO(csv_scr(portes=PORTES + ["Mais de 50 salários"])))
    misturado = csv_scr() + _linha_scr("AC", "PF", PORTES[0], 1, 0, "2026-09-30") + "\n"
    with pytest.raises(F.ErroFonte, match="um mês"):
        scr.agregar(io.StringIO(misturado))
    with pytest.raises(F.ErroFonte, match="colunas ausentes"):
        scr.agregar(io.StringIO("data_base;uf\n"))


def _zip(nome_csv: str, texto: str) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(nome_csv, texto.encode("utf-8-sig"))
    return b.getvalue()


# ---------- CVM ----------

CAB_CVM = "TP_FUNDO_CLASSE;CNPJ_FUNDO_CLASSE;DENOM_SOCIAL;DT_COMPTC;VERSAO;NR_COTST_PF_PB;NR_COTST_PF_VAREJO;JUSTIF"


def csv_cvm(mes, classes, varejo=100, pb=5):
    a, m = mes.split("-")
    dia = {"02": "28"}.get(m, "30")
    linhas = [CAB_CVM] + [f"CLASSES - FIF;{k:014d};Fundo {k};{a}-{m}-{dia};1;{pb};{varejo};texto" for k in range(classes)]
    return "\n".join(linhas) + "\n"


def test_cvm_soma_varejo_e_private_e_fica_com_a_maior_versao():
    texto = CAB_CVM + "\nC;1;F;2026-09-30;1;5;100;x\nC;1;F;2026-09-30;2;7;90;x\nC;2;G;2026-09-30;1;0;10;x\n"
    r = cvm.somar(io.StringIO(texto))
    assert r == {"ref": "2026-09", "cotistas_pf": 7 + 90 + 10, "varejo": 100, "private": 7, "classes": 2}


def test_cvm_recusa_contagem_invalida():
    with pytest.raises(F.ErroFonte, match="contagem"):
        cvm.somar(io.StringIO(CAB_CVM + "\nC;1;F;2026-09-30;1;-3;100;x\n"))


# ---------- Tesouro Direto (U-TD) ----------

CAB_TD = ("Codigo do Investidor;Data de Adesao;Estado Civil;Genero;Profissao;Idade;UF do Investidor;"
          "Cidade do Investidor;Pais do Investidor;Situacao da Conta;Operou 12 Meses")


def _td(cod, adesao, gen, idade, uf, sit="A", op="S"):
    return f"{cod};{adesao};Solteiro(a);{gen};ENGENHEIRO;{idade};{uf};CIDADE;BRASIL;{sit};{op}"


def base_td():
    """Arquivos por ano de adesão. Em cada UF: 50 mulheres e 50 homens ativos, 20 por faixa de idade."""
    por_ano = {2025: [], 2026: []}
    cod = 1
    idades = ["020", "030", "040", "050", "070"]
    for uf in UFS:
        for k in range(100):
            ano = 2025 if k % 2 else 2026
            adesao = f"15/{(k % 9) + 1:02d}/{ano}"
            por_ano[ano].append(_td(cod, adesao, "F" if k < 50 else "M", idades[k % 5], uf))
            cod += 1
    especiais = [
        _td(900001, "01/01/1900", "M", "040", "SP"),          # pessoa jurídica
        _td(900002, "10/09/2026", "N", "040", "SP"),          # instituição de caridade
        _td(900003, "10/09/2026", "M", "00*", "SP"),          # idade com erro
        _td(900004, "10/09/2026", "M", "040", "SP", op="N"),  # não operou em 12 meses (não é ativo, mas é novo)
        _td(900005, "10/09/2026", "F", "040", "RJ"),          # novo no mês...
        _td(900005, "12/09/2026", "F", "040", "RJ"),          # ...com conta em duas instituições
        _td(900006, "10/09/2026", "M", "040", "MG"),          # adesão em set/2026, mas já tinha conta antes:
        _td(900006, "10/03/2025", "M", "040", "MG"),          # não é novo
    ]
    por_ano[2026] += [e for e in especiais if "/2026" in e or "/1900" in e]
    por_ano[2025] += [e for e in especiais if "/2025" in e]
    return {a: CAB_TD + "\n" + "\n".join(v) + "\n" for a, v in por_ano.items()}


def _agregar_td(ref="2026-09"):
    return _agregar_textos(base_td(), ref)


def _agregar_textos(textos, ref):
    ag = tesouro.Agregador(ref)
    ag.candidatos_do_mes(io.StringIO(textos[int(ref[:4])]))
    for a in sorted(textos):
        ag.ler(io.StringIO(textos[a]))
    return ag.resultado()


def test_tesouro_conta_codigos_unicos_e_aplica_as_exclusoes():
    r = _agregar_td()
    # 27 UFs × 100 + 900005 (uma vez, apesar das duas linhas) + 900006; fora: PJ, gênero N, idade 00*, não operou
    assert r["ativos"]["total"] == 27 * 100 + 2
    assert r["descartadas"] == {"pessoa_juridica_ou_data": 1, "genero": 1, "idade": 1}
    assert r["por_uf"]["RJ"]["total"] == 101 and r["por_uf"]["RJ"]["mulheres"] == 51
    assert r["por_uf"]["AC"]["idades"] == [20, 20, 20, 20, 20]
    # novos em set/2026: 900004, 900005 e os da base com adesão em 15/09/2026 (900006 já tinha conta)
    base_set = sum(1 for k in range(100) if k % 2 == 0 and (k % 9) + 1 == 9) * 27
    assert r["novos_no_mes"] == base_set + 2
    assert r["max_adesao"] == "2026-09"


def test_tesouro_perfil_soma_1_e_grupo_pequeno_vira_none():
    r = _agregar_td()
    p = tesouro.perfil(r["por_uf"]["AC"])
    assert p == {"mulheres": 0.5, "idades": [0.2, 0.2, 0.2, 0.2, 0.2]}
    pequeno = {"total": 25, "mulheres": 19, "idades": [5, 5, 5, 5, 5]}
    assert tesouro.perfil(pequeno) is None  # RN10: 19 mulheres e 6 homens
    assert tesouro.mascarar(19) == "< 20" and tesouro.mascarar(20) == 20


def test_tesouro_recusa_layout_novo():
    with pytest.raises(F.ErroFonte, match="colunas ausentes"):
        tesouro.Agregador("2026-09").ler(io.StringIO("Codigo;Data\n1;01/01/2026\n"))


def test_tesouro_catalogo_e_ref():
    resp = {"result": {"resources": [
        {"url": "https://x/download/investidorestesourodireto2026.zip", "last_modified": "2026-10-07T12:54:48"},
        {"url": "https://x/download/investidorestesourodireto2026.csv", "last_modified": "2026-10-07T12:54:45"},
        {"url": "https://x/download/investidorestesourodiretoate2017.zip", "last_modified": "2026-10-07T12:55:01"},
    ]}}
    rec = tesouro.recursos(Fixo(resp))
    assert sorted(rec) == [2017, 2026] and tesouro.ref_publicada(rec) == "2026-09"


class Fixo:
    def __init__(self, resposta):
        self.resposta = resposta

    def get_json(self, url, params=None):
        return self.resposta


# ---------- IBGE: população adulta ----------

def resposta_6407(ano="2025"):
    cab = {"V": "Valor", "D1C": "UF", "D2C": "Variável", "D3C": "Ano"}
    linhas = [cab]
    for cod in CODIGO_IBGE:
        for g in ibge.GRUPOS_18_MAIS:
            linhas.append({"V": "100", "D1C": str(cod), "D2C": "606", "D3C": ano, "D5C": str(g)})
    return linhas


def test_adultos_soma_os_grupos_de_18_anos_ou_mais():
    a = ibge.adultos(Fixo(resposta_6407()))
    assert a["ano"] == 2025 and a["valores"]["SP"] == 0.7 and a["brasil"] == round(0.7 * 27, 3)


def test_adultos_recusa_uf_faltando():
    with pytest.raises(F.ErroFonte):
        ibge.adultos(Fixo(resposta_6407()[:-7]))


# ---------- calcular: A7 (um ponto), A9 (trimestre móvel, variação em 12 meses) ----------

def test_um_ponto_so_sem_serie_nem_variacao(cfg):
    c = cfg["fontes"]["coleta"]["A7"]
    fato, alertas = ciclo.calcular("A7", c, [("2026-09", 3_210_000.0)], None, "2026-12", "R")
    assert fato == {"id": "A7", "unidade": "milhões", "fonte": "TESOURO_TD", "natureza": "R", "valor": 3.21,
                    "ref": "2026-09", "estado": "defasado"}
    assert [a["tipo"] for a in alertas] == ["defasado"]


def test_renda_da_pnad_usa_a_variacao_em_12_meses_do_ibge(cfg):
    c = cfg["fontes"]["coleta"]["A9"]
    renda = [("2026-08", 3792.0), ("2026-09", 3798.0), ("2026-10", 3812.0)]
    var12 = [("2026-09", 3.6), ("2026-10", 3.5)]
    fato, alertas = ciclo.calcular("A9", c, renda, None, "2026-12", "P", var12)
    assert (fato["valor"], fato["ref"], fato["ref_inicio"], fato["estado"]) == (3812.0, "2026-10", "2026-08", "ok")
    assert fato["var"] == {"valor": 3.5, "unidade": "%", "periodo": "12m"}
    assert fato["fonte"] == "IBGE_SIDRA_6390" and alertas == []


# ---------- ciclo com todas as fontes (I-CIC do I2) ----------

class Arquivos(ciclo.Reprodutor):
    """Responde o JSON gravado e serve arquivos fictícios no lugar dos grandes."""

    def __init__(self, registro, arquivos: dict[str, bytes], catalogo: dict):
        super().__init__(registro)
        self.arquivos = arquivos
        self.catalogo = catalogo
        self.baixados = []

    def get_json(self, url, params=None):
        if url == tesouro.URL_CKAN:
            return self.catalogo
        return super().get_json(url, params)

    def baixar(self, url, destino, limite_bytes=0):
        if url not in self.arquivos:
            raise F.ErroFonte(f"{url}: HTTP 404")
        destino.write_bytes(self.arquivos[url])
        self.baixados.append(destino)
        return destino

    def cauda(self, url, n=65536):
        if url not in self.arquivos:
            raise F.ErroFonte(f"{url}: HTTP 404")
        return self.arquivos[url][-n:]


def arquivos_ficticios():
    arqs = {scr.URL.format(ano=2026): _zip("scrdata_202610.csv", csv_scr())}
    classes = {"2026-12": 10, "2026-11": 300, "2026-10": 990}  # out ainda chegando; nov e dez parciais
    for k in range(3, 17):
        classes.setdefault(ant("2026-12", k), 1000)
    for mes, n in classes.items():
        arqs[cvm.URL.format(aaaamm=mes.replace("-", ""))] = csv_cvm(mes, n, varejo=10_000 + (mes == "2026-09") * 100).encode("latin-1")
    td = base_td()
    catalogo = {"result": {"resources": []}}
    for ano, texto in td.items():
        url = f"https://td.invalido/download/investidorestesourodireto{ano}.zip"
        arqs[url] = _zip(f"investidorestesourodireto{ano}.csv", texto)
        catalogo["result"]["resources"].append({"url": url, "last_modified": "2026-10-07T12:00:00"})
    return arqs, catalogo


@pytest.fixture
def cfg_teste(cfg):
    """A base fictícia do Tesouro tem 2.702 investidores: a faixa plausível real (milhões) a recusaria."""
    import copy

    c = copy.deepcopy(cfg)
    c["fontes"]["coleta"]["A7"]["faixa"] = [0, 30]
    return c


def test_ciclo_com_todas_as_fontes(cfg_teste):
    cfg = cfg_teste
    registro = json.loads(FIXTURE.read_text(encoding="utf-8"))["respostas"]
    arqs, catalogo = arquivos_ficticios()
    cli = Arquivos(registro, arqs, catalogo)
    fatos, checagem, brutos = ciclo.rodar(cli, "2026-12", cfg, AGORA)
    edicao.validar_fatos(fatos, cfg, "2026-12")
    f = {x["id"]: x for x in fatos["fatos"]}
    assert set(f) == {"A1", "A2", "A3", "A5", "A6", "A7", "A8", "A9", "A10"}
    assert f["A7"]["valor"] == round((27 * 100 + 2) / 1e6, 4) and f["A7"]["ref"] == "2026-09"
    # CVM: out/2026 tem 99% das classes de set, mas nov tem 30%: o corte fica em nov
    assert f["A8"]["ref"] == "2026-10" and f["A8"]["estado"] == "ok" and len(f["A8"]["serie"]) == 12
    assert (f["A9"]["valor"], f["A9"]["ref"], f["A9"]["var"]["periodo"]) == (3812.0, "2026-10", "12m")
    assert fatos["por_renda"]["A4"]["ref"] == "2026-10" and fatos["por_uf"]["A4"]["valores"]["SP"] == 0.0
    assert set(fatos["por_uf"]) == {"A4", "ADULTOS", "A7_PERFIL", "A7_POR_MIL"}
    assert fatos["por_uf"]["ADULTOS"]["ano"] == 2025
    assert fatos["por_uf"]["A7_PERFIL"]["brasil"]["total"] == 27 * 100 + 2
    # nenhum microdado nos brutos (RN10): só agregados, sem códigos de investidor
    texto = json.dumps(brutos, ensure_ascii=False)
    assert "900005" not in texto and "ENGENHEIRO" not in texto
    # os arquivos baixados foram apagados (RNF08)
    assert cli.baixados and not any(p.exists() for p in cli.baixados)
    tipos = sorted({a["tipo"] for a in checagem["alertas"]})
    assert "erro_de_fonte" not in tipos


def test_uma_fonte_de_arquivo_fora_do_ar_nao_derruba_as_outras(cfg_teste):
    cfg = cfg_teste
    registro = json.loads(FIXTURE.read_text(encoding="utf-8"))["respostas"]
    arqs, catalogo = arquivos_ficticios()
    arqs = {u: b for u, b in arqs.items() if "td.invalido" not in u}
    fatos, checagem, _ = ciclo.rodar(Arquivos(registro, arqs, catalogo), "2026-12", cfg, AGORA)
    f = {x["id"]: x for x in fatos["fatos"]}
    assert f["A7"]["estado"] == "indisponivel" and f["A8"]["estado"] == "ok"
    assert "A7_PERFIL" not in fatos["por_uf"] and "A4" in fatos["por_uf"]
    assert any(a["tipo"] == "erro_de_fonte" and "Tesouro" in a["detalhe"] for a in checagem["alertas"])


def test_disponibilidade_das_fontes_de_arquivo(cfg):
    registro = json.loads(FIXTURE.read_text(encoding="utf-8"))["respostas"]
    arqs, catalogo = arquivos_ficticios()

    class Leve(Arquivos):
        def get_json(self, url, params=None):
            if "bcdata.sgs" in url:
                return [{"data": "01/10/2026", "valor": "1"}]
            if "apisidra" in url and "last%201" in url:
                return [{"V": "Valor"}, {"V": "1", "D3C": "202610"}]
            return super().get_json(url, params)

    d = ciclo.disponibilidade(Leve(registro, arqs, catalogo), "2026-12", cfg)
    assert d["A4"] == {"ultima": "2026-10", "esperada": "2026-10", "disponivel": True}
    assert d["A7"]["ultima"] == "2026-09" and not d["A7"]["disponivel"]
    assert d["A8"]["ultima"] == "2026-10" and d["A8"]["disponivel"]
    assert d["A9"]["disponivel"]


def test_tesouro_avisa_arquivo_anual_desatualizado():
    rec = {2021: {"url": "u", "modificado": "2026-05-03"}, 2025: {"url": "u", "modificado": "2026-12-05"},
           2026: {"url": "u", "modificado": "2026-11-20"}}
    assert tesouro.desatualizados(rec) == [{"ano": 2021, "modificado": "2026-05-03"}]
    t = {**_agregar_td(), "arquivos_desatualizados": tesouro.desatualizados(rec)}
    _, _, alertas = ciclo.recortes({"tesouro": t}, "2026-12", {"fontes": {}})
    assert [(a["id"], a["tipo"]) for a in alertas][0] == ("A7", "fonte_desatualizada")
