"""Investidores do Tesouro Direto (T2.2; H03, RN10, RNF08).

O Tesouro Transparente publica a base inteira de investidores cadastrados, um arquivo por ano de
adesão (~900 MB compactados no total). Cada arquivo é baixado, lido em fluxo, agregado e apagado:
nenhum microdado sai do runner nem entra no repositório (RN10, RNF08).

Regras de contagem (metadados do Tesouro e H03):
- investidor = código único; quem tem conta em mais de uma instituição aparece em mais de uma linha;
- ativo = alguma conta com "Situacao da Conta" = A **e** "Operou 12 Meses" = S. A base não traz o saldo,
  e quase todo cadastro tem situação A; por isso o critério de operação nos últimos 12 meses (DEC-040);
- fora da contagem: pessoas jurídicas (adesão em 1900), instituições de caridade (gênero N) e
  idade com erro de cadastro ("00*");
- novo no mês = a primeira adesão do código cai no mês de referência;
- grupo com menos de 20 investidores aparece como "< 20" (RN10).
"""

from __future__ import annotations

import csv
import io
import re
import zipfile
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

from .fontes import Cliente, ErroFonte
from .ufs import UFS

COLUNAS = ["Codigo do Investidor", "Data de Adesao", "Genero", "Idade", "UF do Investidor", "Situacao da Conta", "Operou 12 Meses"]
FAIXAS_IDADE = ((0, 24), (25, 34), (35, 44), (45, 59), (60, 200))
MINIMO = 20  # RN10


def faixa_idade(texto: str) -> int | None:
    t = texto.strip()
    if not t.isdigit() or t.startswith("00"):
        return None
    idade = int(t)
    for k, (lo, hi) in enumerate(FAIXAS_IDADE):
        if lo <= idade <= hi:
            return k
    return None


def _mes_adesao(texto: str) -> str | None:
    """'dd/mm/aaaa' -> 'aaaa-mm'. None para pessoa jurídica (ano 1900) ou data fora do formato."""
    p = texto.strip().split("/")
    if len(p) != 3 or not all(x.isdigit() for x in p) or p[2] == "1900":
        return None
    return f"{p[2]}-{p[1]}"


class Agregador:
    """Recebe as linhas de todos os arquivos e guarda só o necessário para os agregados do mês `ref`.

    "Novo no mês" pede duas passagens: `candidatos` lê só o arquivo do ano de `ref` e guarda os
    códigos com adesão no mês; `ler` lê todos e descarta o candidato que tem adesão anterior.
    Assim a memória fica nos ativos (alguns milhões de inteiros), não nos ~30 milhões de cadastros.
    """

    def __init__(self, ref: str):
        self.ref = ref
        self.ativos: dict[int, int] = {}  # código -> uf*100 + gênero*10 + faixa de idade
        self.candidatos: set[int] = set()
        self.antigos: set[int] = set()
        self.max_adesao = ""
        self.linhas = 0
        self.contas_situacao_a = 0
        self.descartadas: Counter = Counter()

    def _linhas(self, texto: io.TextIOBase):
        leitor = csv.reader(texto, delimiter=";")
        cab = [c.strip().lstrip("﻿") for c in next(leitor, [])]
        faltam = [c for c in COLUNAS if c not in cab]
        if faltam:
            raise ErroFonte(f"Tesouro: colunas ausentes {faltam}")
        i = [cab.index(c) for c in COLUNAS]
        n = len(cab)
        for row in leitor:
            if len(row) < n:
                yield None
                continue
            yield [row[k] for k in i]

    @staticmethod
    def _valida(cod: str, adesao: str, gen: str, idade: str):
        """(código, mês de adesão, faixa de idade) ou o motivo do descarte."""
        mes = _mes_adesao(adesao)
        if mes is None:
            return "pessoa_juridica_ou_data"
        if gen not in ("M", "F"):
            return "genero"
        fx = faixa_idade(idade)
        if fx is None:
            return "idade"
        c = cod.strip()
        if not c.isdigit():
            return "codigo"
        return int(c), mes, fx

    def candidatos_do_mes(self, texto: io.TextIOBase) -> None:
        for r in self._linhas(texto):
            if r is None:
                continue
            v = self._valida(r[0], r[1], r[2], r[3])
            if not isinstance(v, str) and v[1] == self.ref:
                self.candidatos.add(v[0])

    def ler(self, texto: io.TextIOBase) -> None:
        for r in self._linhas(texto):
            if r is None:
                self.descartadas["linha_curta"] += 1
                continue
            self.linhas += 1
            v = self._valida(r[0], r[1], r[2], r[3])
            if isinstance(v, str):
                self.descartadas[v] += 1
                continue
            cod, mes, fx = v
            if mes > self.max_adesao:
                self.max_adesao = mes
            if mes < self.ref and cod in self.candidatos:
                self.antigos.add(cod)
            if r[5] == "A":
                self.contas_situacao_a += 1
            if r[5] == "A" and r[6] == "S" and cod not in self.ativos:
                uf = r[4].strip()
                k = UFS.index(uf) if uf in UFS else 99
                self.ativos[cod] = k * 100 + (r[2] == "F") * 10 + fx

    def resultado(self) -> dict:
        """Contagens do mês (sem máscara; o "< 20" é aplicado em `perfil` e `mascarar`)."""
        def vazio():
            return {"total": 0, "mulheres": 0, "idades": [0] * len(FAIXAS_IDADE)}
        por_uf = {u: vazio() for u in UFS}
        brasil = vazio()
        sem_uf = 0
        for x in self.ativos.values():
            k, fem, fx = x // 100, (x // 10) % 10, x % 10
            grupos = [brasil] + ([por_uf[UFS[k]]] if k < len(UFS) else [])
            sem_uf += k >= len(UFS)
            for g in grupos:
                g["total"] += 1
                g["mulheres"] += fem
                g["idades"][fx] += 1
        return {"ref": self.ref, "ativos": brasil, "por_uf": por_uf, "ativos_sem_uf": sem_uf,
                "novos_no_mes": len(self.candidatos - self.antigos), "max_adesao": self.max_adesao,
                "linhas_lidas": self.linhas, "contas_situacao_a": self.contas_situacao_a, "descartadas": dict(self.descartadas)}


