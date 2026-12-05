"""Planilhas da ANBIMA (Varejo e Private) -> manual/anbima/AAAA-MM.json (T3.4; H19, RN23, ARQUITETURA 7.3).

    python -m raiox_pessoas anbima [--mes AAAA-MM] [--pasta dados_manuais/anbima] [--sem-commit]

O sócio baixa as duas planilhas no portal da ANBIMA e salva em dados_manuais/anbima/varejo/ e
dados_manuais/anbima/private/ (fora do git). Nenhum código acessa o portal. O comando roda no
computador do sócio, sem segredos, e grava só os números, com crédito à ANBIMA e sem alterar valores.

A planilha é tratada como arquivo não confiável:
1. nome conferido por regex e pasta certa;
2. antes de abrir: até 2 MB, até 200 entradas, até 50 MB descompactados, sem macros, objetos embutidos
   nem ActiveX. Vínculos externos (xl/externalLinks/) são tolerados porque as planilhas reais da ANBIMA
   trazem restos do modelo interno deles; nunca são seguidos (keep_links=False, só valores em cache) — DEC-041;
3. leitura com openpyxl (somente leitura, só valores), com defusedxml instalado (XML seguro);
4. extração por rótulo, não por posição; a soma das partes tem de fechar com o total de cada segmento.
Se algo falhar, nada é gravado (sem números parciais).
"""

from __future__ import annotations

import json
import re
import subprocess
import unicodedata
import zipfile
from pathlib import Path

from .config import RAIZ
from .edicao import PASTA_ANBIMA, validar_anbima

PASTA_PLANILHAS = RAIZ / "dados_manuais" / "anbima"
RE_NOME = {
    "varejo": re.compile(r"^Estatistica_de_Varejo(_V\d+)?_(\d{6})_[0-9a-f]+\.xlsx$"),
    "private": re.compile(r"^Estatistica_de_Private(_V\d+)?_(\d{6})_[0-9a-f]+\.xlsx$"),
}
MAX_ARQUIVO = 2 * 1024**2
MAX_ENTRADAS = 200
MAX_DESCOMPACTADO = 50 * 1024**2
TOLERANCIA = 0.005  # 0,5%: a soma das partes publicadas tem arredondamentos
CREDITO = ("ANBIMA, Estatísticas de Varejo e de Private (Consolidado da Indústria). "
           "Informação pública; crédito à ANBIMA. Valores não alterados.")

# produto -> caminhos de rótulos procurados em sequência dentro do bloco do segmento
PRODUTOS = {
    "fundos": [["1. FUNDOS DE INVESTIMENTO"]],
    "estrut": [["2. FUNDOS ESTRUTURADOS"]],
    "tvm": [["3. TITULOS E VALORES"]],
    "acoes": [["3. TITULOS E VALORES", "RENDA VARIAVEL", "ACOES"]],
    "tesouro": [["3. TITULOS E VALORES", "TITULOS PUBLICOS"]],
    "cdb": [["CDB/RDB"]],
    "lci": [["LETRAS DE CREDITO IMOBILIARIO"]],
    "lca": [["LETRAS DE CREDITO AGRICOLA"]],
    "cri": [["CERTIFICADO DE RECEBIVEIS IMOBILIARIO"]],
    "cra": [["CERTIFICADO DE RECEBIVEIS AGRICOLA"]],
    "deb": [["3. TITULOS E VALORES", "DEBENTURES"]],
    "poup": [["4. POUPANCA"], ["4. CAIXA", "POUPANCA"]],
    "caixa": [["4. CAIXA", "CAIXA"]],
    "prev": [["5. PREVIDENCIA"]],
}
PARTES = ["fundos", "estrut", "tvm", "poup", "caixa", "prev"]  # somam o total do segmento
REGIOES = {"TOTAL": "BR", "SP": "SP", "RJ": "RJ", "MG": "MG", "ES": "ES", "SUL": "S", "CENTRO-OESTE": "CO", "NORDESTE": "NE", "NORTE": "N"}


PROIBIDAS = ("xl/activex/", "xl/embeddings/", "xl/vbaproject", "customui/")


class ErroAnbima(ValueError):
    """Planilha recusada ou fora do layout esperado. Nada é gravado."""


# ---------- 1 e 2: nome e pré-checagem do arquivo ----------

def achar_planilhas(pasta: Path, mes: str | None = None) -> dict[str, Path]:
    """A planilha de cada segmento na sua pasta. Com `mes`, só a daquele mês; sem, a mais recente."""
    out = {}
    for seg, regex in RE_NOME.items():
        candidatos = []
        for p in sorted((pasta / seg).glob("*.xlsx")):
            m = regex.match(p.name)
            if not m:
                raise ErroAnbima(f"{seg}: nome fora do padrão: {p.name}")
            ref = f"{m.group(2)[:4]}-{m.group(2)[4:]}"
            if mes is None or ref == mes:
                candidatos.append((ref, p))
        if not candidatos:
            raise ErroAnbima(f"{seg}: nenhuma planilha{' de ' + mes if mes else ''} em {pasta / seg}")
        refs = {r for r, _ in candidatos}
        ultimo = max(refs)
        doms = [p for r, p in candidatos if r == ultimo]
        if len(doms) > 1:
            raise ErroAnbima(f"{seg}: mais de uma planilha de {ultimo}: {[p.name for p in doms]}")
        out[seg] = doms[0]
    return out


