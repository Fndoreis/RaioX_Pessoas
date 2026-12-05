"""Camada manual: manual/AAAA-MM.json (I3, T3.3; H06, RN01, RN02, RN14; ARQUITETURA 9.2).

O sócio digita M1, M1_ATRASO, M2, M3, M5 e M6 na aba "Dados manuais". A Function confere o login,
troca o e-mail pelo apelido e dispara o workflow `dados-manuais`, que chama

    python -m raiox_pessoas manual --mes AAAA-MM --autor APELIDO --registros '<json>'

Aqui o JSON é tratado como entrada não confiável: só campos previstos, ids da lista em
config/fontes.yaml (manuais), link https de domínio permitido, pesquisa com período de campo e
amostra, M2 com categorias fechadas. Se um registro falhar, nada é gravado.

Formato gravado:
    {"mes": "2026-12", "registros": {"M3": {"valor", "unidade", "ref", "natureza", "fonte_nome", "link",
                                             "periodo_campo"?, "amostra"?, "tabela"?, "autor", "data"}}}
"""

from __future__ import annotations

import json
import math
import re
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from .config import RAIZ
from .datas import distancia, validar_mes
from .ufs import UFS

PASTA_MANUAL = RAIZ / "manual"
RE_MES = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
RE_DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_ENTRADA = 64 * 1024  # o mesmo limite da Function /api/manual
MAX_TEXTO = 200
CAMPOS_ENTRADA = {"id", "valor", "ref", "fonte_nome", "link", "periodo_campo", "amostra", "tabela"}
CAMPOS_GRAVADOS = CAMPOS_ENTRADA - {"id"} | {"unidade", "natureza", "autor", "data"}
RECORTES_M2 = ("uf", "idade", "genero")


class ErroManual(ValueError):
    """Entrada da camada manual recusada. Nada é gravado."""


def _texto(v, onde: str, obrigatorio: bool = True) -> str | None:
    if v is None or (isinstance(v, str) and not v.strip()):
        if obrigatorio:
            raise ErroManual(f"{onde}: obrigatório")
        return None
    if not isinstance(v, str) or len(v) > MAX_TEXTO or any(ord(c) < 32 for c in v):
        raise ErroManual(f"{onde}: texto inválido (até {MAX_TEXTO} caracteres, sem controle)")
    if "@" in v:
        raise ErroManual(f"{onde}: nenhum e-mail no repositório (DEC-032)")
    return v.strip()


def _numero(v, onde: str) -> float:
    if isinstance(v, bool) or not isinstance(v, int | float) or not math.isfinite(v):
        raise ErroManual(f"{onde}: número inválido {v!r}")
    return float(v)


def checar_link(link, dominios: list[str], onde: str) -> str:
    link = _texto(link, onde) or ""
    try:
        u = urlsplit(link)
        host = (u.hostname or "").lower()
    except ValueError as e:
        raise ErroManual(f"{onde}: link inválido") from e
    if u.scheme != "https" or u.username or u.password or u.port not in (None, 443):
        raise ErroManual(f"{onde}: o link precisa ser https, sem usuário nem porta")
    if not any(host == d or host.endswith("." + d) for d in dominios):
        raise ErroManual(f"{onde}: domínio {host!r} fora dos permitidos para este indicador")
    return link


