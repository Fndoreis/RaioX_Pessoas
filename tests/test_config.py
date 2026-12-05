"""T0.1: config/ carrega e recusa o que viola as regras (DEC-032, ARQUITETURA E8, RN05)."""

import copy

import pytest

from raiox_pessoas import config


@pytest.fixture(scope="module")
def cfg():
    return config.carregar()


def test_config_real_carrega(cfg):
    assert cfg["ia"]["modelo"] == "claude-opus-5-5"
    assert cfg["ia"]["teto_brl"] == 50
    assert "b3" + ".com.br" in cfg["fontes"]["dominios_proibidos"]
    assert {"A2", "A7", "M4"} <= set(cfg["indicadores"]["indicadores"])


def _mudar(cfg, caminho, valor):
    c = copy.deepcopy(cfg)
    alvo = c
    for chave in caminho[:-1]:
        alvo = alvo[chave]
    alvo[caminho[-1]] = valor
    return c


@pytest.mark.parametrize(
    "caminho,valor,trecho",
    [
        (("socios", "socios"), [{"apelido": "fulano" + "@" + "exemplo.invalido", "exibicao": "x"}], "e-mail"),
        (("socios", "socios"), [{"apelido": "a", "exibicao": "A"}, {"apelido": "a", "exibicao": "B"}], "repetido"),
        (("ia", "ferramentas"), True, "sem ferramentas"),
        (("ia", "teto_brl"), 0, "teto_brl"),
        (("ia", "cambio_brl_por_usd"), -1, "cambio"),
        (("ia", "preco_fallback_usd_por_milhao"), {"entrada": 5}, "preco_fallback"),
        (("ia", "max_tokens"), {"conferencia": 4000, "checagem": 8000}, "max_tokens"),
        (("ia", "max_tokens"), {"conferencia": 4000, "checagem": 8000, "rascunho": 200000}, "max_tokens"),
        (("ia", "margem_entrada"), -1, "margem_entrada"),
        (("indicadores", "indicadores", "A2", "natureza"), "X", "natureza"),
        (("indicadores", "indicadores", "A2", "formato"), "outro", "formato"),
        (("indicadores", "indicadores", "M1", "par"), "NAO_EXISTE", "par"),
        (("fontes", "fontes", "BCB_SGS", "series"), {"Z9": [1]}, "lista fechada"),
        (("fontes", "dominios_proibidos"), [], "RN05"),
        (("fontes", "fontes", "BCB_SGS", "link"), "http://www3.bcb.gov.br/sgspub/", "T4.6"),
        (("indicadores", "indicadores", "A2", "quebras"), [{"ref": "2025-13", "nota": "x"}], "RN12"),
        (("indicadores", "indicadores", "A2", "quebras"), [{"ref": "2025-01", "nota": " "}], "RN12"),
    ],
)
def test_config_invalida_e_recusada(cfg, caminho, valor, trecho):
    with pytest.raises(config.ErroConfig, match=trecho):
        config.validar(_mudar(cfg, caminho, valor))
