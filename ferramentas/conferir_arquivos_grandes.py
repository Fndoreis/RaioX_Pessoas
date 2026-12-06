"""Conferência dos números que vêm de arquivos grandes (TESTS 3; PLAN T7.1): A7, perfil e A7 por mil adultos
(Tesouro Direto), A8 (CVM) e A4 por UF e faixa de renda (SCR.data), recalculados dos arquivos brutos.

Uso:  python -I ferramentas/conferir_arquivos_grandes.py PASTA_DOS_ARQUIVOS edicoes/AAAA-MM/fatos.json ciclo
  PASTA_DOS_ARQUIVOS: investidores*.zip do Tesouro, perfil_mensal_fi_AAAAMM.csv da CVM e scrdata_AAAA.zip do BCB,
  baixados à mão (nada é baixado aqui) e apagados depois. O 3º argumento "ciclo" lê os arquivos na ordem do ciclo
  (ano de referência, até 2017, 2018…); qualquer outro valor lê em ordem alfabética.
Independente do ciclo: não importa raiox_pessoas. Imprime só as divergências e os totais; sai com os números no fim.
Quem tem linhas ativas diferentes em arquivos diferentes (~0,17%) fica com a primeira lida, como no ciclo.
"""

import csv
import io
import json
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
DL, FATOS = Path(sys.argv[1]), Path(sys.argv[2])
f = json.loads(FATOS.read_text(encoding="utf-8"))
res = {"ok": 0, "DIVERGE": 0}


def cmp(nome, edic, calc, tol):
    ok = abs(edic - calc) <= tol
    res["ok" if ok else "DIVERGE"] += 1
    if not ok or nome.count(".") < 2:
        print(f"{'ok ' if ok else 'DIVERGE'} {nome}: edição {edic} · fonte {calc}")


# ---- Tesouro: A7, perfil, por mil
ULTIMA = sys.argv[3] == "ciclo"
multi = set()
ativos = {}  # código -> (genero, idade, uf) da primeira linha ativa


def fx(t):
    t = t.strip()
    if not t.isdigit() or t.startswith("00"):
        return None
    i = int(t)
    return 0 if i <= 24 else 1 if i <= 34 else 2 if i <= 44 else 3 if i <= 59 else 4


ordem = sorted(DL.glob("investidores*.zip"))
ordem = [ordem[-2], ordem[-1]] + ordem[:-2] if ULTIMA else ordem  # ordem do ciclo: 2026, até 2017, 2018…2025
for z in ordem:
    with zipfile.ZipFile(z) as zz:
        for n in zz.namelist():
            with zz.open(n) as b:
                r = csv.reader(io.TextIOWrapper(b, encoding="latin-1", newline=""), delimiter=";")
                h = next(r)
                ix = {c: k for k, c in enumerate(h)}
                for row in r:
                    if len(row) < len(h):
                        continue
                    if row[ix["Situacao da Conta"]] != "A" or row[ix["Operou 12 Meses"]] != "S":
                        continue
                    if row[ix["Data de Adesao"]].endswith("1900") or row[ix["Genero"]] == "N":
                        continue
                    if fx(row[ix["Idade"]]) is None:
                        continue
                    c = row[ix["Codigo do Investidor"]]
                    v = (row[ix["Genero"]], fx(row[ix["Idade"]]), row[ix["UF do Investidor"]].strip())
                    if c in ativos and ativos[c] != v:
                        multi.add(c)
                    if c not in ativos:
                        ativos[c] = v
    print("lido", z.name, len(ativos), flush=True)
tot = len(ativos)
print("investidores com linhas ativas de perfil diferente:", len(multi))
a7 = next(x for x in f["fatos"] if x["id"] == "A7")
cmp("A7", a7["valor"], round(tot / 1e6, 4), 0.00006)
per = f["por_uf"]["A7_PERFIL"]
cmp("A7_PERFIL.total", per["brasil"]["total"], tot, 0)


def perfil(vs):
    n = len(vs)
    m = sum(1 for g, _, _ in vs if g == "F")
    ids = [sum(1 for _, i, _ in vs if i == k) / n for k in range(5)]
    return m / n, ids, n


grupos = defaultdict(list)
for v in ativos.values():
    grupos[v[2]].append(v)
