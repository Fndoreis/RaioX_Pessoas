"""Gera site/dados/edicoes.js a partir de config/, edicoes/ e manual/anbima/.

O painel é estático (ARQUITETURA E4): o arquivo gerado vai para o git e o Cloudflare Pages
publica a pasta site/ sem passo de build. O teste confere que o arquivo está em dia.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import config as cfgmod
from . import manual, publicacao
from .edicao import PASTA_EDICOES, carregar_tudo, ler_json
from .ia import PASTA_CUSTOS

SAIDA = cfgmod.RAIZ / "site" / "dados" / "edicoes.js"
CABECALHO = "// Gerado por `python -m raiox_pessoas site`. Não edite à mão.\n"


def montar(cfg: dict | None = None, pasta_manual: Path = manual.PASTA_MANUAL, pasta_custos: Path = PASTA_CUSTOS,
           **pastas) -> dict:
    cfg = cfg or cfgmod.carregar()
    tudo = carregar_tudo(cfg, **pastas)
    todas = tudo["edicoes"]
    visiveis = {m: _publica(ed, cfg) for m, ed in todas.items() if publicacao.visivel(ed)}
    meses_manual = manual.carregar(cfg, pasta_manual)
    cat = cfg["indicadores"]
    return {
        "catalogo": {
            "indicadores": cat["indicadores"],
            "por_uf": cat["por_uf"],
            "faixas_renda": cat["faixas_renda"],
            "faixas_idade": cat["faixas_idade"],
        },
        "socios": {s["apelido"]: s["exibicao"] for s in cfg["socios"]["socios"]},
        # nome, licença e página de cada fonte automática, para o ⓘ e o CSV (T4.5, T4.6)
        "fontes": {fid: {k: f[k] for k in ("nome", "licenca", "link")} for fid, f in cfg["fontes"]["fontes"].items()},
        # I6: no painel só entram as edições publicadas (e as de teste); a aberta vai para a prévia
        "edicoes": visiveis,
        "previa": _previa(todas, cfg, pastas.get("pasta", PASTA_EDICOES)),
        "custos": _custos(cfg, pasta_custos),
        "contador": publicacao.contador(todas),
        "anbima": tudo["anbima"],
        # último registro de cada indicador manual, com nome da fonte e link (RN01), e o esquema do formulário
        "manual": _links_permitidos(manual.mais_recentes(meses_manual, max(meses_manual)) if meses_manual else {}, cfg),
        "manuais": {iid: {k: m[k] for k in ("unidade", "faixa", "defasagem_max")} | {"tabela": bool(m.get("tabela"))}
                    for iid, m in cfg["fontes"]["manuais"].items()},
    }


def _publica(ed: dict, cfg: dict) -> dict:
    out = {k: ed[k] for k in ("fatos", "leitura", "publicado", "erros") if k in ed}
    errata = publicacao.errata(ed, cfg)
    if errata:
        out["errata"] = errata
    return out


def _previa(todas: dict, cfg: dict, pasta: Path) -> dict | None:
    """H11: a edição aberta, com bloqueios do servidor, alertas e o que o sócio decide na tela (RN08, RN21)."""
    abertas = [m for m, ed in todas.items() if not publicacao.visivel(ed)]
    if not abertas:
        return None
    mes = max(abertas)
    ed = todas[mes]
    # vídeo e justificativas o sócio resolve na própria prévia; os outros bloqueios dependem de nova coleta ou assinatura
    indisp = publicacao.indisponiveis(ed["fatos"], cfg)
    bloq = publicacao.bloqueios(mes, cfg, pasta, video_confirmado=True, justificativas=dict.fromkeys(indisp, "x"))
    chk = ed.get("checagem", {})
    alertas = [{"origem": "ciclo", "tipo": a.get("tipo", ""), "id": a.get("id"), "detalhe": a.get("detalhe", "")}
               for a in chk.get("alertas", [])]
    alertas += [{"origem": "ia", "tipo": a.get("tipo", ""), "id": a.get("id"), "detalhe": a.get("mensagem", "")}
                for a in chk.get("ia", {}).get("alertas", [])]
    anteriores = [m for m in todas if m < mes and "publicado" in todas[m]]
    if anteriores:  # RN08: data de referência igual à da edição anterior é alerta, não bloqueio
        refs = {f["id"]: f["ref"] for f in todas[max(anteriores)]["fatos"]["fatos"] if f.get("estado") != "indisponivel"}
        alertas += [{"origem": "ciclo", "tipo": "mesma_ref", "id": f["id"],
                     "detalhe": f"mesma data de referência da edição {max(anteriores)} ({f['ref']})"}
                    for f in ed["fatos"]["fatos"] if refs.get(f["id"]) == f.get("ref")]
    # camada manual que ainda não chegou à edição: o painel omite o número; a prévia avisa
    cat = cfg["indicadores"]["indicadores"]
    tem = {f["id"] for f in ed["fatos"]["fatos"]} | set(ed["fatos"].get("por_uf") or {})
    pares = {c["par"] for c in cat.values() if c.get("par")}
    faltam = sorted(i for i, c in cat.items() if c.get("manual") and i not in tem and i not in pares and i != "M4")
    if faltam:
        alertas.append({"origem": "ciclo", "tipo": "manual_ausente", "id": None,
                        "detalhe": f"sem dado digitado: {', '.join(faltam)}. Digite na aba Dados manuais e rode o "
                                   "ciclo de novo; sem isso, a edição sai sem esses números"})
    return {"mes": mes, "fatos": ed["fatos"], "leitura": ed["leitura"], "alertas": alertas, "bloqueios": bloq,
            "indisponiveis": indisp, "aviso_ia": chk.get("ia", {}).get("aviso")}


def _custos(cfg: dict, pasta: Path) -> dict:
    """H17: o acumulado do mês mais recente em custos/ (estimado: tokens × preço da tabela em config)."""
    meses = sorted(q.stem for q in pasta.glob("*.json")) if pasta.exists() else []
    total = ler_json(pasta / f"{meses[-1]}.json").get("total_brl", 0) if meses else 0
    return {"mes": meses[-1] if meses else None, "total_brl": total, "teto_brl": cfg["ia"]["teto_brl"], "estimado": True}


def _links_permitidos(regs: dict[str, dict], cfg: dict) -> dict[str, dict]:
    """T4.6: o link digitado só vai ao painel se for https e de domínio permitido para o indicador.

    O workflow dados-manuais já recusa o resto; aqui é a segunda barreira, para o caso de um arquivo
    em manual/ editado à mão. Link recusado vira None e o painel mostra só o nome da fonte.
    """
    man = cfg["fontes"]["manuais"]
    out = {}
    for iid, r in regs.items():
        try:
            link = manual.checar_link(r.get("link"), man[iid]["dominios"], iid)
        except (manual.ErroManual, KeyError):
            link = None
        out[iid] = {**r, "link": link}
    return out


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
