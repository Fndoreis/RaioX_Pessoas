"""Gera site/dados/edicoes.js a partir de config/, edicoes/ e manual/anbima/.

O painel é estático (ARQUITETURA E4): o arquivo gerado vai para o git e o Cloudflare Pages
publica a pasta site/ sem passo de build. O teste confere que o arquivo está em dia.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import config as cfgmod
from .edicao import carregar_tudo

SAIDA = cfgmod.RAIZ / "site" / "dados" / "edicoes.js"
CABECALHO = "// Gerado por `python -m raiox_pessoas site`. Não edite à mão.\n"


def montar(cfg: dict | None = None, **pastas) -> dict:
    cfg = cfg or cfgmod.carregar()
    tudo = carregar_tudo(cfg, **pastas)
    cat = cfg["indicadores"]
    return {
        "catalogo": {
            "indicadores": cat["indicadores"],
            "por_uf": cat["por_uf"],
            "faixas_renda": cat["faixas_renda"],
            "faixas_idade": cat["faixas_idade"],
        },
        "socios": {s["apelido"]: s["exibicao"] for s in cfg["socios"]["socios"]},
        "edicoes": tudo["edicoes"],
        "anbima": tudo["anbima"],
    }


def gerar_texto(dados: dict) -> str:
    corpo = json.dumps(dados, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    # "</" nunca aparece cru dentro de <script> (evita fechar a tag por engano)
    corpo = corpo.replace("</", "<\\/")
    return CABECALHO + "window.RAIOX=" + corpo + ";\n"


def gerar(saida: Path = SAIDA) -> Path:
    texto = gerar_texto(montar())
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(texto, encoding="utf-8", newline="\n")
    return saida


def em_dia(saida: Path = SAIDA) -> bool:
    return saida.exists() and saida.read_text(encoding="utf-8") == gerar_texto(montar())
