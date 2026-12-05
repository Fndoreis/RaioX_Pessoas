"""U-SGS e leitura do SIDRA: formato, ordem, tipos e erros (H01, RN04). Sem rede."""

import pytest
import requests

from raiox_pessoas import fontes as F


class Fixo:
    def __init__(self, resposta):
        self.resposta = resposta
        self.pedidos = []

    def get_json(self, url, params=None):
        self.pedidos.append((url, params))
        return self.resposta


def test_sgs_ordena_e_tipa():
    cli = Fixo([{"data": "01/11/2026", "valor": "1004828"}, {"data": "01/10/2026", "valor": "1010036"}])
    assert F.sgs(cli, 7836, "2026-01", "2026-12") == [("2026-10", 1010036.0), ("2026-11", 1004828.0)]
    url, params = cli.pedidos[0]
    assert url.endswith("bcdata.sgs.7836/dados")
    assert params == {"formato": "json", "dataInicial": "01/01/2026", "dataFinal": "28/12/2026"}


@pytest.mark.parametrize("resposta,trecho", [
    ({"erro": "x"}, "não é lista"),
    ([{"data": "2026-10-01", "valor": "1"}], "formato"),
    ([{"data": "15/10/2026", "valor": "1"}], "não é mensal"),
    ([{"data": "01/10/2026", "valor": "abc"}], "não numérico"),
    ([{"data": "01/10/2026", "valor": "nan"}], "inválido"),
    ([{"data": "01/10/2026", "valor": "1"}, {"data": "01/10/2026", "valor": "2"}], "repetido"),
    ([], "vazia"),
])
def test_sgs_recusa_formato_inesperado(resposta, trecho):
    with pytest.raises(F.ErroFonte, match=trecho):
        F.sgs(Fixo(resposta), 1, "2026-01", "2026-12")


CAB = {"V": "Valor", "D2C": "Variável (Código)", "D3C": "Mês (Código)"}


def test_sidra_separa_variaveis_e_ignora_marcas():
    resp = [CAB,
            {"V": "4.63", "D2C": "2265", "D3C": "202610"},
            {"V": "4.58", "D2C": "2265", "D3C": "202609"},
            {"V": "...", "D2C": "2265", "D3C": "202611"},
            {"V": "7706.59", "D2C": "2266", "D3C": "202610"}]
    cli = Fixo(resp)
    out = F.sidra(cli, 1737, [2265, 2266], "2026-09", "2026-11")
    assert out[2265] == [("2026-09", 4.58), ("2026-10", 4.63)]
    assert out[2266] == [("2026-10", 7706.59)]
    assert cli.pedidos[0][0].endswith("/t/1737/n1/all/v/2265,2266/p/202609-202611")


@pytest.mark.parametrize("resp,trecho", [
    ([{"V": "outra coisa"}], "cabeçalho"),
    ([CAB, {"V": "1", "D2C": "9999", "D3C": "202610"}], "fora do formato"),
    ([CAB, {"V": "1", "D2C": "2265", "D3C": "2026T3"}], "fora do formato"),
    ([CAB, {"V": "...", "D2C": "2265", "D3C": "202610"}], "vazia"),
])
def test_sidra_recusa_formato_inesperado(resp, trecho):
    with pytest.raises(F.ErroFonte, match=trecho):
        F.sidra(Fixo(resp), 1737, [2265], "2026-01", "2026-12")


class Resp:
    def __init__(self, status, corpo=None):
        self.status_code = status
        self.corpo = corpo

    def json(self):
        if isinstance(self.corpo, Exception):
            raise self.corpo
        return self.corpo


class Sessao:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = 0

    def get(self, url, params=None, timeout=None):
        self.chamadas += 1
        r = self.respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def _cliente(respostas):
    esperas = []
    c = F.Cliente(tentativas=3, espera=1, dormir=esperas.append)
    c.sessao = Sessao(respostas)
    return c, esperas


def test_cliente_tenta_de_novo_em_erro_temporario():
    c, esperas = _cliente([requests.ConnectionError(), Resp(503), Resp(200, [1])])
    assert c.get_json("https://x") == [1]
    assert esperas == [1, 2]


def test_cliente_desiste_depois_das_tentativas():
    c, _ = _cliente([Resp(500), Resp(502), Resp(503)])
    with pytest.raises(F.ErroFonte, match="HTTP 503"):
        c.get_json("https://x")


def test_cliente_nao_insiste_em_erro_do_pedido():
    c, esperas = _cliente([Resp(404)])
    with pytest.raises(F.ErroFonte, match="HTTP 404"):
        c.get_json("https://x")
    assert c.sessao.chamadas == 1 and esperas == []


def test_cliente_trata_json_invalido():
    c, _ = _cliente([Resp(200, ValueError("json")), Resp(200, ValueError("json")), Resp(200, ValueError("json"))])
    with pytest.raises(F.ErroFonte, match="ValueError"):
        c.get_json("https://x")


class RespFluxo:
    """Resposta em fluxo que pode cair no meio (como o ChunkedEncodingError visto no Actions)."""

    def __init__(self, status, blocos, cai_depois=None):
        self.status_code = status
        self.blocos = blocos
        self.cai_depois = cai_depois

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def iter_content(self, n):
        for k, b in enumerate(self.blocos):
            if self.cai_depois is not None and k == self.cai_depois:
                raise requests.exceptions.ChunkedEncodingError("conexão caiu")
            yield b


class SessaoArquivo:
    def __init__(self, conteudo: bytes, quedas: int, aceita_range=True):
        self.conteudo, self.quedas, self.aceita_range = conteudo, quedas, aceita_range
        self.pedidos = []

    def get(self, url, stream=False, timeout=None, headers=None):
        inicio = int((headers or {}).get("Range", "bytes=0-")[6:-1] or 0)
        self.pedidos.append(inicio)
        status = 206 if inicio and self.aceita_range else 200
        dados = self.conteudo[inicio:] if status == 206 else self.conteudo
        blocos = [dados[i:i + 4] for i in range(0, len(dados), 4)]
        cai = 1 if self.quedas > 0 else None
        self.quedas -= 1
        return RespFluxo(status, blocos, cai)


def test_baixar_retoma_de_onde_parou(tmp_path):
    c, _ = _cliente([])
    c.sessao = SessaoArquivo(b"0123456789abcdef", quedas=2)
    destino = c.baixar("https://x/arquivo.zip", tmp_path / "a.zip")
    assert destino.read_bytes() == b"0123456789abcdef"
    assert c.sessao.pedidos == [0, 4, 8]  # cada tentativa pede só o que falta


def test_baixar_recomeca_se_o_servidor_ignora_o_range(tmp_path):
    c, _ = _cliente([])
    c.sessao = SessaoArquivo(b"0123456789abcdef", quedas=1, aceita_range=False)
    assert c.baixar("https://x/a.zip", tmp_path / "a.zip").read_bytes() == b"0123456789abcdef"


def test_baixar_desiste_e_apaga_o_parcial(tmp_path):
    c, _ = _cliente([])
    c.sessao = SessaoArquivo(b"0123456789abcdef", quedas=99)
    with pytest.raises(F.ErroFonte, match="ChunkedEncodingError"):
        c.baixar("https://x/a.zip", tmp_path / "a.zip", tentativas=3)
    assert not (tmp_path / "a.zip").exists()
