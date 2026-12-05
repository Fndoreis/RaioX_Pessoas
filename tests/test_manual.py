"""I3 / T3.3: camada manual (U-MAN), integração com o ciclo e S-B3 para o link de citação.

U-MAN: link https obrigatório, domínio permitido, pesquisa com período e amostra, M2 com categorias fechadas.
"""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from raiox_pessoas import __main__ as cli
from raiox_pessoas import config, manual, seguranca, site
from raiox_pessoas.edicao import validar_fatos
from raiox_pessoas.ufs import UFS

DOMINIO_B3 = "b3" + ".com" + ".br"  # em partes, para não disparar a própria varredura
AGORA = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def cfg():
    return config.carregar()


def _m3(**kw):
    return {"id": "M3", "valor": 5.9, "ref": "2026-09", "fonte_nome": "B3, perfil pessoa física",
            "link": f"https://www.{DOMINIO_B3}/pt_br/perfil", **kw}


def _m1(ref="2026-11", **kw):
    base = {"ref": ref, "fonte_nome": "CNC, PEIC", "link": "https://portaldocomercio.org.br/peic",
            "periodo_campo": "01 a 20/11/2026", "amostra": 18000}
    return [{"id": "M1", "valor": 77.0, **base, **kw}, {"id": "M1_ATRASO", "valor": 29.0, **base}]


def _aplicar(cfg, tmp_path, regs, mes="2026-12", autor="socio1"):
    return manual.aplicar(mes, autor, json.dumps(regs), cfg, tmp_path, AGORA)


def test_caminho_feliz_grava_e_revalida(cfg, tmp_path):
    destino = _aplicar(cfg, tmp_path, [_m3(), *_m1()])
    dados = json.loads(destino.read_text(encoding="utf-8"))
    assert dados["mes"] == "2026-12" and set(dados["registros"]) == {"M1", "M1_ATRASO", "M3"}
    m3 = dados["registros"]["M3"]
    assert m3 == {"valor": 5.9, "unidade": "milhões", "ref": "2026-09", "natureza": "R", "fonte_nome": "B3, perfil pessoa física",
                  "link": f"https://www.{DOMINIO_B3}/pt_br/perfil", "autor": "socio1", "data": "2026-12-05"}
    assert dados["registros"]["M1"]["amostra"] == 18000
    manual.validar_arquivo(dados, "2026-12", cfg)
    # um segundo envio no mesmo mês mescla (corrige M3, mantém M1)
    _aplicar(cfg, tmp_path, [_m3(valor=6.0)], autor="socio2")
    dados = json.loads(destino.read_text(encoding="utf-8"))
    assert dados["registros"]["M3"]["valor"] == 6.0 and dados["registros"]["M3"]["autor"] == "socio2"
    assert "M1" in dados["registros"]


@pytest.mark.parametrize("mexe,erro", [
    ({"link": ""}, "link: obrigatório"),
    ({"link": None}, "link: obrigatório"),
    ({"link": f"http://www.{DOMINIO_B3}/x"}, "https"),
    ({"link": "https://exemplo.org/x"}, "fora dos permitidos"),
    ({"link": f"https://www.{DOMINIO_B3}.exemplo.org/x"}, "fora dos permitidos"),
    ({"link": f"https://usuario@www.{DOMINIO_B3}/x"}, "e-mail"),
    ({"link": f"https://www.{DOMINIO_B3}:8443/x"}, "sem usuário nem porta"),
    ({"valor": "5,9"}, "número inválido"),
    ({"valor": 500}, "fora da faixa"),
    ({"ref": "2027-01"}, "depois do mês"),
    ({"ref": "09/2026"}, "AAAA-MM"),
    ({"fonte_nome": ""}, "fonte_nome: obrigatório"),
    ({"fonte_nome": "x" * 300}, "texto inválido"),
    ({"fonte_nome": "fulano" + "@" + "exemplo.com"}, "e-mail"),
    ({"extra": 1}, "campos não previstos"),
    ({"periodo_campo": "jan", "amostra": 10}, "só valem para pesquisa"),
])
def test_recusa_registro(cfg, tmp_path, mexe, erro):
    with pytest.raises(manual.ErroManual, match=erro):
        _aplicar(cfg, tmp_path, [_m3(**mexe)])
    assert not (tmp_path / "2026-12.json").exists()  # nada gravado


