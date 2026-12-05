"""E2E-PAI (parte do I0): o painel em site/ abre lendo os dados gerados de edicoes/.

Desktop e 375 px. O A11Y com axe-core e o restante do E2E-PAI entram no I4 (T4.1, T4.2).
"""

import functools
import http.server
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
