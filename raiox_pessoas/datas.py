"""Meses no formato AAAA-MM."""

from __future__ import annotations

import re
from datetime import UTC, datetime

RE_MES = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def validar_mes(mes: str) -> str:
    if not isinstance(mes, str) or not RE_MES.match(mes):
        raise ValueError(f"mês inválido: {mes!r} (use AAAA-MM)")
    return mes


def ant(mes: str, k: int) -> str:
    """O mês k meses antes (k negativo vai para a frente)."""
    a, m = map(int, validar_mes(mes).split("-"))
    t = a * 12 + (m - 1) - k
    return f"{t // 12:04d}-{t % 12 + 1:02d}"


def distancia(mais_novo: str, mais_velho: str) -> int:
    a, m = map(int, mais_novo.split("-"))
    b, n = map(int, mais_velho.split("-"))
    return (a - b) * 12 + (m - n)


def mes_atual(agora: datetime | None = None) -> str:
    agora = agora or datetime.now(UTC)
    return f"{agora.year:04d}-{agora.month:02d}"
