"""U-DEF, U-QUAL e I-CIC do I1: deflação, estados, alertas e ciclo reprodutível com respostas gravadas."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from raiox_pessoas import ciclo, config, edicao
from raiox_pessoas import fontes as F

FIXTURE = Path(__file__).parent / "fixtures" / "ciclo_2026-12_brutos.json"
AGORA = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def cfg():
    return config.carregar()


def _serie(inicio, valores):
    from raiox_pessoas.datas import ant
    return [(ant(inicio, -k), v) for k, v in enumerate(valores)]


C_TAXA = {"fonte": "BCB_SGS", "codigo": 1, "unidade": "%", "var": "p.p.", "defasagem": 2, "faixa": [0, 100], "variacao_maxima": 1}
C_SALDO = {**C_TAXA, "unidade": "R$ trilhões", "var": "%", "escala": 1e-6, "deflacionar": True, "faixa": [0.1, 10], "variacao_maxima": 3}


def test_taxa_ok_com_variacao_em_pontos():
    fato, alertas = ciclo.calcular("A3", C_TAXA, _serie("2025-08", [5.0 + k / 10 for k in range(15)]), None, "2026-12", "R")
    assert fato["estado"] == "ok" and fato["ref"] == "2026-10"
    assert fato["valor"] == 6.4 and fato["var"] == {"valor": 0.1, "unidade": "p.p.", "periodo": "mes"}
    assert len(fato["serie"]) == 12 and fato["serie"][-1] == {"ref": "2026-10", "valor": 6.4}
    assert alertas == []


def test_defasado_quando_o_mes_esperado_nao_chegou():
    fato, alertas = ciclo.calcular("A3", C_TAXA, _serie("2025-08", [5.0] * 14), None, "2026-12", "R")
    assert fato["ref"] == "2026-09" and fato["estado"] == "defasado"
    assert [a["tipo"] for a in alertas] == ["defasado"]


def test_deflacao_leva_a_reais_do_ultimo_ipca():
    """U-DEF: valor real = nominal × índice(base) ÷ índice(mês); base = último mês com IPCA."""
    bruta = _serie("2026-08", [1_000_000, 1_000_000, 1_000_000, 1_050_000])  # ago a nov
    indice = _serie("2026-08", [100.0, 101.0, 102.0])  # ago a out (nov ainda não saiu)
    fato, _ = ciclo.calcular("A6", C_SALDO, bruta, indice, "2026-12", "R")
    assert fato["base_ipca"] == "2026-10" and fato["ref"] == "2026-10"  # nov fica de fora: sem IPCA
    assert [p["valor"] for p in fato["serie"]] == [1.02, 1.0099, 1.0]
    assert fato["var"]["valor"] == round((1.0 / 1.0099 - 1) * 100, 2)


def test_sem_ipca_o_saldo_fica_indisponivel():
    fato, alertas = ciclo.calcular("A6", C_SALDO, _serie("2026-01", [1e6] * 10), None, "2026-12", "R")
    assert fato["estado"] == "indisponivel" and "valor" not in fato
    assert alertas[0]["tipo"] == "fonte_indisponivel"


def test_fonte_que_falhou_vira_indisponivel():
    fato, alertas = ciclo.calcular("A2", C_TAXA, None, None, "2026-12", "R")
    assert fato == {"id": "A2", "unidade": "%", "fonte": "BCB_SGS_1", "natureza": "R", "ref": "2026-10", "estado": "indisponivel"}
    assert alertas[0]["tipo"] == "fonte_indisponivel"


def test_fora_da_faixa_nao_publica_o_numero():
    fato, alertas = ciclo.calcular("A3", C_TAXA, _serie("2025-08", [5.0] * 14 + [150.0]), None, "2026-12", "R")
    assert fato["estado"] == "indisponivel" and alertas[0]["tipo"] == "fora_da_faixa"


def test_variacao_atipica_e_lacuna_geram_alerta():
    bruta = _serie("2025-08", [5.0] * 14 + [7.0])
    _, alertas = ciclo.calcular("A3", C_TAXA, bruta, None, "2026-12", "R")
    assert "variacao_atipica" in [a["tipo"] for a in alertas]
    com_lacuna = [p for p in _serie("2025-08", [5.0] * 15) if p[0] != "2026-05"]
    _, alertas = ciclo.calcular("A3", C_TAXA, com_lacuna, None, "2026-12", "R")
    assert "lacuna" in [a["tipo"] for a in alertas]


def test_mes_futuro_da_fonte_e_ignorado():
    fato, _ = ciclo.calcular("A3", C_TAXA, _serie("2025-08", [5.0] * 20), None, "2026-12", "R")
    assert fato["ref"] == "2026-12"


def _gravadas():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["respostas"]


def test_ciclo_com_respostas_gravadas_e_reprodutivel(cfg):
    """I-CIC: mesmo insumo, mesmo fatos.json, e o fatos.json segue o contrato (RNF02).

    As respostas gravadas são as das APIs (SGS e SIDRA). Os arquivos grandes do I2 (SCR.data, CVM,
    Tesouro) não estão gravados: aqui saem indisponíveis; o ciclo com eles está em tests/test_i2.py.
    """
    a = ciclo.rodar(ciclo.Reprodutor(_gravadas()), "2026-12", cfg, AGORA)
    b = ciclo.rodar(ciclo.Reprodutor(_gravadas()), "2026-12", cfg, AGORA)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    fatos = {f["id"]: f for f in a[0]["fatos"]}
    edicao.validar_fatos(a[0], cfg, "2026-12")
    assert (fatos["A1"]["valor"], fatos["A1"]["ref"], fatos["A1"]["estado"]) == (50.02, "2026-09", "ok")
    assert (fatos["A2"]["valor"], fatos["A2"]["ref"]) == (26.64, "2026-09")
    assert (fatos["A3"]["valor"], fatos["A3"]["ref"]) == (6.13, "2026-10")
    assert fatos["A5"]["base_ipca"] == "2026-10" and round(fatos["A5"]["valor"], 2) == 4.72
    assert round(fatos["A6"]["valor"], 2) == 1.01
    assert (fatos["A10"]["valor"], fatos["A10"]["estado"]) == (4.63, "defasado")
    assert (fatos["A9"]["valor"], fatos["A9"]["ref"], fatos["A9"]["ref_inicio"]) == (3812.0, "2026-10", "2026-08")
    assert a[0]["por_uf"]["ADULTOS"]["ano"] == 2025
    assert [(x["tipo"], x["id"]) for x in a[1]["alertas"] if x["tipo"] != "erro_de_fonte"] == [
        ("defasado", "A10"), ("fonte_indisponivel", "A7"), ("fonte_indisponivel", "A8")]


def test_uma_fonte_fora_do_ar_nao_derruba_o_ciclo(cfg):
    """RNF07: sem o SIDRA, os indicadores do SGS que não dependem do IPCA continuam."""
    gravadas = [r for r in _gravadas() if "apisidra" not in r["url"]]
    fatos, checagem, _ = ciclo.rodar(ciclo.Reprodutor(gravadas), "2026-12", cfg, AGORA)
    estados = {f["id"]: f["estado"] for f in fatos["fatos"]}
    assert estados == {"A1": "ok", "A2": "ok", "A3": "ok", "A5": "indisponivel", "A6": "indisponivel", "A10": "indisponivel",
                       "A7": "indisponivel", "A8": "indisponivel", "A9": "indisponivel"}
    assert any(a["tipo"] == "erro_de_fonte" for a in checagem["alertas"])


def test_gravar_escreve_os_tres_arquivos(cfg, tmp_path):
    fatos, chec, brutos = ciclo.rodar(ciclo.Reprodutor(_gravadas()), "2026-12", cfg, AGORA)
    pasta = ciclo.gravar(tmp_path, fatos, chec, brutos)
    assert sorted(p.name for p in pasta.iterdir()) == ["brutos.json", "checagem.json", "fatos.json"]


class Ultimos:
    def __init__(self, sgs, sidra):
        self.sgs, self.sidra = sgs, sidra

    def get_json(self, url, params=None):
        if "apisidra" in url:
            if self.sidra is None:
                raise F.ErroFonte("fora do ar")
            return [{"V": "Valor"}, {"V": "1", "D2C": "2266", "D3C": self.sidra.replace("-", "")}]
        if "bcdata.sgs." not in url:
            raise F.ErroFonte("fora do ar")
        cod = int(url.split("bcdata.sgs.")[1].split("/")[0])
        a, m = self.sgs[cod].split("-")
        return [{"data": f"01/{m}/{a}", "valor": "1"}]

    def baixar(self, url, destino, limite_bytes=0):
        raise F.ErroFonte("fora do ar")

    def cauda(self, url, n=0):
        raise F.ErroFonte("fora do ar")


def test_disponibilidade(cfg):
    sgs = {29037: "2026-09", 29035: "2026-09", 21084: "2026-10", 20541: "2026-10", 7836: "2026-11"}
    d = ciclo.disponibilidade(Ultimos(sgs, "2026-10"), "2026-12", cfg)
    assert {k: v["disponivel"] for k, v in d.items()} == {"A1": True, "A2": True, "A3": True, "A5": True, "A6": True, "A10": False,
                                                       "A7": False, "A8": False, "A9": True, "A4": False}
    assert d["A6"]["ultima"] == "2026-10"  # limitado pelo IPCA
    d = ciclo.disponibilidade(Ultimos(sgs, None), "2026-12", cfg)
    assert not d["A5"]["disponivel"] and d["A5"]["ultima"] is None


def test_mes_invalido_e_recusado(cfg):
    with pytest.raises(ValueError, match="mês inválido"):
        ciclo.rodar(ciclo.Reprodutor([]), "2026-13", cfg, AGORA)