def test_pesquisa_exige_periodo_e_amostra(cfg, tmp_path):
    with pytest.raises(manual.ErroManual, match="periodo_campo: obrigatório"):
        _aplicar(cfg, tmp_path, _m1(periodo_campo=""))
    with pytest.raises(manual.ErroManual, match="amostra"):
        _aplicar(cfg, tmp_path, _m1(amostra=None))


def test_m1_e_atraso_entram_juntos(cfg, tmp_path):
    with pytest.raises(manual.ErroManual, match="entram juntos"):
        _aplicar(cfg, tmp_path, _m1()[:1])


def test_um_registro_ruim_derruba_o_envio_inteiro(cfg, tmp_path):
    with pytest.raises(manual.ErroManual):
        _aplicar(cfg, tmp_path, [*_m1(), _m3(link="")])
    assert not (tmp_path / "2026-12.json").exists()


@pytest.mark.parametrize("texto,erro", [
    ("{}", "lista"), ("[]", "lista"), ("nao json", "não é JSON"),
    (json.dumps([_m3(), _m3()]), "repetido"), (json.dumps([{"id": "A2", "valor": 1}]), "fora da lista"),
])
def test_entrada_invalida(cfg, tmp_path, texto, erro):
    with pytest.raises(manual.ErroManual, match=erro):
        manual.aplicar("2026-12", "socio1", texto, cfg, tmp_path, AGORA)


def test_entrada_grande_e_autor_desconhecido(cfg, tmp_path):
    with pytest.raises(manual.ErroManual, match="bytes"):
        manual.aplicar("2026-12", "socio1", " " * (65 * 1024), cfg, tmp_path, AGORA)
    with pytest.raises(manual.ErroManual, match="apelido"):
        manual.aplicar("2026-12", "alguem", json.dumps([_m3()]), cfg, tmp_path, AGORA)


# ---------- M2 por UF, idade e gênero ----------

def _csv_m2(ufs=UFS, idades=True, generos=True):
    linhas = ["recorte,categoria,valor"] + [f"uf,{u.lower()},{40 + i * 0.5}" for i, u in enumerate(ufs)]
    if idades:
        linhas += [f"idade,{f},{30 + i}" for i, f in enumerate(["até 24", "25–34", "35–44", "45–59", "60+"])]
    if generos:
        linhas += ["genero,Feminino,50.5", "genero,masculino,49.0"]
    return "\n".join(linhas)


def _m2(tabela):
    return {"id": "M2", "valor": 51.1, "ref": "2026-10", "fonte_nome": "Serasa, Mapa da Inadimplência",
            "link": "https://www.serasa.com.br/limpa-nome-online/blog/mapa-da-inadimplencia/", "tabela": tabela}


def test_m2_tabela_colada(cfg, tmp_path):
    destino = _aplicar(cfg, tmp_path, [_m2(_csv_m2())])
    tab = json.loads(destino.read_text(encoding="utf-8"))["registros"]["M2"]["tabela"]
    assert len(tab) == 27 + 5 + 2
    assert tab[0] == ["uf", "RO", 40.0] and ["genero", "feminino", 50.5] in tab


@pytest.mark.parametrize("tabela,erro", [
    (_csv_m2(ufs=UFS[:-1]), "27 UFs"),
    (_csv_m2().replace("uf,df,", "uf,XX,"), "categoria 'XX'"),
    (_csv_m2() + "\nuf,SP,10", "repetido"),
    (_csv_m2() + "\nrenda,alta,10", "recorte 'renda'"),
    (_csv_m2().replace("idade,60+,34", "idade,60+,abc"), "não numérico"),
    (_csv_m2().replace("genero,masculino,49.0", "genero,masculino,149"), "fora da faixa"),
    (_csv_m2().replace("idade,60+,34\n", ""), "por idade"),
    (_csv_m2() + "\na,b", "3 colunas"),
])
def test_m2_tabela_recusada(cfg, tmp_path, tabela, erro):
    with pytest.raises(manual.ErroManual, match=erro):
        _aplicar(cfg, tmp_path, [_m2(tabela)])


def test_so_m2_aceita_tabela(cfg, tmp_path):
    with pytest.raises(manual.ErroManual, match="só o M2"):
        _aplicar(cfg, tmp_path, [_m3(tabela="uf,SP,1")])


