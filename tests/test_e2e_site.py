"""E2E-PAI, E2E-UF, U-CSV, S-XSS e parte do A11Y: o painel em site/ lendo os dados gerados de edicoes/.

Desktop e 375 px. I0 (T0.3) e I4 (T4.1–T4.6). A11Y com axe-core desde a DEC-045.
"""

import functools
import http.server
import os
import threading
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api")

SITE = Path(__file__).resolve().parent.parent / "site"
pytestmark = pytest.mark.e2e


class _Silencioso(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def url():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Silencioso, directory=str(SITE)))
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
              + ";L.errata='<script>window.__xss=1<\\/script>';v.manual=v.manual||{};"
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
