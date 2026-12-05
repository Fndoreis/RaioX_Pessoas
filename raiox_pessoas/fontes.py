"""Clientes das fontes abertas: BCB SGS e IBGE SIDRA (I1); arquivos grandes do I2.

O acesso à rede fica em `Cliente`, que pode ser trocado nos testes por respostas gravadas.
Toda série devolvida é uma lista de (ref "AAAA-MM", valor) em ordem de data, sem mês repetido.
Arquivos (SCR.data, Tesouro, CVM) são baixados em fluxo para uma pasta temporária (`baixar`).
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable
from pathlib import Path

import requests

URL_SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
URL_SIDRA = "https://apisidra.ibge.gov.br/values/t/{tabela}/n1/all/v/{variaveis}/p/{inicio}-{fim}"

RE_DATA_SGS = re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")
RE_PERIODO_SIDRA = re.compile(r"^(\d{4})(0[1-9]|1[0-2])$")


class ErroFonte(RuntimeError):
    """A fonte não respondeu ou respondeu fora do formato esperado."""


Serie = list[tuple[str, float]]


class Cliente:
    """GET com tempo limite e novas tentativas. Não guarda nem envia nada além da URL."""

    def __init__(self, tentativas: int = 3, espera: float = 2.0, dormir: Callable[[float], None] = time.sleep):
        self.tentativas = tentativas
        self.espera = espera
        self.dormir = dormir
        self.sessao = requests.Session()

    def get_json(self, url: str, params: dict | None = None):
        ultimo = None
        for n in range(self.tentativas):
            try:
                r = self.sessao.get(url, params=params, timeout=(10, 60))
                if r.status_code == 200:
                    return r.json()
                ultimo = f"HTTP {r.status_code}"
                if r.status_code < 500 and r.status_code != 429:
                    break
            except (requests.RequestException, ValueError) as e:
                ultimo = type(e).__name__
            if n < self.tentativas - 1:
                self.dormir(self.espera * (2**n))
        raise ErroFonte(f"{url}: {ultimo}")

    def _repetir(self, url: str, fazer, tentativas: int | None = None):
        """Chama fazer() até dar certo; erro do pedido (4xx, exceto 429) não se repete."""
        ultimo = None
        tentativas = tentativas or self.tentativas
        for n in range(tentativas):
            try:
                return fazer()
            except ErroHTTP as e:
                ultimo = str(e)
                if e.status < 500 and e.status != 429:
                    break
            except (requests.RequestException, OSError) as e:
                ultimo = type(e).__name__
            if n < tentativas - 1:
                self.dormir(min(self.espera * (2**n), 60))
        raise ErroFonte(f"{url}: {ultimo}")

    def baixar(self, url: str, destino: Path, limite_bytes: int = 3 * 1024**3, tentativas: int = 6) -> Path:
        """Baixa em fluxo para `destino`, sem passar de `limite_bytes`. Apaga o parcial se falhar.

        Se a conexão cair no meio, a nova tentativa pede só o que falta (Range). Se o servidor
        não aceitar o pedido parcial (responde 200), recomeça do zero.
        """
        destino.unlink(missing_ok=True)

        def fazer():
            ja = destino.stat().st_size if destino.exists() else 0
            cab = {"Range": f"bytes={ja}-"} if ja else {}
            with self.sessao.get(url, stream=True, timeout=(10, 300), headers=cab) as r:
                if ja and r.status_code == 416:  # já estava completo
                    return destino
                if r.status_code not in ((200, 206) if ja else (200,)):
                    raise ErroHTTP(r.status_code)
                modo, total = ("ab", ja) if r.status_code == 206 else ("wb", 0)
                with destino.open(modo) as f:
                    for bloco in r.iter_content(1 << 20):
                        total += len(bloco)
                        if total > limite_bytes:
                            raise ErroFonte(f"{url}: arquivo maior que o limite de {limite_bytes} bytes")
                        f.write(bloco)
            return destino
        try:
            return self._repetir(url, fazer, tentativas)
        except BaseException:
            destino.unlink(missing_ok=True)
            raise

    def cauda(self, url: str, n: int = 65536) -> bytes:
        """Últimos n bytes do arquivo (Range). Serve para ler o índice de um .zip sem baixá-lo."""
        def fazer():
            r = self.sessao.get(url, headers={"Range": f"bytes=-{int(n)}"}, timeout=(10, 60))
            if r.status_code not in (200, 206):
                raise ErroHTTP(r.status_code)
            return r.content[-n:]
        return self._repetir(url, fazer)


class ErroHTTP(Exception):
    def __init__(self, status: int):
        super().__init__(f"HTTP {status}")
        self.status = status


def _ym(ano: int, mes: int) -> str:
    return f"{ano:04d}-{mes:02d}"


def _num(texto) -> float:
    try:
        v = float(str(texto).replace(",", "."))
    except ValueError as e:
        raise ErroFonte(f"valor não numérico: {texto!r}") from e
    if v != v or v in (float("inf"), float("-inf")):
        raise ErroFonte(f"valor inválido: {texto!r}")
    return v


def _ordenar(pares: list[tuple[str, float]], onde: str) -> Serie:
    vistos: dict[str, float] = {}
    for ref, v in pares:
        if ref in vistos and vistos[ref] != v:
            raise ErroFonte(f"{onde}: mês {ref} repetido com valores diferentes")
        vistos[ref] = v
    if not vistos:
        raise ErroFonte(f"{onde}: série vazia")
    return sorted(vistos.items())


def sgs(cliente: Cliente, codigo: int, inicio: str, fim: str) -> Serie:
    """Série mensal do SGS entre os meses inicio e fim (AAAA-MM), inclusive."""
    a0, m0 = map(int, inicio.split("-"))
    a1, m1 = map(int, fim.split("-"))
    params = {"formato": "json", "dataInicial": f"01/{m0:02d}/{a0}", "dataFinal": f"28/{m1:02d}/{a1}"}
    dados = cliente.get_json(URL_SGS.format(codigo=int(codigo)), params)
    if not isinstance(dados, list):
        raise ErroFonte(f"SGS {codigo}: resposta não é lista")
    pares = []
    for item in dados:
        m = RE_DATA_SGS.match(str(item.get("data", "")))
        if not m:
            raise ErroFonte(f"SGS {codigo}: data fora do formato: {item.get('data')!r}")
        dia, mes, ano = m.groups()
        if dia != "01":
            raise ErroFonte(f"SGS {codigo}: série não é mensal ({item['data']})")
        pares.append((_ym(int(ano), int(mes)), _num(item.get("valor"))))
    return _ordenar(pares, f"SGS {codigo}")


def sidra(cliente: Cliente, tabela: int, variaveis: list[int], inicio: str, fim: str) -> dict[int, Serie]:
    """Séries mensais, Brasil, de uma tabela do SIDRA. Devolve {variavel: serie}."""
    url = URL_SIDRA.format(tabela=int(tabela), variaveis=",".join(str(int(v)) for v in variaveis),
                           inicio=inicio.replace("-", ""), fim=fim.replace("-", ""))
    dados = cliente.get_json(url)
    if not isinstance(dados, list) or not dados or dados[0].get("V") != "Valor":
        raise ErroFonte(f"SIDRA {tabela}: cabeçalho fora do formato")
    por_var: dict[int, list] = {int(v): [] for v in variaveis}
    for item in dados[1:]:
        var = int(item.get("D2C", -1))
        m = RE_PERIODO_SIDRA.match(str(item.get("D3C", "")))
        if var not in por_var or not m:
            raise ErroFonte(f"SIDRA {tabela}: linha fora do formato: variável {item.get('D2C')!r}, período {item.get('D3C')!r}")
        if item.get("V") in ("...", "-", "X", ""):
            continue  # o SIDRA marca assim o que ainda não saiu ou não se aplica
        por_var[var].append((_ym(int(m.group(1)), int(m.group(2))), _num(item["V"])))
    return {v: _ordenar(p, f"SIDRA {tabela} v{v}") for v, p in por_var.items()}


def ultima_sgs(cliente: Cliente, codigo: int) -> str:
    """Rodada leve (T1.4): só o mês da última observação."""
    dados = cliente.get_json(URL_SGS.format(codigo=int(codigo)) + "/ultimos/2", {"formato": "json"})
    pares = []
    for item in dados if isinstance(dados, list) else []:
        m = RE_DATA_SGS.match(str(item.get("data", "")))
        if m:
            pares.append((_ym(int(m.group(3)), int(m.group(2))), 0.0))
    if not pares:
        raise ErroFonte(f"SGS {codigo}: sem observações")
    return max(p[0] for p in pares)


def ultima_sidra(cliente: Cliente, tabela: int, variavel: int) -> str:
    dados = cliente.get_json(f"https://apisidra.ibge.gov.br/values/t/{int(tabela)}/n1/all/v/{int(variavel)}/p/last%201")
    if not isinstance(dados, list) or len(dados) < 2:
        raise ErroFonte(f"SIDRA {tabela}: sem observações")
    m = RE_PERIODO_SIDRA.match(str(dados[-1].get("D3C", "")))
    if not m:
        raise ErroFonte(f"SIDRA {tabela}: período fora do formato")
    return _ym(int(m.group(1)), int(m.group(2)))


def sidra_linhas(cliente: Cliente, caminho: str) -> list[dict]:
    """Linhas de uma consulta qualquer ao SIDRA (`/values/...`), sem o cabeçalho."""
    dados = cliente.get_json("https://apisidra.ibge.gov.br/values/" + caminho.lstrip("/"))
    if not isinstance(dados, list) or not dados or dados[0].get("V") != "Valor":
        raise ErroFonte(f"SIDRA {caminho}: cabeçalho fora do formato")
    return dados[1:]
