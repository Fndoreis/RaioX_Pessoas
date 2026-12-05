"""Trava de números (RN07; ARQUITETURA 6.3; PLAN T5.6).

O mesmo algoritmo existe em JavaScript (site/numeros.js), para a Prévia mostrar os problemas enquanto o
texto é editado. Os dois rodam o mesmo conjunto de casos (tests/fixtures/u_num.json) e precisam dar o mesmo
resultado: qualquer mudança aqui vai também para lá.

Entrada: o texto, a lista `numeros_citados` [{id_fato, valor_exibido}] e o documento fatos.json.
`id_fato` aponta para um número dos fatos:
  A2                  valor do indicador
  A2.var              variação do indicador
  A2.serie.2026-10    ponto da série
  por_uf.A4.TO        recorte por UF (ou .brasil)
  por_renda.A4.ate_1  recorte por faixa de renda (ou .brasil)

Saída: lista de problemas {tipo, trecho, detalhe}, em ordem. Lista vazia = texto aceito.
"""

from __future__ import annotations

import re

ESCALAS = {"mil": 1e3, "mi": 1e6, "milhão": 1e6, "milhões": 1e6, "bi": 1e9, "bilhão": 1e9, "bilhões": 1e9,
           "tri": 1e12, "trilhão": 1e12, "trilhões": 1e12}
# Escala implícita na unidade do fato (o valor 3,9 em "R$ trilhões" vale 3,9 × 10¹²)
ESCALA_UNIDADE = {"R$ trilhões": 1e12, "milhões": 1e6, "milhões de pessoas": 1e6, "milhões de adultos": 1e6}
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro"]
ABREV = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

_LETRA = "A-Za-z0-9_À-ÿ"
_NOME_MES = "janeiro|fevereiro|março|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro"
_NOME_MES_SO = _NOME_MES.replace("|marco", "")  # "marco" sem ano é palavra comum
_ABREV = "jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez"
RE_DATA = re.compile(rf"(?<![{_LETRA}])({_NOME_MES}|{_ABREV})\.?(?:\s+de\s+|\s*/\s*)([0-9]{{4}}|[0-9]{{2}})(?![{_LETRA}])", re.I)
RE_ISO = re.compile(rf"(?<![{_LETRA}])([0-9]{{4}})-(0[1-9]|1[0-2])(?![{_LETRA}])")
RE_MES_SO = re.compile(rf"(?<![{_LETRA}])({_NOME_MES_SO})(?![{_LETRA}])", re.I)
RE_FAIXA = re.compile(rf"(?<![{_LETRA}])({_ABREV})\s*[–-]\s*(?=(?:{_ABREV}|{_NOME_MES})(?![{_LETRA}]))", re.I)
_ESC = "milhões|milhão|mil|mi|bilhões|bilhão|bi|trilhões|trilhão|tri"
RE_NUM = re.compile(
    rf"(?<![{_LETRA}.,/])([+\-−]\s?)?(R\$\s?)?([0-9]{{1,3}}(?:\.[0-9]{{3}})+|[0-9]+)(?:,([0-9]+))?"
    rf"(?:\s?({_ESC})(?![{_LETRA}]))?(?:\s?(%|p\.\s?p\.))?([ºª])?"
)


def _mes_num(nome: str) -> int:
    n = nome.lower().replace("marco", "março")
    return (MESES.index(n) if n in MESES else ABREV.index(n[:3])) + 1


def _ano(a: str) -> int:
    return int(a) if len(a) == 4 else 2000 + int(a)


def _ler(m: re.Match) -> dict:
    """Um número achado pelo RE_NUM -> {valor, unidade, casas, sinal, ...}."""
    sinal, rs, inteiro, dec, esc, uni, ordem = m.groups()
    mant = float(inteiro.replace(".", "") + ("." + dec if dec else ""))
    neg = bool(sinal) and sinal.strip() in ("-", "−")
    uni = "p.p." if uni and uni.startswith("p") else (uni or "")
    return {"trecho": m.group(0).strip(), "mantissa": mant, "casas": len(dec or ""),
            "escala": ESCALAS[esc.lower()] if esc else 1.0, "unidade": uni, "real": bool(rs),
            "com_sinal": bool(sinal), "negativo": neg, "ordinal": bool(ordem), "milhar": "." in inteiro,
            "simples": not (sinal or rs or dec or esc or uni or ordem)}


def ler_valor(texto: str) -> dict | None:
    """Lê um `valor_exibido` inteiro ("R$ 4,72 tri", "+0,2 p.p."). None se não for um número só."""
    t = texto.strip()
    m = RE_NUM.fullmatch(t)
    return _ler(m) if m else None


