"""Conferência dos números de uma edição contra as fontes (TESTS 3; PLAN T7.1; DEC-008).

Uso:  python ferramentas/conferir_fontes.py AAAA-MM [--saida arquivo.md]

Independente do ciclo de propósito: não importa nada de raiox_pessoas. Lê edicoes/AAAA-MM/fatos.json e
config/fontes.yaml, busca cada número direto na API pública da fonte (BCB SGS e IBGE SIDRA), refaz escala,
deflação pelo IPCA e variações, e escreve uma lista com, para cada número exibido, o link exato da fonte, o
valor bruto, o valor da edição e o resultado. Só leitura de APIs públicas; nada é gravado no repositório.

Fontes que só saem de arquivos grandes (Tesouro Direto, CVM, SCR.data) e a camada manual não são buscadas
aqui: a lista traz o link e o valor da edição, marcados "conferir à mão".
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
# O SIDRA publica cada grupo de idade arredondado em mil pessoas: 4 parcelas (total − menores) contra 7 (soma
# dos grupos de 18+) diferem em até 11 × 0,5 mil por UF. Acima disso é divergência de verdade.
TOL_ADULTOS = 0.0055  # milhões
TOTAL_IDADE, MENORES = 95253, (1140, 104868, 114535)  # SIDRA 6407, c58: total; 0–4, 5–13 e 14–17 anos
UF_IBGE = {"11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO", "21": "MA", "22": "PI",
           "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL", "28": "SE", "29": "BA", "31": "MG", "32": "ES",
           "33": "RJ", "35": "SP", "41": "PR", "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF"}
TOL = 0.00051  # o fato guarda 4 casas; a fonte, às vezes, mais
SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{c}/dados?formato=json&dataInicial={i}&dataFinal={f}"
SIDRA = "https://apisidra.ibge.gov.br/values/t/{t}/n1/all/v/{v}/p/{p}"


def buscar(url: str):
    req = urllib.request.Request(url, headers={"user-agent": "raiox-pf-conferencia", "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 (só https de fontes públicas, fixas acima)
        return json.loads(r.read().decode("utf-8"))


def ym_br(ym: str, dia: int = 1) -> str:
    a, m = ym.split("-")
    return f"{dia:02d}/{m}/{a}"


def sgs_mes(codigo: int, refs: list[str]) -> tuple[dict[str, float], str]:
    url = SGS.format(c=codigo, i=ym_br(min(refs)), f=ym_br(max(refs), 28))
    out = {}
    try:
        dados = buscar(url)
    except urllib.error.HTTPError as e:
        if e.code != 404:  # o SGS responde 404 quando não há dado no intervalo
            raise
        dados = []
    for linha in dados:
        _, m, a = linha["data"].split("/")
        out[f"{a}-{m}"] = float(linha["valor"])
    return out, url


def sidra_mes(tabela: int, variavel: int, refs: list[str]) -> tuple[dict[str, float], str]:
    url = SIDRA.format(t=tabela, v=variavel, p=",".join(r.replace("-", "") for r in sorted(set(refs))))
    out = {}
    for linha in buscar(url)[1:]:
        if linha.get("V") not in ("", "...", "-", "X"):
            out[f"{linha['D3C'][:4]}-{linha['D3C'][4:]}"] = float(linha["V"])
    return out, url


def conferir(mes: str) -> list[dict]:
    fatos = json.loads((RAIZ / "edicoes" / mes / "fatos.json").read_text(encoding="utf-8"))
    fon = yaml.safe_load((RAIZ / "config" / "fontes.yaml").read_text(encoding="utf-8"))
    col, ipca_cfg = fon["coleta"], fon["ipca_indice"]
    linhas = []

    def linha(id_, ref, edicao, fonte, link, bruto: object = "", ok=None, nota=""):
        estado = "conferir à mão" if ok is None else ("ok" if ok else "DIVERGE")
        linhas.append({"id": id_, "ref": ref, "edicao": edicao, "fonte": fonte, "link": link, "bruto": bruto,
                       "estado": estado, "nota": nota})

    for f in fatos["fatos"]:
        iid, c = f["id"], col.get(f["id"])
        if f.get("estado") == "indisponivel":
            linha(iid, f["ref"], "indisponível", f["fonte"], "", nota="não exibido como número")
            continue
        pontos = f.get("serie") or [{"ref": f["ref"], "valor": f["valor"]}]
        if c is None or c["fonte"] not in ("BCB_SGS", "IBGE_SIDRA"):
            linha(iid, f["ref"], f["valor"], f["fonte"], "", nota="arquivo grande ou camada manual")
            continue
        refs = [p["ref"] for p in pontos]
        if c.get("deflacionar") and not f.get("base_ipca"):
            linha(iid, f["ref"], f["valor"], f["fonte"], "", ok=False, nota="valor deflacionado sem base_ipca no fato")
            continue
        escala = c.get("escala", 1)
        if c["fonte"] == "BCB_SGS":
            brutos, url = sgs_mes(c["codigo"], refs)
        else:
            brutos, url = sidra_mes(c["tabela"], c["variavel"], refs)
        fator, ipca_url = {}, ""
        if c.get("deflacionar"):
            idx, ipca_url = sidra_mes(ipca_cfg["tabela"], ipca_cfg["variavel"], refs + [f["base_ipca"]])
            fator = {r: idx[f["base_ipca"]] / idx[r] for r in refs if r in idx}
        calc = {}
        for p in pontos:
            r = p["ref"]
            if r not in brutos or (c.get("deflacionar") and r not in fator):
                linha(iid, r, p["valor"], f["fonte"], url, nota="mês ausente na fonte hoje")
                continue
            v = brutos[r] * escala * fator.get(r, 1)
            calc[r] = v
            nota = f"× IPCA {f['base_ipca']}/{r} = {fator[r]:.6f} ({ipca_url})" if fator else ""
            linha(iid, r, p["valor"], f["fonte"], url, brutos[r], abs(v - p["valor"]) <= TOL * max(1, abs(v)), nota)
        if "var" in f and f["var"]["periodo"] == "mes" and len(pontos) >= 2:
            ult, pen = calc.get(pontos[-1]["ref"]), calc.get(pontos[-2]["ref"])
            if ult is not None and pen is not None:
                v = round(ult - pen, 2) if c["var"] == "p.p." else round((ult / pen - 1) * 100, 2)
                linha(iid + ".var", f["ref"], f["var"]["valor"], f["fonte"], url, f"{v} {c['var']}",
                      abs(v - f["var"]["valor"]) <= 0.011)
        if "var" in f and f["var"]["periodo"] == "12m" and c.get("var_12m"):
            v12, url12 = sidra_mes(c["tabela"], c["var_12m"], [f["ref"]])
            linha(iid + ".var", f["ref"], f["var"]["valor"], f["fonte"], url12, v12.get(f["ref"], ""),
                  f["ref"] in v12 and abs(v12[f["ref"]] - f["var"]["valor"]) <= 0.011)
    adultos_br = None
    if "ADULTOS" in (fatos.get("por_uf") or {}):
        # conta independente da do ciclo: total menos 0–4, 5–13 e 14–17 anos (o ciclo soma os grupos de 18+)
        ad = fatos["por_uf"]["ADULTOS"]
        url = (f"https://apisidra.ibge.gov.br/values/t/6407/n3/all/v/606/p/{ad['ano']}/c2/6794/c58/"
               + ",".join(str(g) for g in (TOTAL_IDADE, *MENORES)))
        soma: dict[str, float] = {}
        for x in buscar(url)[1:]:
            uf = UF_IBGE[x["D1C"]]
            soma[uf] = soma.get(uf, 0.0) + float(x["V"]) * (1 if x["D5C"] == str(TOTAL_IDADE) else -1)
        for uf, v in sorted(ad["valores"].items()):
            linha(f"por_uf.ADULTOS.{uf}", str(ad["ano"]), v, "IBGE_SIDRA_6407", url, soma.get(uf, ""),
                  uf in soma and abs(soma[uf] / 1000 - v) <= TOL_ADULTOS, "total − menores; o ciclo soma 7 grupos 18+")
        adultos_br = sum(soma.values()) / 1000
    a7 = next((f for f in fatos["fatos"] if f["id"] == "A7" and f.get("estado") != "indisponivel"), None)
    pm = (fatos.get("por_uf") or {}).get("A7_POR_MIL")
    if a7 and pm and adultos_br:
        v = a7["valor"] * 1e6 / (adultos_br * 1e6) * 1000
        linha("por_uf.A7_POR_MIL.brasil", pm["ref"], pm["brasil"], "A7 ÷ ADULTOS", "", f"{v:.2f}",
              abs(v - pm["brasil"]) <= 0.02, "coerência: A7 da edição ÷ adultos do IBGE × 1000")
    for grupo in ("por_uf", "por_renda"):
        for rid, d in (fatos.get(grupo) or {}).items():
            if rid == "ADULTOS":
                continue
            linha(f"{grupo}.{rid}", d.get("ref", ""), f"{len(d.get('valores') or d.get('faixas') or [])} valores", rid, "",
                  nota="arquivo grande (SCR.data, Tesouro, SIDRA 6407) ou camada manual")
    return linhas


def markdown(mes: str, linhas: list[dict]) -> str:
    n = {e: sum(1 for x in linhas if x["estado"] == e) for e in ("ok", "DIVERGE", "conferir à mão")}
    out = [f"# Conferência da edição {mes} contra as fontes", "",
           f"ok: {n['ok']} · DIVERGE: {n['DIVERGE']} · conferir à mão: {n['conferir à mão']}", "",
           "| Número | Ref. | Na edição | Bruto na fonte | Resultado | Link | Nota |", "|---|---|---|---|---|---|---|"]
    for x in linhas:
        out.append(f"| {x['id']} | {x['ref']} | {x['edicao']} | {x['bruto']} | {x['estado']} | {x['link']} | {x['nota']} |")
    return "\n".join(out) + "\n"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("mes")
    p.add_argument("--saida", default="")
    a = p.parse_args()
    linhas = conferir(a.mes)
    texto = markdown(a.mes, linhas)
    if a.saida:
        Path(a.saida).write_text(texto, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    print(texto.split("\n")[2])
    return 1 if any(x["estado"] == "DIVERGE" for x in linhas) else 0


if __name__ == "__main__":
    sys.exit(main())