# ---------- edição: último valor, defasado (H06) e recorte por UF ----------

def test_fatos_manuais_e_defasagem(cfg, tmp_path):
    _aplicar(cfg, tmp_path, [_m3(ref="2026-03"), _m2(_csv_m2()), *_m1(ref="2026-10")], mes="2026-10")
    _aplicar(cfg, tmp_path, [*_m1(valor=78.0, ref="2026-12")], mes="2026-12")
    todos = manual.carregar(cfg, tmp_path)
    fatos, por_uf = manual.fatos_manuais(todos, "2026-12", cfg)
    por_id = {f["id"]: f for f in fatos}
    assert por_id["M1"]["valor"] == 78.0 and por_id["M1"]["estado"] == "ok"
    assert por_id["M3"]["estado"] == "defasado"  # ref 2026-03, limite de 6 meses: em destaque
    assert por_id["M3"]["fonte"] == "B3_MANUAL"
    assert por_uf["M2"]["valores"]["RO"] == 40.0 and por_uf["M2"]["brasil"] == 51.1
    doc = {"edicao": "2026-12", "gerado_em": "x", "fatos": fatos, "por_uf": por_uf}
    validar_fatos(doc, cfg, "2026-12")  # o contrato de fatos.json aceita os fatos manuais
    # a edição de nov não vê o que foi digitado em dez
    assert {f["id"]: f["valor"] for f in manual.fatos_manuais(todos, "2026-11", cfg)[0]}["M1"] == 77.0
    assert {f["id"]: f["ref"] for f in manual.fatos_manuais(todos, "2026-11", cfg)[0]}["M1"] == "2026-10"


def test_arquivo_adulterado_e_recusado(cfg, tmp_path):
    destino = _aplicar(cfg, tmp_path, [_m3()])
    dados = json.loads(destino.read_text(encoding="utf-8"))
    dados["registros"]["M3"]["unidade"] = "%"
    destino.write_text(json.dumps(dados), encoding="utf-8")
    with pytest.raises(manual.ErroManual, match="diferente do esquema"):
        manual.carregar(cfg, tmp_path)


def test_site_recebe_ultimo_registro_com_link(cfg, tmp_path):
    _aplicar(cfg, tmp_path, [_m3()])
    dados = site.montar(cfg, pasta_manual=tmp_path)
    assert dados["manual"]["M3"]["link"].startswith("https://") and dados["manual"]["M3"]["mes"] == "2026-12"
    assert dados["manuais"]["M2"]["tabela"] is True and "dominios" not in dados["manuais"]["M3"]


# ---------- S-B3: o domínio só como link de citação ----------

def test_dominio_b3_so_como_link_nos_dados(tmp_path):
    (tmp_path / "manual").mkdir()
    (tmp_path / "manual" / "2026-12.json").write_text(f'{{"link": "https://www.{DOMINIO_B3}/x"}}', encoding="utf-8")
    (tmp_path / "manual" / "outro.json").write_text(f'{{"link": "https://www.{DOMINIO_B3}/x"}}', encoding="utf-8")
    (tmp_path / "manual" / "2026-11.json").write_text(f'{{"nota": "{DOMINIO_B3}"}}', encoding="utf-8")
    arqs = ["manual/2026-12.json", "manual/outro.json", "manual/2026-11.json"]
    achados = seguranca.varrer_dominios(arqs, [DOMINIO_B3], [], tmp_path)
    assert {a.arquivo for a in achados} == {"manual/outro.json", "manual/2026-11.json"}


# ---------- comando ----------

def test_comando_manual(cfg, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(manual, "PASTA_MANUAL", tmp_path)
    monkeypatch.setattr(manual.aplicar, "__defaults__", (tmp_path, None))
    monkeypatch.setattr(cli.config, "RAIZ", tmp_path.parent)
    assert cli.main(["manual", "--mes", "2026-12", "--autor", "socio1", "--registros", json.dumps([_m3()])]) == 0
    assert "M3" in capsys.readouterr().out
    assert (tmp_path / "2026-12.json").exists()
    assert cli.main(["manual", "--mes", "2026-12", "--autor", "socio1", "--registros", "[]"]) == 2
    assert Path(tmp_path / "2026-12.json").exists()
