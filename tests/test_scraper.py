"""Tests du scraper sur un petit site local : aucun appel réseau externe ni LLM."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import fitz
import pytest

from src.bronze import ai_scraper, robots

PAGE = "<html><body><main><p>{}</p></main></body></html>"


class Site(BaseHTTPRequestHandler):
    robots_status = 200
    hits = []

    def do_GET(self):
        Site.hits.append(self.path)
        status, body = 200, PAGE.format(f"contenu de {self.path} " * 40)
        if self.path == "/robots.txt":
            status = Site.robots_status
            body = "User-agent: *\nDisallow: /prive\nDisallow: /*.pdf$\nCrawl-delay: 2\n"
        elif self.path.startswith("/absente"):
            status = 404
        elif self.path == "/hub":
            body = (
                '<main><a href="/guide/a">a</a><a href="/guide/a">encore a</a>'
                '<a href="/prive/guide/b">b</a><a href="/recherche?q=guide">r</a></main>'
                '<footer><a href="/guide/pied-de-page">c</a></footer>'
            )
        elif self.path == "/index":
            body = "<main>" + '<a href="/x">Un long titre de document</a> ' * 40 + "</main>"
        elif self.path == "/certificat-en-pied":
            body = PAGE.format("le vrai contenu " * 60) + '<footer><a href="/c/doc.pdf?x=1">c</a></footer>'
        elif self.path == "/riche":
            body = PAGE.format("texte complet " * 300 + '<a href="/guide/etude.pdf?x=1">pdf</a>')
        self.send_response(status)
        self.send_header("Content-Type", "text/plain" if "robots" in self.path else "text/html")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


@pytest.fixture
def site():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    robots._CACHE.clear()
    Site.robots_status, Site.hits = 200, []
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture
def browser(monkeypatch):
    monkeypatch.setattr(
        ai_scraper, "_process_raw_content_with_llm",
        lambda text, url: {"raw_text": text, "title": url, "language": "fr"},
    )
    monkeypatch.setattr(ai_scraper.time, "sleep", lambda seconds: None)
    kit = ai_scraper.InteractiveBrowserToolkit()
    kit.start_browser()
    yield kit
    kit.stop_browser()


def test_rules_wildcards_and_delay(site):
    assert robots.is_allowed(f"{site}/guide")
    assert not robots.is_allowed(f"{site}/prive/x")
    assert not robots.is_allowed(f"{site}/doc/norme.pdf")
    assert robots.crawl_delay(site) == 2
    assert Site.hits == ["/robots.txt"]


@pytest.mark.parametrize("status, allowed", [(404, True), (503, False)])
def test_missing_or_broken_robots(site, status, allowed):
    Site.robots_status = status
    assert robots.is_allowed(f"{site}/prive/x") is allowed


def test_unreachable_site_is_denied():
    robots._CACHE.clear()
    assert not robots.is_allowed("http://127.0.0.1:9/x")


def test_browser_never_requests_a_disallowed_page(site, browser):
    browser.smart_scrape(f"{site}/prive/x")
    assert "/prive/x" not in Site.hits


def test_harvest_drops_disallowed_links(site, browser):
    links, _ = browser._harvest_one_page(f"{site}/hub", site.split("//")[1], set(), 10)
    # no private page, duplicate, search page or footer link
    assert [link for _, link in links] == [f"{site}/guide/a"]


def test_failed_page_does_not_keep_previous_text(site, browser):
    assert "contenu de /a" in browser.smart_scrape(f"{site}/a")["raw_text"]
    assert browser.smart_scrape("http://127.0.0.1:9/b.pdf") is None
    assert "contenu de /a" not in json.loads(browser.get_webpage_text())["text"]


@pytest.mark.parametrize("path", ["/absente", "/absente.pdf"])
def test_http_error_is_not_stored(site, browser, path):
    assert browser.smart_scrape(site + path) == "UNREACHABLE"


def test_llm_failure_keeps_text_with_real_metadata(monkeypatch):
    monkeypatch.setattr(
        ai_scraper.LLM_CORE, "generate_structured_json", lambda *a, **k: {"error": "402"}
    )
    text = "[PAGE 1]\nConcrete works guide\n" + "The concrete must be cured properly. " * 30
    result = ai_scraper._process_raw_content_with_llm(text, "https://example.org/a")
    assert result["title"] == "Concrete works guide"
    assert result["language"] == "en"
    assert result["raw_text"] == text
    assert "error" not in result


def test_index_page_is_not_a_document(site, browser):
    assert browser.smart_scrape(f"{site}/index") == "NOT_A_DOCUMENT"


def test_footer_pdf_does_not_replace_page_text(site, browser):
    result = browser.smart_scrape(f"{site}/certificat-en-pied")
    assert "le vrai contenu" in result["raw_text"]
    assert not any("doc.pdf" in hit for hit in Site.hits)


@pytest.mark.parametrize("path, useful", [
    ("/header/aideContextuelle.html", False),
    ("/publications/.quickSearch_keywords", False),
    ("/footer/mentions-legales.html", False),
    ("/guide/recherche-de-fuites-sur-toiture", True),
    ("/publications/guide-coffrage.pdf", True),
    ("/uploads/2026/Plan-strategique-2030.pdf", False),
])
def test_utility_pages_are_discarded(path, useful):
    assert (ai_scraper.score_url("https://example.org" + path) >= 0) is useful


@pytest.mark.parametrize("path, mode", [
    ("/centre-de-ressources/", "HUB"),
    ("/vie-pratique/beton-arme-guide-complet-46519", "DIRECT"),
])
def test_article_is_not_an_index(monkeypatch, path, mode):
    monkeypatch.setattr(ai_scraper.CURRENT_DOMAIN, "scraper_hub_domains", ["example.org"])
    assert ai_scraper.classify_url_mode("https://example.org" + path) == mode


def test_full_page_is_kept_and_its_pdf_queued_separately(site, browser):
    result = browser.smart_scrape(f"{site}/riche")
    assert "texte complet" in result["raw_text"]
    assert result["linked_pdf"] == f"{site}/guide/etude.pdf?x=1"
    assert "/guide/etude.pdf?x=1" not in Site.hits


def test_long_pdf_is_read_to_the_last_page(browser, tmp_path):
    path = tmp_path / "guide.pdf"
    with fitz.open() as pdf:
        for number in range(1, 61):
            page = pdf.new_page()
            page.insert_textbox(page.rect, f"Page {number} " + "texte du guide " * 250, fontsize=8)
        pdf.save(path)
    browser.downloaded_files.append(str(path))
    data = json.loads(browser.read_downloaded_pdf())
    assert len(data["text"]) > 150_000
    assert "[PAGE 60]" in data["text"]