def ref_do_nome(p: Path) -> str:
    for regex in RE_NOME.values():
        m = regex.match(p.name)
        if m:
            return f"{m.group(2)[:4]}-{m.group(2)[4:]}"
    raise ErroAnbima(f"nome fora do padrão: {p.name}")


def pre_checar(p: Path) -> None:
    """Recusa o arquivo antes de qualquer leitor de XML tocar nele."""
    tam = p.stat().st_size
    if tam > MAX_ARQUIVO:
        raise ErroAnbima(f"{p.name}: {tam} bytes, acima de {MAX_ARQUIVO}")
    if not zipfile.is_zipfile(p):
        raise ErroAnbima(f"{p.name}: não é um .xlsx (zip) válido")
    with zipfile.ZipFile(p) as z:
        infos = z.infolist()
        if len(infos) > MAX_ENTRADAS:
            raise ErroAnbima(f"{p.name}: {len(infos)} entradas, acima de {MAX_ENTRADAS}")
        total = sum(i.file_size for i in infos)
        if total > MAX_DESCOMPACTADO:
            raise ErroAnbima(f"{p.name}: {total} bytes descompactados, acima de {MAX_DESCOMPACTADO}")
        for i in infos:
            nome = i.filename.lower()
            binario = nome.endswith(".bin") and not nome.startswith("xl/printersettings/")
            proibido = binario or nome.endswith((".xlsm", ".xlsb")) or nome.startswith(PROIBIDAS)
            if nome.startswith("xl/externallinks/") and not nome.endswith((".xml", ".rels")):
                proibido = True
            if proibido or nome.startswith("/") or ".." in nome:
                raise ErroAnbima(f"{p.name}: conteúdo proibido ({i.filename})")


# ---------- 3: leitura ----------

def ler(p: Path) -> dict[str, list[list]]:
    """{aba: linhas}, cada linha uma lista de valores (sem fórmulas)."""
    import defusedxml  # noqa: F401  (o openpyxl usa o defusedxml quando ele está instalado)
    import openpyxl
    from openpyxl.xml import DEFUSEDXML

    if not DEFUSEDXML:
        raise ErroAnbima("o openpyxl não está usando o defusedxml")
    pre_checar(p)
    try:
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True, keep_links=False)
    except Exception as e:  # XML proibido (defusedxml), corrompido ou fora do formato
        raise ErroAnbima(f"{p.name}: planilha ilegível ({type(e).__name__})") from e
    try:
        return {ws.title: [list(r) for r in ws.iter_rows(values_only=True)] for ws in wb.worksheets}
    finally:
        wb.close()


# ---------- 4: extração por rótulo ----------

def norm(s) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().strip().upper()
    return " ".join(s.split())


def _num(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, int | float):
        return float(x)
    try:
        return float(str(x).strip())
    except (TypeError, ValueError):
        return None


def rotulo(linha) -> str:
    for c in linha:
        if c is not None and str(c).strip() and _num(c) is None:
            return norm(c)
    return ""


def _acha(bloco, caminhos):
    for caminho in caminhos:
        i, achado = 0, None
        for alvo in caminho:
            while i < len(bloco) and not rotulo(bloco[i]).startswith(alvo):
                i += 1
            if i >= len(bloco):
                achado = None
                break
            achado = i
            i += 1
        if achado is not None:
            return bloco[achado]
    return None


def _colunas(linhas) -> dict[str, int]:
    for r in linhas[:10]:
        n = [norm(c) if c is not None else "" for c in r]
        if "TOTAL" in n and "SP" in n:
            cols = {nome: j for j, nome in enumerate(n) if nome}
            faltam = [k for k in REGIOES if k not in cols]
            if faltam:
                raise ErroAnbima(f"cabeçalho de regiões sem {faltam}")
            return cols
    raise ErroAnbima("cabeçalho de regiões não encontrado")


def _valores(linha, cols, onde) -> dict[str, float]:
    if linha is None:
        raise ErroAnbima(f"{onde}: rótulo não encontrado")
    out = {}
    for nome, cod in REGIOES.items():
        j = cols[nome]
        v = _num(linha[j]) if j < len(linha) and linha[j] not in (None, "", "-") else 0.0
        if v is None or v < 0:
            raise ErroAnbima(f"{onde}/{cod}: valor inválido {linha[j]!r}")
        out[cod] = round(v, 1)
    return out


