"""I6 (T6.2, T6.3, T6.5): assinar, travas de publicação e registro de erros, refeitos no servidor (RN07–RN09, RN21)."""

import json
from datetime import UTC, datetime

import pytest

from raiox_pessoas import config, edicao, publicacao
from raiox_pessoas.config import RAIZ
from raiox_pessoas.publicacao import ErroPublicacao

TEXTO = "Em nov/2026, 28,1% da renda; crédito de R$ 3,9 tri; 3,41 milhões no Tesouro; 81% endividadas."
AGORA = datetime(2027, 3, 10, 12, 0, tzinfo=UTC)
MES = "2027-02"


@pytest.fixture(scope="module")
def cfg():
    return config.carregar()


@pytest.fixture
def pasta(tmp_path, cfg):
    """Uma edição de verdade (não fictícia) recém-saída do ciclo, já preparada em edicoes/."""
    fatos = json.loads((RAIZ / "tests" / "fixtures" / "edicoes_teste" / MES / "fatos.json").read_text(encoding="utf-8"))
    fatos.pop("ficticio")
    ciclo = tmp_path / "ciclo"
    ciclo.mkdir()
    (ciclo / "fatos.json").write_text(json.dumps(fatos, ensure_ascii=False), encoding="utf-8")
    (ciclo / "checagem.json").write_text(json.dumps({"edicao": MES, "alertas": []}), encoding="utf-8")
    eds = tmp_path / "edicoes"
    publicacao.preparar(ciclo, cfg, eds)
    return eds


def _ler(pasta, nome):
    return json.loads((pasta / MES / nome).read_text(encoding="utf-8"))


def _mudar_fatos(pasta, mudar):
    f = _ler(pasta, "fatos.json")
    mudar(f)
    (pasta / MES / "fatos.json").write_text(json.dumps(f, ensure_ascii=False), encoding="utf-8")


def _assinar(pasta, cfg, texto=TEXTO, video=None):
    return publicacao.assinar(MES, "socio1", texto, video, cfg, pasta, AGORA)


def test_preparar_cria_rascunho_vazio_e_nao_apaga_a_leitura(pasta, cfg):
    assert _ler(pasta, "leitura.json") == {"edicao": MES, "estado": "rascunho", "origem": "socio", "manchete": "",
                                           "texto": "", "numeros_citados": []}
    assert publicacao.mes_da_previa(pasta) == MES
    _assinar(pasta, cfg)
    ciclo = pasta.parent / "ciclo"
    publicacao.preparar(ciclo, cfg, pasta)
    assert _ler(pasta, "leitura.json")["estado"] == "assinada"


def test_assinar_grava_hashes_citacoes_e_video(pasta, cfg):
    lei = _assinar(pasta, cfg, TEXTO.replace(". ", ".\r\n"), "https://youtu.be/dQw4w9WgXcQ?t=3")
    assert lei["estado"] == "assinada" and lei["autor"] == "socio1" and lei["data"] == "2027-03-10"
    assert lei["sha256"] == edicao.sha_texto(lei["texto"])
    assert lei["sha256_fatos"] == edicao.sha_fatos(_ler(pasta, "fatos.json"))
    assert len(lei["numeros_citados"]) == 4
    assert lei["video"] == "dQw4w9WgXcQ"
    assert lei["manchete"] == TEXTO
    edicao.validar_leitura(_ler(pasta, "leitura.json"), MES, {"socio1", "socio2"})


@pytest.mark.parametrize(("autor", "texto", "trecho"), [
    ("socio1", TEXTO + " E 35,2% de algo que não existe.", "RN07"),
    ("socio1", "Em mar/2031 a renda caiu.", "RN07"),
    ("socio1", "Contato: alguem" + "@exemplo.com", "e-mail"),
    ("socio1", "   ", "vazia"),
    ("socio1", "a" * 6001, "6000"),
    ("socio1", "linha\x00nula", "controle"),
    ("intruso", TEXTO, "apelido"),
])
def test_assinar_recusa(pasta, cfg, autor, texto, trecho):
    with pytest.raises(ErroPublicacao, match=trecho):
        publicacao.assinar(MES, autor, texto, None, cfg, pasta, AGORA)
    assert _ler(pasta, "leitura.json")["estado"] == "rascunho"


@pytest.mark.parametrize("link", ["https://evil.example/watch?v=dQw4w9WgXcQ", "javascript:alert(1)",
                                  "https://www.youtube.com/watch?v=curto", "x" * 300])