def mascarar(n: int) -> int | str:
    return n if n >= MINIMO else f"< {MINIMO}"


def perfil(grupo: dict) -> dict | None:
    """Proporções de mulheres e de faixas de idade. None se algum grupo tiver menos de 20 (RN10)."""
    tot = grupo["total"]
    if tot < MINIMO or any(0 < x < MINIMO for x in [grupo["mulheres"], tot - grupo["mulheres"], *grupo["idades"]]):
        return None
    idades = [round(x / tot, 4) for x in grupo["idades"]]
    idades[-1] = round(1 - sum(idades[:-1]), 4)  # a soma fecha em 1 depois do arredondamento
    return {"mulheres": round(grupo["mulheres"] / tot, 4), "idades": idades}


@contextmanager
def _abrir(p: Path):
    """Abre .csv ou .zip (com um .csv dentro) como texto, em fluxo, e fecha tudo no fim."""
    if p.suffix.lower() != ".zip":
        with p.open(encoding="utf-8-sig", errors="replace", newline="") as f:
            yield f
        return
    with zipfile.ZipFile(p) as z:
        nomes = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(nomes) != 1:
            raise ErroFonte(f"Tesouro: {p.name} devia ter 1 CSV, tem {len(nomes)}")
        with z.open(nomes[0]) as bruto, io.TextIOWrapper(bruto, encoding="utf-8-sig", errors="replace", newline="") as f:
            yield f


def agregar(arquivos: dict[int, Path], ref: str) -> dict:
    """arquivos = {ano de adesão: caminho}. Lê primeiro o ano de `ref` (candidatos a novo) e depois todos."""
    return agregar_em_fluxo(sorted(arquivos), lambda ano: arquivos[ano], ref, apagar=False)


def agregar_em_fluxo(anos: list[int], obter, ref: str, apagar: bool = True) -> dict:
    """Como `agregar`, mas pede cada arquivo a `obter(ano)` (que pode baixá-lo) e apaga depois de ler.

    Assim o disco guarda um arquivo por vez (RNF08).
    """
    ag = Agregador(ref)
    ano_ref = int(ref[:4])
    ordem = ([ano_ref] if ano_ref in anos else []) + [a for a in anos if a != ano_ref]
    for a in ordem:
        caminho = obter(a)
        try:
            if a == ano_ref:
                with _abrir(caminho) as f:
                    ag.candidatos_do_mes(f)
            with _abrir(caminho) as f:
                ag.ler(f)
        finally:
            if apagar:
                caminho.unlink(missing_ok=True)
    return ag.resultado()


URL_CKAN = "https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show"
CONJUNTO = "investidores-do-tesouro-direto"
RE_RECURSO = re.compile(r"investidorestesourodireto(?:ate)?(\d{4})\.zip$")


def recursos(cliente: Cliente) -> dict[int, dict]:
    """{ano: {"url", "modificado": "AAAA-MM-DD"}} dos .zip anuais (o de "até 2017" fica como 2017)."""
    dados = cliente.get_json(URL_CKAN, {"id": CONJUNTO})
    try:
        lista = dados["result"]["resources"]
    except (KeyError, TypeError) as e:
        raise ErroFonte("Tesouro: resposta do catálogo fora do formato") from e
    out = {}
    for r in lista:
        m = RE_RECURSO.search(str(r.get("url", "")))
        if m:
            out[int(m.group(1))] = {"url": r["url"], "modificado": str(r.get("last_modified") or "")[:10]}
    if not out or not all(re.match(r"^\d{4}-\d{2}-\d{2}$", r["modificado"]) for r in out.values()):
        raise ErroFonte("Tesouro: catálogo sem os arquivos anuais ou sem data de atualização")
    return out


def ref_publicada(rec: dict[int, dict]) -> str:
    """O arquivo é gerado no começo do mês com os dados até o fim do mês anterior (metadados do Tesouro)."""
    from .datas import ant

    return ant(max(r["modificado"] for r in rec.values())[:7], 1)


DIAS_DESATUALIZADO = 20


def desatualizados(rec: dict[int, dict]) -> list[dict]:
    """Arquivos anuais atualizados mais de DIAS_DESATUALIZADO dias antes do mais novo.

    Visto em 05/12/2026: o arquivo de 2021 estava com data de 03/05/2026 e os demais, de 05/12/2026.
    Os investidores desse ano entram com a situação daquela data.
    """
    from datetime import date

    mais_novo = max(date.fromisoformat(r["modificado"]) for r in rec.values())
    return [{"ano": a, "modificado": r["modificado"]} for a, r in sorted(rec.items())
            if (mais_novo - date.fromisoformat(r["modificado"])).days > DIAS_DESATUALIZADO]


def coletar(cliente: Cliente, pasta: Path) -> dict:
    rec = recursos(cliente)
    ref = ref_publicada(rec)

    def obter(ano):
        return cliente.baixar(rec[ano]["url"], pasta / f"tesouro_{ano}.zip")

    out = agregar_em_fluxo(sorted(rec), obter, ref)
    if out["max_adesao"] < ref:  # o catálogo foi atualizado, mas os dados não avançaram
        out["ref"], out["novos_no_mes"] = out["max_adesao"], None
    out["arquivos_desatualizados"] = desatualizados(rec)
    return out
