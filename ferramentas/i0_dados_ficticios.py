"""I0 (T0.3): grava os dados FICTÍCIOS do protótipo v0.9 em edicoes/ e os números reais da ANBIMA
(set/2026) em manual/anbima/, no formato que o ciclo real vai usar.

Roda uma vez, na raiz do repositório: python ferramentas/i0_dados_ficticios.py
Reproduz exatamente os números e as datas que o protótipo calculava no navegador. A partir do I1,
os fatos passam a vir das fontes; este script deixa de ser usado.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UFS = ["RO", "AC", "AM", "RR", "PA", "AP", "TO", "MA", "PI", "CE", "RN", "PB", "PE", "AL",
       "SE", "BA", "MG", "ES", "RJ", "SP", "PR", "SC", "RS", "MS", "MT", "GO", "DF"]
EDS = ["2026-12", "2027-01", "2027-02"]
BASE = "2027-02"
MANCH = {
    "2027-02": ("A dívida pesa cada vez mais no orçamento das famílias.", "socio1"),
    "2027-01": ("A dívida pesa mais no orçamento, e o Tesouro Direto segue crescendo.", "socio1"),
    "2026-12": ("Endividamento estável, com mais gente investindo no Tesouro Direto.", "socio2"),
}


def ant(ym: str, k: int) -> str:
    y, m = map(int, ym.split("-"))
    t = y * 12 + (m - 1) - k
    return f"{t // 12}-{t % 12 + 1:02d}"


def idade(ed: str, ref: str) -> int:
    a, b = map(int, ed.split("-"))
    c, d = map(int, ref.split("-"))
    return (a - c) * 12 + (b - d)


KPIS = {
    "A2": dict(ref0="2026-11", unidade="%", fonte="BCB_SGS_29035", natureza="R",
               s15=[27.0, 27.1, 27.2, 27.1, 27.1, 27.0, 27.0, 27.1, 27.0, 27.0, 27.4, 27.5, 27.8, 28.1, 28.3]),
    "A7": dict(ref0="2027-01", unidade="milhões", fonte="TESOURO_TD", natureza="R",
               s15=[2.96, 2.99, 3.02, 3.05, 3.08, 3.10, 3.14, 3.18, 3.21, 3.25, 3.29, 3.33, 3.37, 3.41, 3.46]),
}
# id: (valor, unidade, ref base, fonte, natureza, var (valor, unidade, periodo) ou None, ref_inicio base)
TILES = {
    "A1": (49.6, "%", "2026-11", "BCB_SGS_29037", "R", (0.2, "p.p.", "mes"), None),
    "A3": (5.4, "%", "2026-12", "BCB_SGS_21084", "R", (0, "p.p.", "mes"), None),
    "A5": (3.9, "R$ trilhões", "2026-12", "BCB_SGS_20541", "R", (0.8, "%", "mes"), None),
    "M6": (20.9, "milhões de pessoas", "2026-06", "BCB_REF", "R", None, None),
    "A6": (1.02, "R$ trilhões", "2027-01", "BCB_SGS_7836", "R", (-0.3, "%", "mes"), None),
    "A8": (4.1, "milhões", "2026-12", "CVM_PERFIL", "R", (-0.4, "%", "mes"), None),
    "M3": (5.9, "milhões", "2026-12", "B3_MANUAL", "R", (0.5, "%", "trimestre"), None),
    "A10": (4.6, "%", "2027-01", "IBGE_SIDRA_1737", "R", (0.1, "p.p.", "mes"), None),
    "M1": (81, "%", "2027-01", "CNC_PEIC", "P", (-1, "p.p.", "mes"), None),
    "M1_ATRASO": (29, "%", "2027-01", "CNC_PEIC", "P", None, None),
    "A9": (3410, "R$", "2026-12", "IBGE_SIDRA_6390", "P", (3.1, "%", "12m"), "2026-10"),
    "M5": (31, "%", "2025-12", "ANBIMA_RAIOX", "P", None, "2025-11"),
}
A4_FAIXAS = [("ate_1", 7.9), ("de_1_a_2", 6.8), ("de_2_a_5", 5.2), ("de_5_a_10", 3.6), ("de_10_a_20", 2.4), ("acima_20", 1.6)]
ADULTOS = {"SP": 36, "MG": 16.5, "RJ": 13.5, "BA": 11, "PR": 9, "RS": 9, "PE": 7.2, "CE": 7, "PA": 6.2, "SC": 6,
           "GO": 5.6, "MA": 5, "AM": 3, "ES": 3, "PB": 3, "RN": 2.6, "MT": 2.7, "AL": 2.4, "PI": 2.5, "DF": 2.4,
           "MS": 2.1, "SE": 1.7, "RO": 1.3, "TO": 1.2, "AC": 0.6, "AP": 0.55, "RR": 0.45}


def pr(s: int, k: int) -> float:
    return ((k * 37 + s * 11) % 29) / 29


def por_uf_ficticio() -> dict:
    inad, td, neg, perfil = {}, {}, {}, {}
    for k, u in enumerate(UFS):
        ids = [0.08 + pr(5, k) * 0.06, 0.27 + pr(6, k) * 0.08, 0.25, 0.22, 0.12]
        s = sum(ids)
        idades = [round(x / s, 4) for x in ids]
        idades[-1] = round(1 - sum(idades[:-1]), 4)
        inad[u] = round(3.6 + pr(1, k) * 3.8, 3)
        td[u] = round(8 + pr(2, k) * 36, 3)
        neg[u] = round(38 + pr(3, k) * 21, 3)
        perfil[u] = {"mulheres": round(0.26 + pr(4, k) * 0.16, 4), "idades": idades}
    return {"inad": inad, "td": td, "neg": neg, "perfil": perfil}


def fatos_da_edicao(ed: str, uf: dict) -> dict:
    d = idade(BASE, ed)
    fim = 13 - d
    fatos = []
    for iid, k in KPIS.items():
        serie_v = k["s15"][fim - 11: fim + 1]
        ref = ant(k["ref0"], d)
        serie = [{"ref": ant(ref, 11 - j), "valor": v} for j, v in enumerate(serie_v)]
        fatos.append({"id": iid, "valor": serie_v[-1], "unidade": k["unidade"], "ref": ref, "fonte": k["fonte"],
                      "natureza": k["natureza"], "estado": "ok", "serie": serie})
    for iid, (valor, un, ref, fonte, nat, var, ini) in TILES.items():
        f = {"id": iid, "valor": valor, "unidade": un, "ref": ant(ref, d), "fonte": fonte, "natureza": nat, "estado": "ok"}
        if ini:
            f["ref_inicio"] = ant(ini, d)
        if var:
            f["var"] = {"valor": var[0], "unidade": var[1], "periodo": var[2]}
        fatos.append(f)
    return {
        "edicao": ed,
        "gerado_em": f"{ed}-10T10:00:00Z",
        "ficticio": True,
        "fatos": fatos,
        "por_renda": {"A4": {"ref": ant("2026-12", d), "brasil": 5.4,
                             "faixas": [{"faixa": f, "valor": v} for f, v in A4_FAIXAS]}},
        "por_uf": {
            "A4": {"ref": ant("2026-12", d), "brasil": 5.4, "valores": uf["inad"]},
            "A7_POR_MIL": {"ref": ant("2027-01", d), "brasil": 21, "valores": uf["td"]},
            "M2": {"ref": ant("2027-01", d), "brasil": 51.1, "valores": uf["neg"]},
            "A7_PERFIL": {"ref": ant("2027-01", d),
                          "brasil": {"mulheres": 0.34, "idades": [0.11, 0.31, 0.25, 0.21, 0.12], "total": 3410000},
                          "valores": uf["perfil"]},
            "ADULTOS": {"ano": 2025, "unidade": "milhões de adultos", "valores": ADULTOS},
        },
    }


def gravar(caminho: Path, dados: dict) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def anbima() -> dict:
    texto = (RAIZ / "prototipo" / "anbima_dados.js").read_text(encoding="utf-8")
    bruto = json.loads(re.search(r"const ANBIMA=(\{.*\});", texto, re.S).group(1))
    assert bruto["ref"] == "Set/26", bruto["ref"]
    return {
        "ref": "2026-09",
        "credito": "ANBIMA, Estatísticas de Varejo e de Private (Consolidado da Indústria). "
                   "Informação pública; crédito à ANBIMA. Valores não alterados.",
        "unidade_volume": "R$ milhões",
        "unidade_contas": "contas (não pessoas)",
        "volume": bruto["volume"],
        "contas": bruto["contas"],
    }


def main() -> None:
    uf = por_uf_ficticio()
    for ed in EDS:
        gravar(RAIZ / "edicoes" / ed / "fatos.json", fatos_da_edicao(ed, uf))
        manchete, autor = MANCH[ed]
        gravar(RAIZ / "edicoes" / ed / "leitura.json",
               {"edicao": ed, "estado": "assinada", "manchete": manchete, "autor": autor,
                "data": f"{ed}-10", "ficticio": True})
    gravar(RAIZ / "manual" / "anbima" / "2026-09.json", anbima())
    print("ok")


if __name__ == "__main__":
    main()
