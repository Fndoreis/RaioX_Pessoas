"""Prévia, assinatura, publicação e registro de erros (I6: T6.1–T6.5; H10–H12, H16, H18; RN06–RN09, RN21).

O estado fica no git (ARQUITETURA 4), em edicoes/AAAA-MM/:
  fatos.json, checagem.json   gravados pelo ciclo (`preparar`); a IA soma os alertas dela em checagem.json
  leitura.json                rascunho (da IA ou vazio) ou assinada: texto, números citados, sha256 do texto e
                              dos fatos, apelido, data e o id do vídeo (opcional)
  publicado.json              quem publicou, quando, sha256 da leitura e dos fatos, justificativas
  erros.json                  erros achados depois da publicação (RN09)

Os workflows `assinar`, `publicar` e `registrar-erro` chamam as funções daqui. Tudo o que vem do navegador é
entrada não confiável: as checagens que bloqueiam (RN07, RN08, RN21) são refeitas aqui, no servidor.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path

from . import numeros
from .edicao import (
    PASTA_EDICOES,
    RE_VIDEO,
    ErroEdicao,
    ler_json,
    listar_edicoes,
    sha_fatos,
    sha_texto,
    validar_fatos,
    validar_leitura,
)

MAX_TEXTO = 6000
MAX_CURTO = 300
RE_YT = re.compile(r"^https://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?v=|shorts/|live/|embed/)|youtu\.be/)"
                   r"([A-Za-z0-9_-]{11})(?:[?&#].*)?$")
RE_DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ErroPublicacao(ValueError):
    """Pedido recusado. Nada é gravado."""


def _agora(agora: datetime | None) -> datetime:
    return agora or datetime.now(UTC)


def _gravar(caminho: Path, doc: dict) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def _texto_curto(v, onde: str, limite: int = MAX_CURTO, obrigatorio: bool = True) -> str:
    if v is None or (isinstance(v, str) and not v.strip()):
        if obrigatorio:
            raise ErroPublicacao(f"{onde}: obrigatório")
        return ""
    if not isinstance(v, str) or len(v) > limite or any(ord(c) < 32 for c in v):
        raise ErroPublicacao(f"{onde}: texto inválido (até {limite} caracteres, uma linha)")
    if "@" in v:
        raise ErroPublicacao(f"{onde}: nenhum e-mail no repositório (DEC-032)")
    return v.strip()


def publicada(pasta_ed: Path) -> bool:
    return (pasta_ed / "publicado.json").exists()


def visivel(ed: dict) -> bool:
    """No painel entram as edições publicadas e as de teste (fictícias, anteriores ao I6)."""
    return "publicado" in ed or bool(ed["fatos"].get("ficticio"))


def mes_da_previa(pasta: Path = PASTA_EDICOES) -> str | None:
    """A edição mais recente ainda não publicada (e que não é de teste)."""
    for mes in reversed(listar_edicoes(pasta)):
        if not publicada(pasta / mes) and not ler_json(pasta / mes / "fatos.json").get("ficticio"):
            return mes
    return None


def _edicao_aberta(mes: str, pasta: Path) -> Path:
    pasta_ed = pasta / mes
    if not (pasta_ed / "fatos.json").exists():
        raise ErroPublicacao(f"{mes}: edição não existe (rode o ciclo do mês)")
    if publicada(pasta_ed):
        raise ErroPublicacao(f"{mes}: edição já publicada; correções entram como erro registrado (RN09)")
    if ler_json(pasta_ed / "fatos.json").get("ficticio"):
        raise ErroPublicacao(f"{mes}: edição de teste não é assinada nem publicada")
    return pasta_ed


# ---------------------------------------------------------------- prévia (ciclo e IA)

def leitura_vazia(mes: str, aviso: str | None = None) -> dict:
    doc = {"edicao": mes, "estado": "rascunho", "origem": "socio", "manchete": "", "texto": "", "numeros_citados": []}
    if aviso:
        doc["aviso"] = aviso
    return doc


def preparar(pasta_ciclo: Path, cfg: dict, pasta: Path = PASTA_EDICOES) -> Path:
    """Copia fatos.json e checagem.json do ciclo para edicoes/AAAA-MM/ (a prévia). Edição publicada não muda."""
    fatos = ler_json(pasta_ciclo / "fatos.json")
    mes = fatos.get("edicao", "")
    validar_fatos(fatos, cfg, mes)
    destino = pasta / mes
    if publicada(destino):
        raise ErroPublicacao(f"{mes}: edição já publicada; o ciclo não a altera")
    atual = ler_json(destino / "fatos.json") if (destino / "fatos.json").exists() else None
    if atual and atual.get("ficticio"):
        raise ErroPublicacao(f"{mes}: edição de teste (fictícia); o ciclo não a sobrescreve")
    # Fatos iguais aos de antes (só o horário do ciclo muda): não regrava, para a assinatura valer (o sha inclui o arquivo todo).
    if not (atual and {**atual, "gerado_em": ""} == {**fatos, "gerado_em": ""}):
        _gravar(destino / "fatos.json", fatos)
    _gravar(destino / "checagem.json", ler_json(pasta_ciclo / "checagem.json"))
    if not (destino / "leitura.json").exists():
        _gravar(destino / "leitura.json", leitura_vazia(mes))
    return destino


def _sem_arroba(t: str) -> str:
    return t.replace("@", " ")


def gravar_ia(mes: str, doc_ia: dict, pasta: Path = PASTA_EDICOES) -> None:
    """Soma a checagem da IA em checagem.json e grava o rascunho, se a leitura ainda não foi assinada."""
    pasta_ed = _edicao_aberta(mes, pasta)
    chk = ler_json(pasta_ed / "checagem.json")
    ia: dict = {"alertas": [{**a, "mensagem": _sem_arroba(a["mensagem"])} for a in doc_ia["checagem"]["alertas"]]}
    if doc_ia["checagem"].get("aviso"):
        ia["aviso"] = _sem_arroba(doc_ia["checagem"]["aviso"])
    ia["custo_mes_brl"] = doc_ia.get("custo_mes_brl")
    chk["ia"] = ia
    _gravar(pasta_ed / "checagem.json", chk)
    leitura = ler_json(pasta_ed / "leitura.json")
    if leitura.get("estado") == "assinada":
        return  # o texto do sócio não é trocado; ele pede um novo rascunho só se quiser
    r = doc_ia["rascunho"]
    if r.get("aviso"):
        nova = leitura_vazia(mes, _sem_arroba(r["aviso"]))
        if leitura.get("texto"):  # mantém o rascunho anterior e só avisa
            nova = {**leitura, "aviso": _sem_arroba(r["aviso"])}
    else:
        texto = _sem_arroba(r["veredito"].strip() + "\n\n" + r["texto"].strip())
        nova = {"edicao": mes, "estado": "rascunho", "origem": "ia", "manchete": manchete(texto), "texto": texto,
                "numeros_citados": r["numeros_citados"],
                "problemas": [{**x, "trecho": _sem_arroba(x["trecho"]), "detalhe": _sem_arroba(x["detalhe"])}
                              for x in r.get("problemas", [])]}
    _gravar(pasta_ed / "leitura.json", nova)


# ---------------------------------------------------------------- assinar (T6.2)

def manchete(texto: str) -> str:
    """A primeira frase vira a manchete do painel."""
    t = texto.strip()
    m = re.search(r"(?<=[.!?])\s|\n", t)
    return (t[: m.start()] if m else t).strip()[:MAX_CURTO]


def id_video(link) -> str | None:
    """Só o id do YouTube vai ao repositório (o painel monta o player do youtube-nocookie, RN21)."""
    if link is None or (isinstance(link, str) and not link.strip()):
        return None
    if not isinstance(link, str) or len(link) > 200:
        raise ErroPublicacao("vídeo: link inválido")
    link = link.strip()
    if RE_VIDEO.match(link):
        return link
    m = RE_YT.match(link)
    if not m:
        raise ErroPublicacao("vídeo: use um link do YouTube (https://www.youtube.com/watch?v=... ou https://youtu.be/...)")
    return m.group(1)


def normalizar_texto(texto) -> str:
    if not isinstance(texto, str):
        raise ErroPublicacao("texto: obrigatório")
    t = texto.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not t:
        raise ErroPublicacao("texto: a leitura está vazia")
    if len(t) > MAX_TEXTO:
        raise ErroPublicacao(f"texto: até {MAX_TEXTO} caracteres")
    if any(ord(c) < 32 and c != "\n" for c in t):
        raise ErroPublicacao("texto: caractere de controle")
    if "@" in t:
        raise ErroPublicacao("texto: nenhum e-mail no repositório (DEC-032)")
    return t


def assinar(mes: str, autor: str, texto, video, cfg: dict, pasta: Path = PASTA_EDICOES,
            agora: datetime | None = None) -> dict:
    """H10: grava a leitura assinada. Número ou mês sem fato bloqueia a assinatura (RN07, RN08)."""
    apelidos = {s["apelido"] for s in cfg["socios"]["socios"]}
    if autor not in apelidos:
        raise ErroPublicacao("autor: apelido fora de config/socios.yaml")
    pasta_ed = _edicao_aberta(mes, pasta)
    t = normalizar_texto(texto)
    fatos = ler_json(pasta_ed / "fatos.json")
    citados = numeros.citar(t, fatos, cfg["indicadores"])
    probs = numeros.validar(t, citados, fatos, cfg["indicadores"])
    if probs:
        lista = "; ".join(f"{p['trecho']} ({p['tipo']})" for p in probs[:10])
        raise ErroPublicacao(f"a leitura cita o que não está nos fatos do mês: {lista} (RN07)")
    leitura = {"edicao": mes, "estado": "assinada", "origem": "socio", "manchete": manchete(t), "texto": t,
               "numeros_citados": citados, "autor": autor, "data": _agora(agora).strftime("%Y-%m-%d"),
               "sha256": sha_texto(t), "sha256_fatos": sha_fatos(fatos), "video": id_video(video)}
    validar_leitura(leitura, mes, apelidos)
    _gravar(pasta_ed / "leitura.json", leitura)
    return leitura


# ---------------------------------------------------------------- publicar (T6.3)

def indisponiveis(fatos: dict, cfg: dict) -> list[str]:
    """Indicadores automáticos que falharam na coleta: só saem com justificativa (RN08)."""
    cat = cfg["indicadores"]["indicadores"]
    return [f["id"] for f in fatos["fatos"] if f.get("estado") == "indisponivel" and not cat[f["id"]].get("manual")]


def bloqueios(mes: str, cfg: dict, pasta: Path = PASTA_EDICOES, video_confirmado: bool = False,
              justificativas: dict | None = None) -> list[dict]:
    """RN08 e RN21: o que impede publicar. Lista vazia = pode publicar."""
    pasta_ed = pasta / mes
    if not (pasta_ed / "fatos.json").exists():
        return [{"tipo": "sem_edicao", "detalhe": "a edição não existe"}]
    if publicada(pasta_ed):
        return [{"tipo": "ja_publicada", "detalhe": "a edição já foi publicada"}]
    fatos = ler_json(pasta_ed / "fatos.json")
    leitura = ler_json(pasta_ed / "leitura.json") if (pasta_ed / "leitura.json").exists() else {}
    out = []
    if leitura.get("estado") != "assinada":
        out.append({"tipo": "nao_assinada", "detalhe": "a leitura ainda não foi assinada"})
    else:
        if leitura.get("sha256") != sha_texto(leitura.get("texto", "")):
            out.append({"tipo": "leitura_alterada", "detalhe": "a leitura mudou depois da assinatura"})
        if leitura.get("sha256_fatos") != sha_fatos(fatos):
            out.append({"tipo": "fatos_alterados", "detalhe": "os fatos mudaram depois da assinatura: assine de novo"})
        citados = numeros.citar(leitura.get("texto", ""), fatos, cfg["indicadores"])
        for p in numeros.validar(leitura.get("texto", ""), citados, fatos, cfg["indicadores"]):
            out.append({"tipo": "rn07", "detalhe": f"a leitura cita {p['trecho']}, que não está nos fatos"})
        if leitura.get("video") and not video_confirmado:
            out.append({"tipo": "video_sem_confirmacao",
                        "detalhe": "vídeo cadastrado sem a confirmação de que os números dele estão nos fatos (RN21)"})
    for f in fatos["fatos"]:
        if f.get("estado") != "indisponivel" and (not f.get("fonte") or not f.get("ref")):
            out.append({"tipo": "sem_fonte", "detalhe": f"{f['id']}: número sem fonte ou sem data de referência"})
    just = justificativas or {}
    for iid in indisponiveis(fatos, cfg):
        if not str(just.get(iid, "")).strip():
            out.append({"tipo": "indisponivel", "detalhe": f"{iid} não foi coletado: rode a coleta de novo ou justifique"})
    return out


def publicar(mes: str, autor: str, sha256_leitura, video_confirmado, justificativas, cfg: dict,
             pasta: Path = PASTA_EDICOES, agora: datetime | None = None) -> dict:
    """H12: grava publicado.json, se nada bloqueia. O push resultante faz o Pages publicar."""
    apelidos = {s["apelido"] for s in cfg["socios"]["socios"]}
    if autor not in apelidos:
        raise ErroPublicacao("autor: apelido fora de config/socios.yaml")
    pasta_ed = _edicao_aberta(mes, pasta)
    if not isinstance(video_confirmado, bool):
        raise ErroPublicacao("video_confirmado: verdadeiro ou falso")
    if justificativas is None:
        justificativas = {}
    if not isinstance(justificativas, dict) or len(justificativas) > 20:
        raise ErroPublicacao("justificativas: objeto {id: texto}")
    fatos = ler_json(pasta_ed / "fatos.json")
    validas = set(indisponiveis(fatos, cfg))
    just = {}
    for iid, txt in justificativas.items():
        if iid not in validas:
            raise ErroPublicacao(f"justificativas: {iid} não está indisponível nesta edição")
        just[iid] = _texto_curto(txt, f"justificativa de {iid}")
    probs = bloqueios(mes, cfg, pasta, video_confirmado, just)
    if probs:
        raise ErroPublicacao("publicação bloqueada: " + "; ".join(p["detalhe"] for p in probs))
    leitura = ler_json(pasta_ed / "leitura.json")
    if sha256_leitura != leitura["sha256"]:
        raise ErroPublicacao("a leitura que você viu não é a que está assinada: recarregue a prévia")
    doc = {"edicao": mes, "por": autor, "quando": _agora(agora).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "sha256_leitura": leitura["sha256"], "sha256_fatos": sha_fatos(fatos), "video": leitura.get("video"),
           "video_confirmado": video_confirmado, "justificativas": just}
    _gravar(pasta_ed / "publicado.json", doc)
    return doc


# ---------------------------------------------------------------- erros (T6.5, RN09)

def registrar_erro(mes: str, autor: str, registro, cfg: dict, pasta: Path = PASTA_EDICOES,
                   agora: datetime | None = None) -> dict:
    """H16: o erro é permanente, vira errata na edição e zera o contador."""
    from .manual import _numero

    apelidos = {s["apelido"] for s in cfg["socios"]["socios"]}
    if autor not in apelidos:
        raise ErroPublicacao("autor: apelido fora de config/socios.yaml")
    pasta_ed = pasta / mes
    if not publicada(pasta_ed):
        raise ErroPublicacao(f"{mes}: só se registra erro em edição publicada")
    if not isinstance(registro, dict) or set(registro) - {"indicador", "valor_publicado", "valor_correto", "fonte",
                                                          "achado_em", "descricao"}:
        raise ErroPublicacao("registro: campos não previstos")
    if registro.get("indicador") not in cfg["indicadores"]["indicadores"]:
        raise ErroPublicacao("indicador: fora da lista fechada")
    try:
        pub, cor = _numero(registro.get("valor_publicado"), "valor publicado"), _numero(registro.get("valor_correto"), "valor correto")
    except ValueError as e:
        raise ErroPublicacao(str(e)) from e
    if pub == cor:
        raise ErroPublicacao("o valor correto é igual ao publicado")
    fonte = _texto_curto(registro.get("fonte"), "fonte")
    if not fonte.startswith("https://") or " " in fonte:
        raise ErroPublicacao("fonte: link https que comprova o valor correto")
    achado = str(registro.get("achado_em", ""))
    hoje = _agora(agora).strftime("%Y-%m-%d")
    if not RE_DATA.match(achado) or achado > hoje:
        raise ErroPublicacao("achado_em: data AAAA-MM-DD, até hoje")
    erro = {"indicador": registro["indicador"], "valor_publicado": pub, "valor_correto": cor, "fonte": fonte,
            "achado_em": achado, "descricao": _texto_curto(registro.get("descricao"), "descrição", obrigatorio=False),
            "por": autor, "registrado_em": _agora(agora).strftime("%Y-%m-%dT%H:%M:%SZ")}
    arq = pasta_ed / "erros.json"
    doc = ler_json(arq) if arq.exists() else {"edicao": mes, "erros": []}
    doc["erros"].append(erro)
    _gravar(arq, doc)
    return erro


def contador(edicoes: dict) -> int:
    """Edições publicadas depois do último erro registrado (DEC-008: 3 seguidas sem erro abrem a v1)."""
    ultimo = max((e["registrado_em"] for ed in edicoes.values() for e in ed.get("erros", {}).get("erros", [])),
                 default="")
    return sum(1 for ed in edicoes.values() if "publicado" in ed and ed["publicado"]["quando"] > ultimo)


def errata(ed: dict, cfg: dict) -> str | None:
    """Texto da errata montado só com campos fechados e números (o painel mostra por textContent)."""
    erros = ed.get("erros", {}).get("erros", [])
    if not erros:
        return None
    nomes = cfg["indicadores"]["indicadores"]

    def br(v):
        return f"{v:,.4f}".rstrip("0").rstrip(".").replace(",", "X").replace(".", ",").replace("X", ".")

    partes = [f"{nomes[e['indicador']]['nome']}: publicado {br(e['valor_publicado'])}, correto {br(e['valor_correto'])} "
              f"(achado em {e['achado_em'][8:10]}/{e['achado_em'][5:7]}/{e['achado_em'][:4]})" for e in erros]
    return "; ".join(partes)


def erro_de_edicao(e: Exception) -> str:
    return str(e) if isinstance(e, ErroPublicacao | ErroEdicao) else f"{type(e).__name__}"