def _assinado(n: dict) -> float:
    return (-1 if n["negativo"] else 1) * n["mantissa"] * n["escala"]


def meses_validos(fatos: dict) -> set[str]:
    meses = {fatos.get("edicao")}
    for f in fatos.get("fatos", []):
        meses |= {f.get("ref"), f.get("ref_inicio"), f.get("base_ipca")}
        meses |= {p["ref"] for p in f.get("serie", [])}
    for grupo in ("por_uf", "por_renda"):
        meses |= {r.get("ref") for r in fatos.get(grupo, {}).values()}
    return {m for m in meses if m}


def alvo(id_fato: str, fatos: dict, catalogo: dict | None = None) -> tuple[float, str] | None:
    """Valor absoluto e tipo de unidade ('%', 'p.p.', 'R$', '') do número que `id_fato` aponta."""
    por_id = {f["id"]: f for f in fatos.get("fatos", []) if f.get("estado") != "indisponivel"}
    partes = id_fato.split(".")

    def tipo(unidade: str) -> str:
        return "%" if unidade == "%" else "p.p." if unidade == "p.p." else "R$" if unidade.startswith("R$") else ""

    def absoluto(v, unidade):
        return v * ESCALA_UNIDADE.get(unidade, 1.0), tipo(unidade)

    if partes[0] in ("por_uf", "por_renda") and len(partes) == 3:
        r = fatos.get(partes[0], {}).get(partes[1])
        if not isinstance(r, dict):
            return None
        if partes[2] == "brasil":
            v = r.get("brasil")
        elif partes[0] == "por_uf":
            v = r.get("valores", {}).get(partes[2])
        else:
            v = next((x["valor"] for x in r.get("faixas", []) if x.get("faixa") == partes[2]), None)
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            return None
        if partes[0] == "por_uf":
            unidade = ((catalogo or {}).get("por_uf", {}).get(partes[1], {}).get("unidade")
                       or {"A4": "%", "M2": "%", "A7_POR_MIL": "por mil adultos"}.get(partes[1], ""))
        else:
            unidade = por_id.get(partes[1], {}).get("unidade", "%")
        return absoluto(v, unidade)
    f = por_id.get(partes[0])
    if f is None:
        return None
    if len(partes) == 1:
        return absoluto(f["valor"], f["unidade"])
    if len(partes) == 2 and partes[1] == "var" and "var" in f:
        return absoluto(f["var"]["valor"], f["var"]["unidade"])
    if len(partes) == 3 and partes[1] == "serie":
        p = next((p for p in f.get("serie", []) if p["ref"] == partes[2]), None)
        return absoluto(p["valor"], f["unidade"]) if p else None
    return None


def _bate(x: float, n: dict) -> bool:
    """O exibido é o valor arredondado para as casas mostradas (0 a 2)? Truncar não vale."""
    alvo_ = abs(x) if not n["com_sinal"] else x
    m = n["mantissa"] * (-1 if n["negativo"] else 1)
    q = alvo_ / n["escala"]
    return abs(q - m) <= 0.5 * 10 ** -n["casas"] + 1e-9 * max(1.0, abs(q))


def _unidade_ok(n: dict, tipo: str) -> bool:
    if n["unidade"] != (tipo if tipo in ("%", "p.p.") else ""):
        return False
    return not (n["real"] and tipo != "R$")


def _varrer(texto: str, fatos: dict) -> tuple[list[dict], list[dict]]:
    """Problemas de mês e os números do texto que precisam de fato ({n, pos, invalido})."""
    problemas: list[dict] = []
    validos = meses_validos(fatos)
    numeros_meses = {int(m[5:7]) for m in validos}
    mascara = list(texto)

    def tampar(m):
        for i in range(m.start(), m.end()):
            mascara[i] = " "

    for m in RE_DATA.finditer(texto):
        mes = f"{_ano(m.group(2)):04d}-{_mes_num(m.group(1)):02d}"
        if mes not in validos:
            problemas.append({"tipo": "mes_sem_fato", "trecho": m.group(0),
                              "detalhe": f"{mes} não é referência de nenhum fato", "_pos": m.start()})
        tampar(m)
    for m in RE_ISO.finditer("".join(mascara)):
        if f"{m.group(1)}-{m.group(2)}" not in validos:
            problemas.append({"tipo": "mes_sem_fato", "trecho": m.group(0),
                              "detalhe": f"{m.group(0)} não é referência de nenhum fato", "_pos": m.start()})
        tampar(m)
    for rx in (RE_FAIXA, RE_MES_SO):
        for m in rx.finditer("".join(mascara)):
            if _mes_num(m.group(1)) not in numeros_meses:
                problemas.append({"tipo": "mes_sem_fato", "trecho": m.group(1),
                                  "detalhe": f"{m.group(1)}: nenhum fato tem esse mês", "_pos": m.start()})
            tampar(m)

    limpo = "".join(mascara)
    tokens = []
    for m in RE_NUM.finditer(limpo):
        fim = m.end()
        if fim + 1 < len(limpo) and limpo[fim] in ".," and limpo[fim + 1] in "0123456789":
            tokens.append({"n": None, "pos": m.start(), "invalido": limpo[m.start():fim + 2]})
            continue
        n = _ler(m)
        if n["simples"] and not n["milhar"]:
            v = int(n["mantissa"])
            if v <= 10 or (len(m.group(3)) == 4 and 1900 <= v <= 2100):
                continue  # numerais pequenos e anos isolados
        if n["ordinal"] and n["mantissa"] <= 10:
            continue
        tokens.append({"n": n, "pos": m.start(), "invalido": None})
    return problemas, tokens


