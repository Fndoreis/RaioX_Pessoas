"""Varredura do repositório (TESTS: S-SEG, S-B3, S-WF; DEC-032, RN05, ARQUITETURA 7.2).

Roda sobre os arquivos versionados (git ls-files). No CI, isso cobre o diff de cada push.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

import yaml

from .config import RAIZ

# E-mail: qualquer endereço. O repositório é público e não guarda e-mail nenhum (DEC-032).
RE_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
# Segredos com formato conhecido.
SEGREDOS = {
    "chave Anthropic": re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}"),
    "chave OpenAI": re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{20,}"),
    "token GitHub": re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"),
    "chave AWS": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "token Cloudflare": re.compile(r"(?i)cloudflare[^\n]{0,40}['\"][A-Za-z0-9_-]{40}['\"]"),
    "chave privada": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}
# Onde o domínio proibido não pode aparecer (RN05): código, configuração, workflows e site.
EXT_CODIGO = {".py", ".js", ".html", ".css", ".yaml", ".yml", ".toml", ".json", ".txt", ".in", ".cfg"}
EXT_BINARIAS = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".zip", ".xlsx", ".pdf", ".woff", ".woff2"}
RE_EXPR_INSEGURA = re.compile(r"\$\{\{\s*(?:inputs\.|github\.event\.|github\.head_ref)")
RE_USES_SHA = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")


@dataclass(frozen=True)
class Achado:
    arquivo: str
    linha: int
    tipo: str

    def __str__(self) -> str:
        return f"{self.arquivo}:{self.linha}: {self.tipo}"


def arquivos_versionados(raiz: Path = RAIZ) -> list[str]:
    saida = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=raiz, capture_output=True, text=True, check=True,
    ).stdout
    return sorted({linha.strip() for linha in saida.splitlines() if linha.strip()})


def _texto(raiz: Path, rel: str) -> str | None:
    caminho = raiz / rel
    if caminho.suffix.lower() in EXT_BINARIAS or not caminho.is_file():
        return None
    try:
        return caminho.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None


def varrer_segredos(arquivos: list[str], raiz: Path = RAIZ) -> list[Achado]:
    achados = []
    for rel in arquivos:
        texto = _texto(raiz, rel)
        if texto is None:
            continue
        for n, linha in enumerate(texto.splitlines(), 1):
            if RE_EMAIL.search(linha):
                achados.append(Achado(rel, n, "e-mail"))
            for nome, rx in SEGREDOS.items():
                if rx.search(linha):
                    achados.append(Achado(rel, n, nome))
    return achados


# Citação da fonte (RN05, DEC-042): nos dados manuais e no arquivo gerado para o painel, o domínio pode
# aparecer só como valor de um campo "link" (o link que o sócio digitou para a fonte). Nada o acessa.
RE_ARQ_CITACAO = re.compile(r"^(manual/\d{4}-\d{2}\.json|site/dados/edicoes\.js)$")
RE_CAMPO_LINK = re.compile(r'"link":\s*"https://[^"\s]*"')


def varrer_dominios(arquivos: list[str], dominios: list[str], permitidos: list[str], raiz: Path = RAIZ) -> list[Achado]:
    achados = []
    for rel in arquivos:
        if Path(rel).suffix.lower() not in EXT_CODIGO or rel in permitidos:
            continue
        texto = _texto(raiz, rel)
        if texto is None:
            continue
        if RE_ARQ_CITACAO.match(rel):
            texto = RE_CAMPO_LINK.sub('"link":""', texto)
        for n, linha in enumerate(texto.splitlines(), 1):
            for dom in dominios:
                # a própria lista de domínios proibidos, em config/fontes.yaml, não é uso do domínio
                if rel == "config/fontes.yaml" and linha.strip() == f"- {dom}":
                    continue
                if dom in linha.lower():
                    achados.append(Achado(rel, n, f"domínio proibido {dom}"))
    return achados


def checar_workflow(texto: str, nome: str) -> list[Achado]:
    """S-WF: permissions no topo, nada de ${{ inputs/github.event }} dentro de run:, Actions por SHA."""
    achados = []
    doc = yaml.safe_load(texto) or {}
    if "permissions" not in doc:
        achados.append(Achado(nome, 1, "sem 'permissions' no topo"))
    elif doc["permissions"] not in ({"contents": "read"}, "read-all", {}):
        achados.append(Achado(nome, 1, "'permissions' do topo além de contents: read"))
    for job_nome, job in (doc.get("jobs") or {}).items():
        for passo in job.get("steps", []):
            uses = passo.get("uses")
            if uses and not uses.startswith("./") and not RE_USES_SHA.match(uses):
                achados.append(Achado(nome, 1, f"{job_nome}: Action sem SHA fixo ({uses})"))
            run = passo.get("run", "")
            if RE_EXPR_INSEGURA.search(run):
                achados.append(Achado(nome, 1, f"{job_nome}: expressão de entrada dentro de run:"))
    return achados


def varrer_tudo(raiz: Path = RAIZ) -> list[Achado]:
    from .config import carregar

    cfg = carregar(raiz / "config")
    arquivos = arquivos_versionados(raiz)
    achados = varrer_segredos(arquivos, raiz)
    fontes = cfg["fontes"]
    achados += varrer_dominios(arquivos, fontes["dominios_proibidos"], fontes.get("citacoes_permitidas", []), raiz)
    for rel in arquivos:
        if rel.startswith(".github/workflows/") and rel.endswith((".yml", ".yaml")):
            achados += checar_workflow((raiz / rel).read_text(encoding="utf-8"), rel)
    return achados