m, ids, _ = perfil(list(ativos.values()))
cmp("A7_PERFIL.brasil.mulheres", per["brasil"]["mulheres"], round(m, 4), 0.00011)
for k in range(5):
    cmp(f"A7_PERFIL.brasil.idade{k}", per["brasil"]["idades"][k], round(ids[k], 4), 0.00011)
ad = f["por_uf"]["ADULTOS"]["valores"]
pm = f["por_uf"]["A7_POR_MIL"]
for uf, d in per["valores"].items():
    m, ids, n = perfil(grupos[uf])
    cmp(f"A7_PERFIL.{uf}.mulheres", d["mulheres"], round(m, 4), 0.00011)
    for k in range(5):
        cmp(f"A7_PERFIL.{uf}.idade{k}", d["idades"][k], round(ids[k], 4), 0.00011)
    cmp(f"A7_POR_MIL.{uf}.x", pm["valores"][uf], round(n / (ad[uf] * 1e6) * 1000, 2), 0.011)
print("UFs fora da lista:", {k: len(v) for k, v in grupos.items() if k not in per["valores"]})

# ---- CVM: A8
a8 = next(x for x in f["fatos"] if x["id"] == "A8")
with open(next(DL.glob("perfil_mensal_fi_*.csv")), encoding="latin-1", newline="") as fh:
    r = csv.reader(fh, delimiter=";")
    h = next(r)
    ix = {c: k for k, c in enumerate(h)}
    cls = {}
    for row in r:
        v = int(row[ix["VERSAO"]] or 0)
        c = row[ix["CNPJ_FUNDO_CLASSE"]]
        n = sum(int(float(row[ix[k]] or 0)) for k in ("NR_COTST_PF_VAREJO", "NR_COTST_PF_PB"))
        if c not in cls or v > cls[c][0]:
            cls[c] = (v, n)
cmp("A8", a8["valor"], round(sum(n for _, n in cls.values()) / 1e6, 4), 0.00006)

# ---- SCR: A4 por UF e renda (ref da edição)
ref = f["por_uf"]["A4"]["ref"].replace("-", "")
ca, ci, fa, fi = defaultdict(float), defaultdict(float), defaultdict(float), defaultdict(float)
FX = {
    "Até 1 salário-mínimo": "ate_1",
    "Mais de 1 a 2 salários-mínimos": "de_1_a_2",
    "Mais de 2 a 3 salários-mínimos": "de_2_a_5",
    "Mais de 3 a 5 salários-mínimos": "de_2_a_5",
    "Mais de 5 a 10 salários-mínimos": "de_5_a_10",
    "Mais de 10 a 20 salários-mínimos": "de_10_a_20",
    "Acima de 20 salários-mínimos": "acima_20",
}
FXN = {" ".join(k.replace("-", " ").split()).lower(): v for k, v in FX.items()}
with zipfile.ZipFile(next(DL.glob("scrdata_*.zip"))) as zz:
    nome = next(n for n in zz.namelist() if ref in n)
    print("SCR arquivo", nome)
    with zz.open(nome) as b:
        r = csv.reader(io.TextIOWrapper(b, encoding="utf-8-sig", newline=""), delimiter=";")
        h = next(r)
        ix = {c: k for k, c in enumerate(h)}
        portes = set()
        for row in r:
            if row[ix["cliente"]] != "PF":
                continue
            a = float(row[ix["carteira_ativa"]].replace(",", "."))
            i = float(row[ix["carteira_inadimplencia"]].replace(",", "."))
            uf = row[ix["uf"]]
            p = " ".join(row[ix["porte"]].replace("-", " ").split()).lower()
            portes.add(p)
            ca[uf] += a
            ci[uf] += i
            if p in FXN:
                fa[FXN[p]] += a
                fi[FXN[p]] += i
print("portes PF:", sorted(portes))
a4 = f["por_uf"]["A4"]
cmp("A4.brasil", a4["brasil"], round(sum(ci.values()) / sum(ca.values()) * 100, 2), 0.0051)
for uf, v in a4["valores"].items():
    cmp(f"A4.uf.{uf}", v, round(ci[uf] / ca[uf] * 100, 2), 0.0051)
for d in f["por_renda"]["A4"]["faixas"]:
    cmp(f"A4.renda.{d['faixa']}", d["valor"], round(fi[d["faixa"]] / fa[d["faixa"]] * 100, 2), 0.0051)
print("RESULTADO", res)