def _tabela_m2(linhas, faixas_idade: list[str], generos: list[str], faixa, onde: str) -> list[list]:
    """CSV colado (recorte,categoria,valor) ou lista de trios. Devolve trios ordenados e validados."""
    if isinstance(linhas, str):
        trios = []
        for n, ln in enumerate(linhas.strip().splitlines(), 1):
            partes = [p.strip() for p in ln.split(",")]
            if n == 1 and [p.lower() for p in partes] == ["recorte", "categoria", "valor"]:
                continue
            if len(partes) != 3:
                raise ErroManual(f"{onde}: linha {n} precisa de 3 colunas (recorte,categoria,valor)")
            try:
                trios.append([partes[0].lower(), partes[1], float(partes[2])])
            except ValueError as e:
                raise ErroManual(f"{onde}: linha {n}: valor não numérico") from e
    elif isinstance(linhas, list):
        trios = linhas
    else:
        raise ErroManual(f"{onde}: tabela inválida")
    categorias = {"uf": list(UFS), "idade": list(faixas_idade), "genero": list(generos)}
    vistos: dict[str, dict] = {r: {} for r in RECORTES_M2}
    for t in trios:
        if not isinstance(t, list) or len(t) != 3:
            raise ErroManual(f"{onde}: cada linha é [recorte, categoria, valor]")
        rec, cat, v = t
        if rec not in categorias:
            raise ErroManual(f"{onde}: recorte {rec!r} fora de {RECORTES_M2}")
        cat = cat.upper() if rec == "uf" and isinstance(cat, str) else cat
        cat = cat.lower() if rec == "genero" and isinstance(cat, str) else cat
        if cat not in categorias[rec]:
            raise ErroManual(f"{onde}: categoria {cat!r} fora da lista de {rec}")
        if cat in vistos[rec]:
            raise ErroManual(f"{onde}: {rec}/{cat} repetido")
        v = _numero(v, f"{onde}/{rec}/{cat}")
        if not faixa[0] <= v <= faixa[1]:
            raise ErroManual(f"{onde}/{rec}/{cat}: {v} fora da faixa {faixa}")
        vistos[rec][cat] = v
    if vistos["uf"] and len(vistos["uf"]) != len(UFS):
        raise ErroManual(f"{onde}: por UF, precisa das 27 UFs (vieram {len(vistos['uf'])})")
    if not vistos["uf"]:
        raise ErroManual(f"{onde}: a tabela precisa ao menos das 27 UFs")
    for rec in ("idade", "genero"):
        if vistos[rec] and len(vistos[rec]) != len(categorias[rec]):
            raise ErroManual(f"{onde}: por {rec}, precisa de todas as categorias {categorias[rec]}")
    return [[rec, c, vistos[rec][c]] for rec in RECORTES_M2 for c in categorias[rec] if c in vistos[rec]]


def validar_registro(iid: str, r: dict, mes: str, cfg: dict, autor: str, data: str) -> dict:
    """Um registro de entrada -> registro gravado. Levanta ErroManual se algo estiver fora."""
    man = cfg["fontes"]["manuais"]
    cat = cfg["indicadores"]["indicadores"]
    onde = f"manual {mes}/{iid}"
    if iid not in man:
        raise ErroManual(f"{onde}: indicador fora da lista da camada manual")
    extras = set(r) - CAMPOS_ENTRADA
    if extras:
        raise ErroManual(f"{onde}: campos não previstos {sorted(extras)}")
    m = man[iid]
    natureza = cat[iid]["natureza"]
    valor = _numero(r.get("valor"), onde + ".valor")
    if not m["faixa"][0] <= valor <= m["faixa"][1]:
        raise ErroManual(f"{onde}: valor {valor} fora da faixa plausível {m['faixa']}")
    ref = r.get("ref")
    if not isinstance(ref, str) or not RE_MES.match(ref):
        raise ErroManual(f"{onde}: data de referência AAAA-MM obrigatória")
    if ref > mes:
        raise ErroManual(f"{onde}: referência {ref} depois do mês {mes}")
    out = {"valor": valor, "unidade": m["unidade"], "ref": ref, "natureza": natureza,
           "fonte_nome": _texto(r.get("fonte_nome"), onde + ".fonte_nome"),
           "link": checar_link(r.get("link"), m["dominios"], onde + ".link"),
           "autor": autor, "data": data}
    campo = _texto(r.get("periodo_campo"), onde + ".periodo_campo", obrigatorio=natureza == "P")
    amostra = r.get("amostra")
    if natureza == "P":  # RN02: pesquisa sempre com período de campo e amostra
        if isinstance(amostra, bool) or not isinstance(amostra, int) or amostra <= 0:
            raise ErroManual(f"{onde}: pesquisa precisa do tamanho da amostra (inteiro positivo)")
        out["periodo_campo"], out["amostra"] = campo, amostra
    elif campo is not None or amostra is not None:
        raise ErroManual(f"{onde}: período de campo e amostra só valem para pesquisa")
    if r.get("tabela") not in (None, "", []):
        if not m.get("tabela"):
            raise ErroManual(f"{onde}: só o M2 aceita tabela por recorte")
        out["tabela"] = _tabela_m2(r["tabela"], cfg["indicadores"]["faixas_idade"], cfg["fontes"]["generos_m2"],
                                   m["faixa"], onde + ".tabela")
    return out