def test_video_so_do_youtube(link):
    with pytest.raises(ErroPublicacao, match="vídeo"):
        publicacao.id_video(link)


@pytest.mark.parametrize(("link", "vid"), [
    ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ("https://m.youtube.com/watch?v=dQw4w9WgXcQ&t=1", "dQw4w9WgXcQ"),
    ("https://www.youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ("dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ("", None),
    (None, None),
])
def test_video_aceita(link, vid):
    assert publicacao.id_video(link) == vid


def test_manchete_e_a_primeira_frase():
    assert publicacao.manchete("A dívida subiu. O investimento também.") == "A dívida subiu."
    assert publicacao.manchete("Título\nCorpo") == "Título"
    assert publicacao.manchete("R$ 3,9 tri em crédito.") == "R$ 3,9 tri em crédito."


def _tipos(pasta, cfg, **kw):
    return [b["tipo"] for b in publicacao.bloqueios(MES, cfg, pasta, **kw)]


def test_bloqueios_na_ordem_da_publicacao(pasta, cfg):
    assert _tipos(pasta, cfg) == ["nao_assinada"]
    lei = _assinar(pasta, cfg, video="dQw4w9WgXcQ")
    assert _tipos(pasta, cfg) == ["video_sem_confirmacao"]
    assert _tipos(pasta, cfg, video_confirmado=True) == []
    # texto mexido à mão depois da assinatura
    adulterada = {**lei, "texto": lei["texto"] + " Mais."}
    (pasta / MES / "leitura.json").write_text(json.dumps(adulterada, ensure_ascii=False), encoding="utf-8")
    assert "leitura_alterada" in _tipos(pasta, cfg, video_confirmado=True)


def test_fatos_mudados_depois_da_assinatura_bloqueiam(pasta, cfg):
    _assinar(pasta, cfg)
    _mudar_fatos(pasta, lambda f: f["fatos"][0].update(fonte=""))
    assert _tipos(pasta, cfg) == ["fatos_alterados", "sem_fonte"]


def _sem_citacao(pasta, cfg):
    """Um indicador automático que o TEXTO não cita."""
    cat = cfg["indicadores"]["indicadores"]
    citados = {c["id_fato"].split(".")[0] for c in _assinar(pasta, cfg)["numeros_citados"]}
    return next(f["id"] for f in _ler(pasta, "fatos.json")["fatos"]
                if f["id"] not in citados and not cat[f["id"]].get("manual"))


def test_indisponivel_so_publica_com_justificativa(pasta, cfg):
    iid = _sem_citacao(pasta, cfg)
    _mudar_fatos(pasta, lambda f: next(x for x in f["fatos"] if x["id"] == iid).update(estado="indisponivel"))
    lei = _assinar(pasta, cfg)
    assert _tipos(pasta, cfg) == ["indisponivel"]
    with pytest.raises(ErroPublicacao, match="bloqueada"):
        publicacao.publicar(MES, "socio2", lei["sha256"], False, {}, cfg, pasta, AGORA)
    with pytest.raises(ErroPublicacao, match="e-mail"):
        publicacao.publicar(MES, "socio2", lei["sha256"], False, {iid: "ver" + "@x.com"}, cfg, pasta, AGORA)
    with pytest.raises(ErroPublicacao, match="não está indisponível"):
        publicacao.publicar(MES, "socio2", lei["sha256"], False, {"A2": "x", iid: "y"}, cfg, pasta, AGORA)
    pub = publicacao.publicar(MES, "socio2", lei["sha256"], False, {iid: "Fonte fora do ar no dia 9."}, cfg, pasta,
                              AGORA)
    assert pub["justificativas"] == {iid: "Fonte fora do ar no dia 9."}


def test_publicar_exige_a_leitura_que_o_socio_viu(pasta, cfg):
    lei = _assinar(pasta, cfg)
    with pytest.raises(ErroPublicacao, match="recarregue"):
        publicacao.publicar(MES, "socio2", "0" * 64, False, None, cfg, pasta, AGORA)
    with pytest.raises(ErroPublicacao, match="apelido"):
        publicacao.publicar(MES, "fulano", lei["sha256"], False, None, cfg, pasta, AGORA)
    with pytest.raises(ErroPublicacao, match="verdadeiro"):
        publicacao.publicar(MES, "socio2", lei["sha256"], "sim", None, cfg, pasta, AGORA)
    assert not (pasta / MES / "publicado.json").exists()
    pub = publicacao.publicar(MES, "socio2", lei["sha256"], False, None, cfg, pasta, AGORA)
    assert pub == _ler(pasta, "publicado.json")
    assert pub["quando"] == "2027-03-10T12:00:00Z" and pub["por"] == "socio2"
    edicao.validar_publicado(pub, MES, {"socio1", "socio2"})
    # publicada, a edição não muda mais: nem assinatura, nem novo ciclo, nem segunda publicação
    with pytest.raises(ErroPublicacao, match="já publicada"):
        _assinar(pasta, cfg)
    with pytest.raises(ErroPublicacao, match="já publicada"):
        publicacao.preparar(pasta.parent / "ciclo", cfg, pasta)
    with pytest.raises(ErroPublicacao, match="já publicada"):
        publicacao.publicar(MES, "socio2", lei["sha256"], False, None, cfg, pasta, AGORA)
    assert _tipos(pasta, cfg) == ["ja_publicada"]
    assert publicacao.mes_da_previa(pasta) is None


ERRO = {"indicador": "A2", "valor_publicado": 28.1, "valor_correto": 28.4,
        "fonte": "https://www.bcb.gov.br/estatisticas", "achado_em": "2027-03-09", "descricao": "Série revista."}


def _publicar(pasta, cfg):
    lei = _assinar(pasta, cfg)
    publicacao.publicar(MES, "socio2", lei["sha256"], False, None, cfg, pasta, AGORA)


def test_erro_so_em_edicao_publicada_e_fica_registrado(pasta, cfg):
    with pytest.raises(ErroPublicacao, match="publicada"):
        publicacao.registrar_erro(MES, "socio1", ERRO, cfg, pasta, AGORA)
    _publicar(pasta, cfg)
    e = publicacao.registrar_erro(MES, "socio1", ERRO, cfg, pasta, AGORA)
    assert e["por"] == "socio1" and e["registrado_em"] == "2027-03-10T12:00:00Z"
    publicacao.registrar_erro(MES, "socio1", {**ERRO, "indicador": "A3"}, cfg, pasta, AGORA)
    doc = _ler(pasta, "erros.json")
    assert [x["indicador"] for x in doc["erros"]] == ["A2", "A3"]
    edicao.validar_erros(doc, MES, cfg)
    tudo = edicao.carregar_tudo(cfg, pasta)
    assert publicacao.errata(tudo["edicoes"][MES], cfg).startswith(
        cfg["indicadores"]["indicadores"]["A2"]["nome"] + ": publicado 28,1, correto 28,4 (achado em 09/03/2027)")


@pytest.mark.parametrize(("mudar", "trecho"), [
    ({"indicador": "ZZ"}, "lista fechada"),
    ({"valor_correto": 28.1}, "igual"),
    ({"valor_correto": "28,4"}, "número"),
    ({"fonte": "http://bcb.gov.br"}, "https"),
    ({"fonte": "https://a b"}, "https"),
    ({"achado_em": "2027-03-11"}, "até hoje"),
    ({"achado_em": "ontem"}, "AAAA-MM-DD"),
    ({"descricao": "falar com x" + "@y.com"}, "e-mail"),
    ({"extra": 1}, "não previstos"),
])
def test_erro_recusado(pasta, cfg, mudar, trecho):
    _publicar(pasta, cfg)
    with pytest.raises(ErroPublicacao, match=trecho):
        publicacao.registrar_erro(MES, "socio1", {**ERRO, **mudar}, cfg, pasta, AGORA)
    assert not (pasta / MES / "erros.json").exists()


def test_contador_zera_no_erro_e_ignora_ficticias():
    def ed(quando=None, erros=()):
        d = {"fatos": {}}
        if quando:
            d["publicado"] = {"quando": quando}
        if erros:
            d["erros"] = {"erros": [{"registrado_em": r} for r in erros]}
        return d
    assert publicacao.contador({"2026-12": ed()}) == 0
    eds = {"2027-01": ed("2027-02-10T00:00:00Z"), "2027-02": ed("2027-03-10T00:00:00Z")}
    assert publicacao.contador(eds) == 2
    eds["2027-01"] = ed("2027-02-10T00:00:00Z", ["2027-03-15T00:00:00Z"])
    assert publicacao.contador(eds) == 0
    eds["2027-03"] = ed("2027-04-10T00:00:00Z")
    assert publicacao.contador(eds) == 1


def test_carregar_tudo_valida_a_edicao_publicada(pasta, cfg):
    _publicar(pasta, cfg)
    tudo = edicao.carregar_tudo(cfg, pasta)
    ed = tudo["edicoes"][MES]
    assert publicacao.visivel(ed) and "checagem" in ed
    (pasta / MES / "publicado.json").write_text(json.dumps({**ed["publicado"], "por": "a" + "@b.c"}), encoding="utf-8")
    with pytest.raises(edicao.ErroEdicao):
        edicao.carregar_tudo(cfg, pasta)


def _doc_ia(rascunho, alertas=()):
    return {"edicao": MES, "checagem": {"alertas": list(alertas)}, "rascunho": rascunho, "custo_mes_brl": 1.5}


def test_rascunho_da_ia_entra_mas_nao_troca_a_assinatura(pasta, cfg):
    r = {"veredito": "Endividando.", "texto": "Contato x" + "@y.com.", "numeros_citados": [],
         "problemas": [{"tipo": "rn07", "trecho": "9%", "detalhe": "sem fato"}]}
    publicacao.gravar_ia(MES, _doc_ia(r, [{"tipo": "ia", "mensagem": "olhe A2"}]), pasta)
    lei = _ler(pasta, "leitura.json")
    assert lei["origem"] == "ia" and lei["manchete"] == "Endividando." and "@" not in lei["texto"]
    assert lei["problemas"][0]["trecho"] == "9%"
    edicao.validar_leitura(lei, MES, {"socio1"})
    chk = _ler(pasta, "checagem.json")
    assert chk["ia"]["alertas"] == [{"tipo": "ia", "mensagem": "olhe A2"}] and chk["ia"]["custo_mes_brl"] == 1.5
    # sem chave: o rascunho anterior fica, só com o aviso
    publicacao.gravar_ia(MES, _doc_ia({"aviso": "sem chave"}), pasta)
    assert _ler(pasta, "leitura.json")["texto"] == lei["texto"] and _ler(pasta, "leitura.json")["aviso"] == "sem chave"
    _assinar(pasta, cfg)
    publicacao.gravar_ia(MES, _doc_ia(r), pasta)
    assert _ler(pasta, "leitura.json")["estado"] == "assinada"


def test_edicao_ficticia_nao_e_assinada(cfg):
    with pytest.raises(ErroPublicacao, match="teste"):
        publicacao.assinar(MES, "socio1", TEXTO, None, cfg, RAIZ / "tests" / "fixtures" / "edicoes_teste")


def test_preparar_nao_regrava_fatos_iguais_e_a_assinatura_continua_valendo(pasta, cfg):
    """Ciclo diário (QA 2): outro horário de execução, mesmos números → a assinatura não é invalidada."""
    _assinar(pasta, cfg)
    ciclo = pasta.parent / "ciclo"
    f = json.loads((ciclo / "fatos.json").read_text(encoding="utf-8"))
    f["gerado_em"] = "2099-01-01T00:00:00Z"
    (ciclo / "fatos.json").write_text(json.dumps(f, ensure_ascii=False), encoding="utf-8")
    publicacao.preparar(ciclo, cfg, pasta)
    assert _ler(pasta, "fatos.json")["gerado_em"] != "2099-01-01T00:00:00Z"
    assert "fatos_alterados" not in [x["tipo"] for x in publicacao.bloqueios(MES, cfg, pasta, video_confirmado=True)]


def test_preparar_recusa_sobrescrever_edicao_de_teste(tmp_path, cfg):
    """QA 1: o ciclo real do mês não pode apagar uma edição fictícia que ocupa a mesma pasta."""
    ciclo = tmp_path / "ciclo"
    ciclo.mkdir()
    fatos = json.loads((RAIZ / "tests" / "fixtures" / "edicoes_teste" / MES / "fatos.json").read_text(encoding="utf-8"))
    (ciclo / "fatos.json").write_text(json.dumps(fatos, ensure_ascii=False), encoding="utf-8")
    (ciclo / "checagem.json").write_text(json.dumps({"edicao": MES, "alertas": []}), encoding="utf-8")
    eds = tmp_path / "edicoes"
    publicacao.preparar(ciclo, cfg, eds)  # a primeira vez cria (fictícia, como a pasta de teste)
    fatos["gerado_em"] = "2099-01-01T00:00:00Z"
    fatos["ficticio"] = False  # o ciclo real não traz a marca; a pasta já guardada traz
    (ciclo / "fatos.json").write_text(json.dumps(fatos, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ErroPublicacao, match="teste"):
        publicacao.preparar(ciclo, cfg, eds)