def alvos(fatos: dict) -> list[str]:
    """Todos os id_fato possíveis, numa ordem fixa (a mesma do JS)."""
    ids = []
    for f in fatos.get("fatos", []):
        if f.get("estado") == "indisponivel":
            continue
        ids.append(f["id"])
        if "var" in f:
            ids.append(f["id"] + ".var")
        ids += [f"{f['id']}.serie.{p['ref']}" for p in f.get("serie", [])]
    for uid in sorted(fatos.get("por_uf", {})):
        if uid in ("A7_PERFIL", "ADULTOS"):
            continue
        ids += [f"por_uf.{uid}.brasil"] + [f"por_uf.{uid}.{u}" for u in sorted(fatos["por_uf"][uid].get("valores", {}))]
    for iid in sorted(fatos.get("por_renda", {})):
        r = fatos["por_renda"][iid]
        ids += [f"por_renda.{iid}.brasil"] + [f"por_renda.{iid}.{x['faixa']}" for x in r.get("faixas", [])]
    return ids


def citar(texto: str, fatos: dict, catalogo: dict | None = None) -> list[dict]:
    """Citação automática do texto editado pelo sócio: cada número vai ao primeiro fato que ele representa
    (mesma unidade, arredondamento de 0 a 2 casas). Número sem fato fica de fora e a validação o aponta."""
    candidatos = [(i, alvo(i, fatos, catalogo)) for i in alvos(fatos)]
    out, vistos = [], set()
    for t in _varrer(texto, fatos)[1]:
        n = t["n"]
        if n is None or n["casas"] > 2:
            continue
        for idf, a in candidatos:
            if a and _unidade_ok(n, a[1]) and _bate(a[0], n):
                if (idf, n["trecho"]) not in vistos:
                    vistos.add((idf, n["trecho"]))
                    out.append({"id_fato": idf, "valor_exibido": n["trecho"]})
                break
    return out


def validar(texto: str, citados: list[dict], fatos: dict, catalogo: dict | None = None) -> list[dict]:
    problemas: list[dict] = []

    def p(tipo, trecho, detalhe, pos=10**9):
        problemas.append({"tipo": tipo, "trecho": trecho, "detalhe": detalhe, "_pos": pos})

    lidos = []
    for c in citados if isinstance(citados, list) else []:
        idf, exib = str(c.get("id_fato", "")), str(c.get("valor_exibido", ""))
        n = ler_valor(exib)
        if n is None:
            p("formato_invalido", exib, f"{idf}: valor exibido não é um número só")
            continue
        lidos.append(n)
        a = alvo(idf, fatos, catalogo)
        if a is None:
            p("citacao_sem_fato", exib, f"{idf} não existe nos fatos (ou está indisponível)")
        elif n["casas"] > 2:
            p("casas_demais", exib, f"{idf}: no máximo 2 casas decimais")
        elif not _unidade_ok(n, a[1]):
            p("unidade_trocada", exib, f"{idf}: a unidade do fato é {a[1] or 'sem %/p.p.'}")
        elif not _bate(a[0], n):
            p("valor_nao_bate", exib, f"{idf}: não é o valor do fato arredondado")

    meses, tokens = _varrer(texto, fatos)
    problemas += meses
    for t in tokens:
        if t["invalido"]:
            p("formato_invalido", t["invalido"], "use vírgula para decimais e ponto para milhar", t["pos"])
            continue
        n = t["n"]
        if not any(abs(_assinado(c) - _assinado(n)) <= 1e-9 * max(1.0, abs(_assinado(n))) and c["unidade"] == n["unidade"]
                   for c in lidos):
            p("numero_sem_citacao", n["trecho"], "número no texto que não está em numeros_citados", t["pos"])
    problemas.sort(key=lambda x: x["_pos"])
    for x in problemas:
        del x["_pos"]
    return problemas