def validar_arquivo(dados: dict, mes: str, cfg: dict) -> None:
    """Confere um manual/AAAA-MM.json já gravado (comando validar e testes)."""
    apelidos = {s["apelido"] for s in cfg["socios"]["socios"]}
    if dados.get("mes") != mes or not isinstance(dados.get("registros"), dict) or set(dados) != {"mes", "registros"}:
        raise ErroManual(f"manual {mes}: precisa de 'mes' e 'registros'")
    for iid, r in dados["registros"].items():
        if set(r) - CAMPOS_GRAVADOS:
            raise ErroManual(f"manual {mes}/{iid}: campos não previstos {sorted(set(r) - CAMPOS_GRAVADOS)}")
        if r.get("autor") not in apelidos or not RE_DATA.match(str(r.get("data", ""))):
            raise ErroManual(f"manual {mes}/{iid}: autor (apelido) e data obrigatórios")
        entrada = {k: v for k, v in r.items() if k in CAMPOS_ENTRADA}
        refeito = validar_registro(iid, entrada, mes, cfg, r["autor"], r["data"])
        if refeito != r:
            raise ErroManual(f"manual {mes}/{iid}: registro diferente do esquema (unidade ou natureza alterada?)")


def ler_entrada(texto: str) -> list[dict]:
    if len(texto.encode("utf-8")) > MAX_ENTRADA:
        raise ErroManual(f"entrada acima de {MAX_ENTRADA} bytes")
    try:
        regs = json.loads(texto)
    except json.JSONDecodeError as e:
        raise ErroManual(f"entrada não é JSON: {e.msg}") from e
    if not isinstance(regs, list) or not regs or not all(isinstance(r, dict) for r in regs):
        raise ErroManual("entrada: lista de registros não vazia")
    ids = [r.get("id") for r in regs]
    if len(set(ids)) != len(ids):
        raise ErroManual("entrada: indicador repetido")
    return regs


def aplicar(mes: str, autor: str, texto: str, cfg: dict, pasta: Path = PASTA_MANUAL, agora: datetime | None = None) -> Path:
    """Valida tudo e só então grava manual/AAAA-MM.json, mesclando com o que já havia no mês."""
    validar_mes(mes)
    if autor not in {s["apelido"] for s in cfg["socios"]["socios"]}:
        raise ErroManual(f"autor {autor!r} não é apelido de sócio")
    data = (agora or datetime.now(UTC)).strftime("%Y-%m-%d")
    novos = {r.get("id"): validar_registro(str(r.get("id")), {k: v for k, v in r.items() if k != "id"}, mes, cfg, autor, data)
             for r in ler_entrada(texto)}
    destino = pasta / f"{mes}.json"
    atual = json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else {"mes": mes, "registros": {}}
    validar_arquivo(atual, mes, cfg)
    atual["registros"].update(novos)
    for dono, m in cfg["indicadores"]["indicadores"].items():
        if m.get("par") and (dono in novos) != (m["par"] in novos):
            raise ErroManual(f"{dono} e {m['par']} entram juntos (mesma pesquisa)")
    atual["registros"] = dict(sorted(atual["registros"].items()))
    pasta.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(atual, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return destino


def carregar(cfg: dict, pasta: Path = PASTA_MANUAL) -> dict[str, dict]:
    """{mes: dados} de todos os manual/AAAA-MM.json, validados."""
    out = {}
    for p in sorted(pasta.glob("*.json")):
        if RE_MES.match(p.stem):
            dados = json.loads(p.read_text(encoding="utf-8"))
            validar_arquivo(dados, p.stem, cfg)
            out[p.stem] = dados
    return out


def mais_recentes(todos: dict[str, dict], ate: str) -> dict[str, dict]:
    """Para cada indicador, o registro de maior referência digitado até o mês `ate` (inclusive)."""
    out: dict[str, dict] = {}
    for mes in sorted(m for m in todos if m <= ate):
        for iid, r in todos[mes]["registros"].items():
            if iid not in out or r["ref"] >= out[iid]["ref"]:
                out[iid] = {**r, "mes": mes}
    return out


def fatos_manuais(todos: dict[str, dict], mes: str, cfg: dict) -> tuple[list[dict], dict]:
    """Fatos e o recorte por UF (M2) para a edição `mes`. Sem registro, o indicador fica de fora."""
    man = cfg["fontes"]["manuais"]
    fatos, por_uf = [], {}
    for iid, r in sorted(mais_recentes(todos, mes).items()):
        estado = "defasado" if distancia(mes, r["ref"]) > man[iid]["defasagem_max"] else "ok"
        fatos.append({"id": iid, "valor": r["valor"], "unidade": r["unidade"], "ref": r["ref"],
                      "fonte": man[iid]["fonte"], "natureza": r["natureza"], "estado": estado})
        ufs = {c: v for rec, c, v in r.get("tabela", []) if rec == "uf"}
        if ufs:
            por_uf[iid] = {"ref": r["ref"], "brasil": r["valor"], "valores": {u: ufs[u] for u in UFS}}
    return fatos, por_uf