def _blocos_varejo(linhas) -> dict[str, list]:
    idx = {}
    for i, r in enumerate(linhas):
        lab = rotulo(r)
        if lab.startswith("VAREJO TRADICIONAL") and "trad" not in idx:
            idx["trad"] = i
        elif lab.startswith("VAREJO ALTA RENDA") and "alta" not in idx:
            idx["alta"] = i
    if set(idx) != {"trad", "alta"} or idx["trad"] > idx["alta"]:
        raise ErroAnbima("blocos 'Varejo Tradicional' e 'Varejo Alta Renda' não encontrados em ordem")
    fim = next((i for i, r in enumerate(linhas) if i > idx["alta"] and rotulo(r).startswith("1 NAO")), len(linhas))
    return {"trad": linhas[idx["trad"]:idx["alta"]], "alta": linhas[idx["alta"]:fim]}


def _bloco_private(linhas) -> dict[str, list]:
    cab = next((i for i, r in enumerate(linhas[:10]) if "TOTAL" in [norm(c) for c in r if c is not None]), None)
    if cab is None:
        raise ErroAnbima("private: cabeçalho não encontrado")
    inicio = next((i for i in range(cab + 1, len(linhas)) if rotulo(linhas[i])), None)
    if inicio is None:
        raise ErroAnbima("private: bloco vazio")
    return {"private": linhas[inicio:]}


def _extrair(linhas, blocos, aba) -> dict:
    cols = _colunas(linhas)
    seg = {}
    for nome, bloco in blocos.items():
        d = {}
        for p, cam in PRODUTOS.items():
            linha = _acha(bloco, cam)
            if linha is None and p == "caixa" and _acha(bloco, [["4. POUPANCA"]]) is not None:
                d[p] = dict.fromkeys(REGIOES.values(), 0.0)  # layout do Varejo: grupo 4 é só poupança, sem caixa
                continue
            d[p] = _valores(linha, cols, f"{aba}/{nome}/{p}")
        d["total"] = _valores(bloco[0], cols, f"{aba}/{nome}/total")
        seg[nome] = d
    return seg


def _aba(abas: dict, *trechos: str) -> list:
    achadas = [n for n in abas if any(t in n.lower() for t in trechos)]
    if len(achadas) != 1:
        raise ErroAnbima(f"aba com {trechos}: esperada 1, achadas {achadas}")
    return abas[achadas[0]]


def conferir_somas(dados: dict) -> list[str]:
    """Soma das partes contra o total, por medida, segmento e região (H19)."""
    erros = []
    for medida in ("volume", "contas"):
        for seg, d in dados[medida].items():
            for reg in REGIOES.values():
                tot = d["total"][reg]
                soma = sum(d[p][reg] for p in PARTES)
                if tot <= 0 or abs(soma - tot) > TOLERANCIA * tot:
                    erros.append(f"{medida}/{seg}/{reg}: partes {soma:,.1f} × total {tot:,.1f}")
    return erros


def extrair(varejo: dict, private: dict, ref: str) -> dict:
    vvol, vcon = _aba(varejo, "volume"), _aba(varejo, "contas")
    pvol, pcon = _aba(private, "volume"), _aba(private, "contas")
    vol = _extrair(vvol, _blocos_varejo(vvol), "varejo/volume")
    vol.update(_extrair(pvol, _bloco_private(pvol), "private/volume"))
    con = _extrair(vcon, _blocos_varejo(vcon), "varejo/contas")
    con.update(_extrair(pcon, _bloco_private(pcon), "private/contas"))
    dados = {"ref": ref, "credito": CREDITO, "unidade_volume": "R$ milhões", "unidade_contas": "contas (não pessoas)",
             "volume": vol, "contas": con}
    erros = conferir_somas(dados)
    if erros:
        raise ErroAnbima("a soma dos produtos não fecha com o total: " + "; ".join(erros[:5]))
    validar_anbima(dados, ref)
    return dados


# ---------- comando ----------

def processar(pasta: Path = PASTA_PLANILHAS, mes: str | None = None) -> dict:
    arqs = achar_planilhas(pasta, mes)
    refs = {seg: ref_do_nome(p) for seg, p in arqs.items()}
    if len(set(refs.values())) != 1:
        raise ErroAnbima(f"Varejo e Private de meses diferentes: {refs}")
    return extrair(ler(arqs["varejo"]), ler(arqs["private"]), refs["varejo"])


def destino(dados: dict, pasta: Path = PASTA_ANBIMA) -> Path:
    return pasta / f"{dados['ref']}.json"


def gravar(dados: dict, pasta: Path = PASTA_ANBIMA) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"{dados['ref']}.json"
    destino.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return destino


def commitar(destino: Path) -> None:
    rel = destino.relative_to(RAIZ).as_posix()
    subprocess.run(["git", "add", "--", rel], cwd=RAIZ, check=True)
    msg = f"ANBIMA {destino.stem}: números extraídos das planilhas de Varejo e Private (crédito à ANBIMA)"
    subprocess.run(["git", "commit", "-m", msg, "--", rel], cwd=RAIZ, check=True)
