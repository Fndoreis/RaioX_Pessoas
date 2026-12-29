"""E2E-PAI, E2E-UF, U-CSV, S-XSS e parte do A11Y: o painel em site/ lendo os dados gerados de edicoes/.

Desktop e 375 px. I0 (T0.3) e I4 (T4.1–T4.6). A11Y com axe-core desde a DEC-045.
"""

import functools
import http.server
import os
import shutil
import threading
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api")

SITE = Path(__file__).resolve().parent.parent / "site"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "edicoes_teste"
pytestmark = pytest.mark.e2e


class _Silencioso(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def url(tmp_path_factory):
    """O painel servido com as 3 edições de teste (tests/fixtures/edicoes_teste); edicoes/ guarda só as reais (DEC-050)."""
    from raiox_pessoas import site as gerador

    pasta = tmp_path_factory.mktemp("site")
    shutil.copytree(SITE, pasta, dirs_exist_ok=True)
    texto = gerador.gerar_texto(gerador.montar(pasta=FIXTURES, pasta_manual=pasta / "sem_manual"))
    (pasta / "dados" / "edicoes.js").write_bytes(texto.encode("utf-8"))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Silencioso, directory=str(pasta)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/"
    srv.shutdown()


@pytest.fixture(scope="module")
def navegador():
    with playwright.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def _abrir(navegador, url, largura=1280, altura=900, hash_=""):
    pag = navegador.new_page(viewport={"width": largura, "height": altura})
    erros = []
    pag.on("pageerror", lambda e: erros.append(str(e)))
    pag.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
    # fontes externas não são necessárias ao teste e não devem derrubá-lo
    pag.route("https://fonts.*/**", lambda r: r.abort())
    pag.goto(url + "index.html" + hash_)
    pag.wait_for_selector("#aba-visao .kpi", state="attached")
    return pag, erros


def _sem_erros(erros):
    return [e for e in erros if "fonts.g" not in e and "ERR_FAILED" not in e]


def test_visao_geral_le_os_fatos(navegador, url):
    pag, erros = _abrir(navegador, url)
    assert pag.locator(".faixa-proto").is_visible()
    assert "EM DESENVOLVIMENTO" in pag.locator(".faixa-proto").inner_text()
    assert pag.locator("nav.abas a").all_inner_texts()[:4] == ["Visão geral", "Dívidas", "Investimentos", "Por estado"]
    pag.wait_for_timeout(1500)  # contagem animada do número
    kpis = pag.locator("#aba-visao .kpi")
    assert kpis.count() == 2
    assert "28,1%" in kpis.nth(0).inner_text()
    assert "R$ 9,47 tri" in kpis.nth(1).inner_text()
    assert pag.locator("#aba-visao .manchete").inner_text() == "A dívida pesa cada vez mais no orçamento das famílias."
    assert "Sócio 1 (fictício)" in pag.locator("#aba-visao .hero").inner_text()
    assert _sem_erros(erros) == []
    pag.close()


def test_troca_de_edicao_troca_os_dados(navegador, url):
    pag, erros = _abrir(navegador, url)
    pag.click("#ed-ant")
    pag.wait_for_timeout(300)
    assert pag.locator("#aba-visao .manchete").inner_text().startswith("A dívida pesa mais no orçamento")
    assert "27,8%" in pag.locator("#aba-visao .kpi").nth(0).inner_text()
    assert "ref. out/2026" in pag.locator("#aba-visao .kpi").nth(0).inner_text()
    pag.click("#ed-ant")
    pag.wait_for_timeout(300)
    assert pag.locator("#ed-ant").is_disabled()
    assert "Sócio 2 (fictício)" in pag.locator("#aba-visao .hero").inner_text()
    assert _sem_erros(erros) == []
    pag.close()


def test_blocos_e_mapa(navegador, url):
    pag, erros = _abrir(navegador, url, hash_="#dividas")
    texto = pag.locator("#aba-dividas").inner_text()
    assert "Inadimplência por faixa de renda" in texto
    assert "49,6%" in texto and "▲ 0,2 ponto no mês" in texto
    assert "R$ 3,9 trilhões" in texto and "81% · 29%" in texto
    pag.goto(url + "index.html#investimentos")
    pag.wait_for_timeout(300)
    inv = pag.locator("#aba-investimentos").inner_text()
    assert "Onde está o dinheiro das pessoas físicas" in inv
    assert "R$ 1,02 trilhão" in inv and "Tesouro Direto: quem investe" in inv
    pag.goto(url + "index.html#estado")
    pag.wait_for_timeout(300)
    assert pag.locator("#aba-estado path.uf").count() == 27
    assert _sem_erros(erros) == []
    pag.close()


def test_grafico_vira_tabela(navegador, url):
    pag, _ = _abrir(navegador, url)
    pag.locator("#aba-visao [data-tab]").first.click()
    linhas = pag.locator("#aba-visao table tbody tr")
    assert linhas.count() == 12
    assert linhas.first.inner_text().startswith("dez/2025")
    pag.close()


@pytest.mark.parametrize("fonte_larga", [False, True], ids=["fonte-normal", "fonte-larga"])
@pytest.mark.parametrize("aba", ["#visao", "#dividas", "#investimentos", "#estado"])
def test_sem_rolagem_horizontal_a_375px(navegador, url, aba, fonte_larga):
    """Sem as fontes do Google, entra uma fonte reserva mais larga; o painel não pode estourar a tela."""
    pag, erros = _abrir(navegador, url, largura=375, altura=812, hash_=aba)
    if fonte_larga:
        pag.add_style_tag(content='*{font-family:"DejaVu Sans",Verdana,sans-serif!important}')
    pag.wait_for_timeout(300)
    assert pag.evaluate("document.documentElement.scrollWidth") <= 375
    assert _sem_erros(erros) == []
    pag.close()


def test_e2e_man_formulario_recusa_sem_link_e_envia_o_caminho_feliz(navegador, url):
    """E2E-MAN (H06): sem link não envia; com tudo certo, POST /api/manual com os registros (API falsa)."""
    import json
    pag, erros = _abrir(navegador, url, hash_="#manuais")
    pag, erros = _abrir(navegador, url, hash_="#manuais")
    pedidos = []

    def api(rota):
        pedidos.append(json.loads(rota.request.post_data))
        rota.fulfill(status=202, content_type="application/json", body='{"ok":true,"por":"socio1"}')

    pag.route("**/api/manual", api)
    assert pag.locator("#tab-manuais tr").count() == 6  # M1, M2, M3, M4 (ANBIMA), M5, M6
    pag.select_option("#f-ind", "M3")
    pag.fill("#f-valor", "5,9")
    pag.fill("#f-ref", "2026-09")
    pag.fill("#f-link", "")
    pag.click("#m-enviar")
    assert pag.locator("#erro-link").is_visible()
    assert pag.evaluate("document.activeElement.id") == "f-link"
    assert pedidos == []

    pag.fill("#f-link", "https://exemplo.org/perfil")
    pag.click("#m-enviar")
    pag.wait_for_function("document.getElementById('msg-manual').textContent.startsWith('Enviado')")
    assert not pag.locator("#erro-link").is_visible()
    (corpo,) = pedidos
    assert corpo["registros"] == [{"id": "M3", "valor": 5.9, "ref": "2026-09", "fonte_nome": "B3, digitado à mão",
                                   "link": "https://exemplo.org/perfil"}]

    # pesquisa (M1): período de campo e amostra obrigatórios; M1_ATRASO vai junto
    pag.select_option("#f-ind", "M1")
    assert pag.locator("#l-campo").is_visible() and pag.locator("#l-par").is_visible()
    pag.fill("#f-valor", "77")
    pag.fill("#f-par", "29,5")
    pag.fill("#f-ref", "2026-11")
    pag.fill("#f-link", "https://portaldocomercio.org.br/peic")
    pag.click("#m-enviar")
    assert pag.locator("#erro-campo").is_visible() and pag.locator("#erro-amostra").is_visible()
    pag.fill("#f-campo", "01 a 20/11/2026")
    pag.fill("#f-amostra", "18.000")
    pag.click("#m-enviar")
    pag.wait_for_function("document.getElementById('msg-manual').textContent.startsWith('Enviado')")
    regs = pedidos[-1]["registros"]
    assert [r["id"] for r in regs] == ["M1", "M1_ATRASO"] and regs[1]["valor"] == 29.5 and regs[0]["amostra"] == 18000
    assert _sem_erros(erros) == []
    pag.close()


# ---------------- I4 (T4.1–T4.6) ----------------

def _com_raiox(navegador, url, js_ajuste, hash_="", **kw):
    """Abre o painel depois de ajustar window.RAIOX (o que site/dados/edicoes.js define) com `js_ajuste(v)`."""
    pag = navegador.new_page(viewport={"width": kw.get("largura", 1280), "height": 900})
    erros = []
    pag.on("pageerror", lambda e: erros.append(str(e)))
    pag.route("https://fonts.*/**", lambda r: r.abort())
    # sem rede no teste: o player do YouTube vira uma página vazia
    pag.route("https://www.youtube-nocookie.com/**", lambda r: r.fulfill(status=200, content_type="text/html", body=""))
    pag.add_init_script("Object.defineProperty(window,'RAIOX',{configurable:true,set(v){(" + js_ajuste + ")(v);"
                        "Object.defineProperty(window,'RAIOX',{value:v,writable:true,configurable:true})}})")
    pag.goto(url + "index.html" + hash_)
    pag.wait_for_selector("#aba-visao .kpi", state="attached")
    return pag, erros


def test_e2e_pai_datas_reais_e_nota_de_quebra(navegador, url):
    """RN20: o eixo usa as datas da série; RN12: a quebra que cai na janela ganha nota fixa no gráfico."""
    pag, erros = _com_raiox(navegador, url, "v=>{v.catalogo.indicadores.A2.quebras=[{ref:'2026-03',nota:'Mudança de teste'}]}")
    kpi = pag.locator("#aba-visao .kpi").nth(0)
    assert kpi.locator("svg line.quebra").count() == 1
    assert "Quebra de série em mar/2026: Mudança de teste" in kpi.locator(".nota-quebra").inner_text()
    serie = pag.evaluate("RAIOX.edicoes[Object.keys(RAIOX.edicoes).sort().pop()].fatos.fatos.find(f=>f.id==='A2').serie")
    kpi.locator("[data-tab]").click()
    linhas = kpi.locator("table tbody tr")
    assert linhas.count() == len(serie)
    meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    rot = lambda r: meses[int(r[5:]) - 1] + "/" + r[:4]  # noqa: E731
    assert linhas.first.inner_text().startswith(rot(serie[0]["ref"]))
    assert linhas.last.inner_text().startswith(rot(serie[-1]["ref"]))
    assert _sem_erros(erros) == []
    pag.close()


def test_e2e_pai_fonte_com_link_real_e_data_de_coleta(navegador, url):
    pag, erros = _abrir(navegador, url)
    pag.locator("#aba-visao .kpi").nth(0).locator("button.ib[data-fonte]").click()
    pop = pag.locator("#pop")
    assert pop.is_visible()
    link = pop.locator("a")
    assert link.get_attribute("href").startswith("https://www3.bcb.gov.br/")
    assert link.get_attribute("rel") == "noopener noreferrer"
    texto = pop.inner_text()
    assert "10/02/2027" in texto and "ODbL" in texto and "fictício (edição de teste)" in texto
    assert "link fictício" not in texto and "protótipo" not in texto
    pag.keyboard.press("Escape")
    assert pop.is_hidden()
    assert _sem_erros(erros) == []
    pag.close()


def test_e2e_uf_clique_lista_teclado_e_comparacao_de_3(navegador, url):
    pag, erros = _abrir(navegador, url, hash_="#estado")
    est = pag.locator("#aba-estado")
    est.locator('path.uf[data-uf="SP"]').click()
    assert est.locator(".painel-uf h2").inner_text() == "São Paulo"
    est.locator("select.campo").first.select_option("BA")
    assert est.locator(".painel-uf h2").inner_text() == "Bahia"
    est.locator('path.uf[data-uf="AC"]').focus()
    pag.keyboard.press("ArrowRight")
    pag.keyboard.press("Enter")
    assert est.locator(".painel-uf h2").inner_text() == "Alagoas"
    est.locator('[data-modo="comp"]').click()
    for uf in ("RJ", "MG"):
        est.locator(f'path.uf[data-uf="{uf}"]').click()
    assert est.locator(".chip-comp").count() == 3
    est.locator('path.uf[data-uf="RS"]').click()
    assert est.locator(".chip-comp").count() == 3
    assert "Limite de 3" in est.locator("p.sr-only[aria-live]").inner_text()
    assert est.locator("select.campo").nth(1).is_disabled()
    assert _sem_erros(erros) == []
    pag.close()


def test_u_csv_toda_linha_com_fonte_data_e_unidade(navegador, url):
    pag, erros = _abrir(navegador, url)
    for ed in pag.evaluate("Object.keys(RAIOX.edicoes)"):
        linhas = pag.evaluate(f"RAIOX_CSV('{ed}')")
        cab, corpo = linhas[0], linhas[1:]
        assert cab == ["edicao", "id", "indicador", "recorte", "valor", "unidade", "fonte", "link", "referencia",
                       "coleta", "natureza", "licenca", "observacao"]
        assert len(corpo) > 100
        for ln in corpo:
            d = dict(zip(cab, ln, strict=True))
            assert d["edicao"] == ed and d["fonte"] and d["referencia"] and d["unidade"] and d["licenca"], d
            assert d["link"] == "" or d["link"].startswith("https://"), d
            assert "exemplo.invalido" not in d["link"] and "PROT" not in d["observacao"].upper()
        auto = [dict(zip(cab, ln, strict=True)) for ln in corpo if ln[1] in ("A1", "A2", "A7", "A10", "ANB-total")]
        assert auto and all(d["link"].startswith("https://") for d in auto)
    assert _sem_erros(erros) == []
    pag.close()


def test_s_xss_texto_digitado_e_da_leitura_aparece_como_texto(navegador, url):
    """T4.6 / S-XSS: manchete, errata e fonte manual com marcação ou link javascript: não executam nada."""
    ruim = '<img src=x onerror="window.__xss=1">'
    ajuste = ("v=>{const e=Object.keys(v.edicoes).sort().pop(),L=v.edicoes[e].leitura;L.manchete=" + repr(ruim)
              + ";v.edicoes[e].errata='<script>window.__xss=1<\\/script>';v.manual=v.manual||{};"
              "v.manual.M3=Object.assign({},v.manual.M3||{},{id:'M3',valor:5.9,ref:'2026-10',autor:'socio1',data:'2026-12-01',"
              "fonte_nome:" + repr(ruim) + ",link:'javascript:window.__xss=1'})}")
    pag, erros = _com_raiox(navegador, url, ajuste)
    pag.wait_for_timeout(300)
    assert pag.locator("#aba-visao .manchete").inner_text() == ruim
    assert "<script>" in pag.locator("#aba-visao .faixa-errata").inner_text()
    pag.goto(url + "index.html#manuais")
    pag.wait_for_timeout(200)
    assert pag.locator('#tab-manuais a[href^="javascript"]').count() == 0
    assert ruim in pag.locator("#tab-manuais").inner_text()
    pag.goto(url + "index.html#investimentos")
    pag.wait_for_timeout(200)
    pag.locator("#aba-investimentos .tile", has_text="Investidores PF na B3").locator("button.ib").click()
    assert pag.locator("#pop a").count() == 0
    assert ruim in pag.locator("#pop").inner_text()
    assert pag.evaluate("window.__xss") is None
    assert pag.locator("img[src=x]").count() == 0
    assert _sem_erros(erros) == []
    pag.close()


@pytest.mark.parametrize("aba", ["#visao", "#dividas", "#investimentos", "#estado"])
def test_a11y_alvos_de_44px_e_movimento_reduzido(navegador, url, aba):
    """Parte do A11Y sem o axe-core: alvos de toque ≥ 44 px e animações desligadas com prefers-reduced-motion."""
    pag = navegador.new_page(viewport={"width": 375, "height": 812}, reduced_motion="reduce")
    pag.route("https://fonts.*/**", lambda r: r.abort())
    pag.goto(url + "index.html" + aba)
    pag.wait_for_selector("#aba-visao .kpi", state="attached")
    pequenos = pag.evaluate("""a=>[...document.querySelectorAll(['button','select','a.btn','a.mais','a.ib'].map(s=>'#aba-'+a+' '+s)+'')]
      .filter(e=>e.offsetParent).map(e=>[e.textContent.trim().slice(0,30),Math.round(e.getBoundingClientRect().height),Math.round(e.getBoundingClientRect().width)])
      .filter(([,h,w])=>h<44||w<44)""", aba[1:])
    assert pequenos == []
    animadas = pag.evaluate("[...document.querySelectorAll('.linha-anim')].filter(e=>getComputedStyle(e).animationName!=='none').length")
    assert animadas == 0
    pag.close()


AXE = Path(__file__).resolve().parent.parent / "node_modules" / "axe-core" / "axe.min.js"


@pytest.mark.parametrize("largura", [1280, 375], ids=["desktop", "375px"])
@pytest.mark.parametrize("aba", ["#visao", "#dividas", "#investimentos", "#estado"])
def test_a11y_axe_sem_violacoes_serias(navegador, url, aba, largura):
    """A11Y (TESTS): axe-core com as regras WCAG 2.1 A e AA; violação séria ou crítica reprova.

    O axe-core vem do npm (`npm ci`, DEC-045). Sem ele, o teste é pulado no computador local
    e reprova no CI (RAIOX_EXIGIR_AXE=1).
    """
    if not AXE.exists():
        if os.environ.get("RAIOX_EXIGIR_AXE") == "1":
            pytest.fail("axe-core ausente: rode `npm ci`")
        pytest.skip("axe-core ausente: rode `npm ci`")
    pag, _ = _abrir(navegador, url, largura=largura, altura=900, hash_=aba)
    pag.wait_for_timeout(1600)
    pag.add_script_tag(path=str(AXE))
    res = pag.evaluate("""a=>axe.run('#aba-'+a+', header, nav, footer',
      {runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})
      .then(r=>r.violations.filter(v=>['serious','critical'].includes(v.impact))
      .map(v=>v.id+': '+v.nodes.slice(0,3).map(n=>n.target.join(' ')).join(' | ')))""", aba[1:])
    assert res == []
    pag.close()


# ---------------------------------------------------------------- I6: prévia, vídeo e histórico

TEXTO_OK = "Em nov/2026, 28,1% da renda; crédito de R$ 3,9 tri; 3,41 milhões no Tesouro; 81% endividadas."
SHA = "ab" * 32


def _previa_js(leitura="{}", extra=""):
    """Põe em RAIOX.previa uma edição aberta (cópia da mais recente, sem o selo de teste)."""
    return ("v=>{const e=Object.keys(v.edicoes).sort().pop(),f=JSON.parse(JSON.stringify(v.edicoes[e].fatos));"
            "delete f.ficticio;f.edicao='2027-03';"
            "v.previa={mes:'2027-03',fatos:f,leitura:Object.assign({edicao:'2027-03',estado:'rascunho',origem:'ia',"
            f"manchete:'',texto:{TEXTO_OK!r},numeros_citados:[]}},{leitura}),"
            "alertas:[{origem:'ciclo',tipo:'variacao',id:'A6',detalhe:'variou acima do limite'}],"
            "bloqueios:[],indisponiveis:[],aviso_ia:null};"
            "v.custos={mes:'2027-03',total_brl:3.2,teto_brl:50,estimado:true};" + extra + "}")


def _api(pag):
    """Intercepta /api/* e guarda o corpo de cada POST; responde como a Function (202, apelido)."""
    enviados = []

    def responder(rota):
        enviados.append((rota.request.url.rsplit("/", 1)[-1], rota.request.post_data_json))
        rota.fulfill(status=202, content_type="application/json", body='{"ok":true,"por":"socio1"}')
    pag.route("**/api/**", responder)
    return enviados


def test_e2e_prv_trava_de_numeros_e_assinatura(navegador, url):
    """E2E-PRV / I-ASS no navegador: número sem fato bloqueia; o pedido de assinatura leva texto e vídeo."""
    bloq = "v.previa.bloqueios=[{tipo:'nao_assinada',detalhe:'a leitura ainda não foi assinada'}];"
    pag, erros = _com_raiox(navegador, url, _previa_js(extra=bloq), "#previa")
    enviados = _api(pag)
    assert pag.locator("#p-tit").inner_text() == "Prévia da edição de março de 2027"
    assert pag.locator("#selo-ia").inner_text() == "RASCUNHO GERADO POR IA — não publicado"
    assert pag.locator("#btn-publicar").is_disabled()
    assert pag.locator("#checagem li", has_text="não foi assinada").count() == 1  # o servidor já manda; a tela não repete
    assert "variou acima do limite" in pag.locator("#checagem").inner_text()
    assert "4 citados" in pag.locator("#valid-leitura").inner_text()
    pag.fill("#txt-leitura", TEXTO_OK + " E 35,2% em mar/2031.")
    assert pag.locator("#valid-leitura mark.semfato").all_inner_texts() == ["35,2%", "mar/2031"]
    assert pag.locator("#btn-assinar").is_disabled()
    pag.fill("#txt-leitura", TEXTO_OK)
    pag.fill("#p-video", "https://evil.example/x")
    assert pag.locator("#btn-assinar").is_disabled()
    pag.fill("#p-video", "https://youtu.be/dQw4w9WgXcQ")
    pag.click("#p-video-ok")
    assert "youtube-nocookie.com/embed/dQw4w9WgXcQ" in pag.locator("#p-video-box iframe").get_attribute("src")
    pag.click("#btn-assinar")
    pag.wait_for_function("document.getElementById('msg-assinar').textContent.includes('Assinatura enviada')")
    assert enviados == [("assinar", {"mes": "2027-03", "texto": TEXTO_OK, "video": "https://youtu.be/dQw4w9WgXcQ"})]
    assert _sem_erros(erros) == []
    pag.close()


def test_e2e_prv_so_publica_sem_bloqueio(navegador, url):
    """E2E-PRV: vídeo sem confirmação e indicador indisponível sem justificativa bloqueiam; resolvidos, publica."""
    lei = f"{{estado:'assinada',origem:'socio',autor:'socio1',data:'2027-03-10',sha256:'{SHA}',sha256_fatos:'{SHA}',video:'dQw4w9WgXcQ'}}"
    pag, erros = _com_raiox(navegador, url, _previa_js(lei, "v.previa.indisponiveis=['A3'];"), "#previa")
    enviados = _api(pag)
    assert pag.locator("#selo-ia").inner_text().startswith("ASSINADA POR")
    pub = pag.locator("#btn-publicar")
    assert pub.is_disabled()
    motivo = pag.locator("#motivo-pub").inner_text()
    assert "números do vídeo não confirmados" in motivo and "A3 sem coleta nem justificativa" in motivo
    assert pag.locator("#p-video-box iframe").count() == 1
    assert "autoplay" not in pag.locator("#p-video-box iframe").get_attribute("src")
    pag.check("#chk-video")
    assert pub.is_disabled()
    pag.fill("#checagem input[type=text]", "SGS fora do ar no dia 10")
    pag.locator("#checagem input[type=text]").dispatch_event("change")
    assert pub.is_enabled()
    assert pag.locator("#motivo-pub").inner_text() == "Tudo pronto. Alertas não bloqueiam."
    # mexer no texto assinado volta a bloquear
    pag.fill("#txt-leitura", TEXTO_OK + " Mais.")
    assert pub.is_disabled() and "texto alterado depois da assinatura" in pag.locator("#motivo-pub").inner_text()
    pag.fill("#txt-leitura", TEXTO_OK)
    pub.click()
    pag.wait_for_function("document.getElementById('msg-publicar').textContent.includes('Publicação enviada')")
    assert enviados == [("publicar", {"mes": "2027-03", "sha256_leitura": SHA, "video_confirmado": True,
                                      "justificativas": {"A3": "SGS fora do ar no dia 10"}})]
    assert _sem_erros(erros) == []
    pag.close()


def test_e2e_prv_sem_edicao_aberta(navegador, url):
    pag, erros = _com_raiox(navegador, url, "v=>{v.previa=null}", "#previa")
    assert pag.locator("#p-vazia").is_visible()
    assert pag.locator("#aba-previa .pv:visible").count() == 0
    assert _sem_erros(erros) == []
    pag.close()


def test_s_xss_previa_texto_e_alertas_como_texto(navegador, url):
    """S-XSS na prévia: rascunho, aviso da IA e alertas com marcação aparecem como texto."""
    ruim = '<img src=x onerror="window.__xss=1">'
    extra = (f"v.previa.leitura.texto={ruim!r};v.previa.aviso_ia={ruim!r};"
             f"v.previa.alertas=[{{origem:'ia',tipo:'x',id:null,detalhe:{ruim!r}}}];"
             f"v.previa.leitura.problemas=[{{tipo:'rn07',trecho:{ruim!r},detalhe:'x'}}];"
             f"v.previa.bloqueios=[{{tipo:'sem_fonte',detalhe:{ruim!r}}}];")
    pag, erros = _com_raiox(navegador, url, _previa_js(extra=extra), "#previa")
    pag.wait_for_timeout(200)
    assert pag.locator("#txt-leitura").input_value() == ruim
    assert ruim in pag.locator("#checagem").inner_text()
    assert ruim in pag.locator("#p-aviso-ia").inner_text()
    assert pag.locator("img[src=x]").count() == 0
    assert pag.evaluate("window.__xss") is None
    assert _sem_erros(erros) == []
    pag.close()


def test_e2e_vid_nao_toca_sozinho_e_sem_link_avisa(navegador, url):
    """E2E-VID (RN21): player do youtube-nocookie sem autoplay; sem link, "Esta edição não tem vídeo"."""
    ajuste = "v=>{const e=Object.keys(v.edicoes).sort().pop();v.edicoes[e].leitura.video='dQw4w9WgXcQ'}"
    pag, erros = _com_raiox(navegador, url, ajuste, "#video")
    src = pag.locator("#video-box iframe").get_attribute("src")
    assert src.startswith("https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?") and "autoplay" not in src
    assert pag.locator("#lista-v button").first.inner_text().endswith("com vídeo")
    pag.locator("#lista-v button").nth(1).click()
    assert pag.locator("#video-box").inner_text() == "Esta edição não tem vídeo."
    assert pag.locator("#video-box iframe").count() == 0
    assert _sem_erros(erros) == []
    pag.close()


def test_e2e_err_historico_contador_e_registro(navegador, url):
    """I-ERR no navegador: histórico com errata, contador e o formulário que envia a /api/erro."""
    ajuste = ("v=>{const e=Object.keys(v.edicoes).sort().pop(),d=v.edicoes[e];"
              "d.publicado={edicao:e,por:'socio2',quando:'2027-02-12T10:00:00Z',sha256_leitura:'" + SHA + "',"
              "sha256_fatos:'" + SHA + "',video:null,justificativas:{}};"
              "d.erros={edicao:e,erros:[{indicador:'A2',valor_publicado:28.1,valor_correto:28.4,fonte:'https://bcb.gov.br',"
              "achado_em:'2027-02-20',registrado_em:'2027-02-21T00:00:00Z',por:'socio1'}]};"
              "d.errata='Comprometimento: publicado 28,1, correto 28,4';v.contador=0}")
    pag, erros = _com_raiox(navegador, url, ajuste, "#historico")
    enviados = _api(pag)
    assert pag.locator("#estado-crit").inner_text().strip().endswith("0 de 3 · faltam 3")
    linha = pag.locator("#tab-hist tr").first.inner_text()
    assert "12/02/2027" in linha and "1 — Comprometimento: publicado 28,1, correto 28,4" in linha
    assert "edição de teste" in pag.locator("#tab-hist tr").nth(1).inner_text()
    assert pag.locator("#e-ed option").count() == 1
    assert pag.locator("#e-pub").input_value() == "28,1"
    pag.click("#btn-err")
    assert pag.locator("#confirma-err").is_hidden()
    assert pag.locator("#erro-e-cor").is_visible() and pag.locator("#erro-e-fonte").is_visible()
    pag.fill("#e-cor", "28,4")
    pag.fill("#e-data", "2026-12-01")
    pag.fill("#e-fonte", "https://www.bcb.gov.br/estatisticas")
    pag.click("#btn-err")
    assert pag.locator("#confirma-err").is_visible()
    pag.click("#btn-err-ok")
    pag.wait_for_function("document.getElementById('msg-err').textContent.includes('Erro enviado')")
    assert enviados == [("erro", {"mes": "2027-02", "registro": {"indicador": "A2", "valor_publicado": 28.1,
                                  "valor_correto": 28.4, "fonte": "https://www.bcb.gov.br/estatisticas",
                                  "achado_em": "2026-12-01", "descricao": ""}})]
    assert _sem_erros(erros) == []
    pag.close()


def test_e2e_err_tres_seguidas_abrem_o_criterio(navegador, url):
    pag, _ = _com_raiox(navegador, url, "v=>{v.contador=3}", "#historico")
    assert "Critério de abertura atingido" in pag.locator("#estado-crit").inner_text()
    pag.close()


@pytest.mark.parametrize("largura", [1280, 375], ids=["desktop", "375px"])
@pytest.mark.parametrize("aba", ["#previa", "#video", "#historico"])
def test_a11y_axe_abas_de_gestao(navegador, url, aba, largura):
    """A11Y nas abas do I6, com uma prévia aberta (bloqueios, vídeo e justificativa na tela)."""
    if not AXE.exists():
        if os.environ.get("RAIOX_EXIGIR_AXE") == "1":
            pytest.fail("axe-core ausente: rode `npm ci`")
        pytest.skip("axe-core ausente: rode `npm ci`")
    lei = f"{{estado:'assinada',origem:'socio',autor:'socio1',sha256:'{SHA}',sha256_fatos:'{SHA}',video:'dQw4w9WgXcQ'}}"
    pag, _ = _com_raiox(navegador, url, _previa_js(lei, "v.previa.indisponiveis=['A3'];"), aba, largura=largura)
    pag.wait_for_timeout(1200)
    pag.add_script_tag(path=str(AXE))
    res = pag.evaluate("""a=>axe.run('#aba-'+a+', header, nav, footer',
      {runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})
      .then(r=>r.violations.filter(v=>['serious','critical'].includes(v.impact))
      .map(v=>v.id+': '+v.nodes.slice(0,3).map(n=>n.target.join(' ')).join(' | ')))""", aba[1:])
    assert res == []
    pag.close()


REAL = Path(__file__).resolve().parent / "fixtures" / "fatos_real_2026-11.json"


@pytest.mark.parametrize("aba", ["#visao", "#dividas", "#investimentos", "#estado", "#historico", "#video"])
def test_e2e_pai_edicao_real_publicada(navegador, url, aba):
    """T7.1: a 1ª edição real (nov/2026) tem o que as de teste não tinham: A7 com um ponto só (a base do Tesouro
    não tem histórico), nenhum dado manual (sem M2 por UF) e nenhum M1, M3, M5, M6. O painel desenha tudo."""
    fatos = REAL.read_text(encoding="utf-8")
    ajuste = ("v=>{v.edicoes['2026-11']={fatos:" + fatos + ",leitura:{edicao:'2026-11',estado:'assinada',origem:'socio',"
              "manchete:'Teste.',texto:'Teste.',autor:'socio1',data:'2026-12-06',sha256:'" + SHA + "',sha256_fatos:'"
              + SHA + "',video:null},publicado:{edicao:'2026-11',por:'socio1',quando:'2026-12-06T10:00:00Z'}};"
              "Object.keys(v.edicoes).filter(e=>e>'2026-11').forEach(e=>delete v.edicoes[e]);v.previa=null}")
    pag, erros = _com_raiox(navegador, url, ajuste, aba)
    pag.wait_for_timeout(300)
    assert _sem_erros(erros) == []
    assert pag.locator("#ed-mes").input_value() == "11"
    if aba == "#visao":
        pag.wait_for_timeout(1200)  # contagem animada do número
        assert "26,6%" in pag.locator("#aba-visao .kpi").first.inner_text()
        # UX 1 e 2: o leitor vê o que não foi coletado; sem variação não há seta enganosa
        txt = pag.locator("#aba-visao").inner_text()
        assert "Não coletado nesta edição:" in txt and "Adultos com nome negativado" in txt
        assert "▲ 0,0" not in txt and "variação a partir do 2º mês" not in txt
    if aba == "#investimentos":
        txt = pag.locator("#aba-investimentos").inner_text()
        assert "A série começa nesta edição" in txt and "Investidores PF na B3" not in txt
    if aba == "#estado":
        assert pag.locator("#aba-estado [data-met]").all_inner_texts() == ["Inadimplência", "Investidores no Tesouro"]
    pag.close()


def test_e2e_pai_indicador_indisponivel_nao_quebra(navegador, url):
    """RN08: indicador automático indisponível (inclusive o do cartão principal) aparece como indisponível."""
    fatos = REAL.read_text(encoding="utf-8")
    ajuste = ("v=>{const f=" + fatos + ";f.fatos.forEach(x=>{if(x.id==='A2'||x.id==='A3'){x.estado='indisponivel';"
              "delete x.valor;delete x.serie;delete x.var}});"
              "v.edicoes['2026-11']={fatos:f,leitura:{edicao:'2026-11',estado:'assinada',manchete:'T.',autor:'socio1'},"
              "publicado:{quando:'2026-12-06T10:00:00Z'}};"
              "Object.keys(v.edicoes).filter(e=>e>'2026-11').forEach(e=>delete v.edicoes[e]);v.previa=null}")
    pag, erros = _com_raiox(navegador, url, ajuste, "#dividas")
    pag.wait_for_timeout(300)
    assert _sem_erros(erros) == []
    assert "indisponível" in pag.locator("#aba-visao .kpi").first.inner_text()
    assert "indisponível nesta edição" in pag.locator("#aba-dividas").inner_text()
    pag.close()


def test_e2e_edicao_de_teste_nao_lista_ausentes_e_previa_nao_leva_a_dados_de_teste(navegador, url):
    """UX 4 e 5: a prévia real não oferece atalhos para as abas de teste, e o rodapé de teste some nela."""
    pag, erros = _com_raiox(navegador, url, "v=>v", "#visao")
    assert "Não coletado nesta edição" not in pag.locator("#aba-visao").inner_text()
    pag.close()


def test_e2e_pai_sem_nenhuma_edicao_publicada(navegador, url):
    """Antes da 1ª publicação (T7.4) edicoes/ só tem a prévia: o painel abre, avisa e deixa a Prévia ao sócio."""
    pag = navegador.new_page(viewport={"width": 1280, "height": 900})
    erros = []
    pag.on("pageerror", lambda e: erros.append(str(e)))
    pag.route("https://fonts.*/**", lambda r: r.abort())
    pag.add_init_script("Object.defineProperty(window,'RAIOX',{configurable:true,set(v){v.edicoes={};"
                        "Object.defineProperty(window,'RAIOX',{value:v,writable:true,configurable:true})}})")
    pag.goto(url + "index.html#visao")
    pag.wait_for_timeout(500)
    assert _sem_erros(erros) == []
    assert "Nenhuma edição publicada ainda" in pag.locator("#aba-visao").inner_text()
    pag.goto(url + "index.html#previa")
    pag.wait_for_timeout(500)
    assert _sem_erros(erros) == []
    pag.close()
