# Browser tests with Playwright. Run from the project folder with: pytest
# First-time setup: pip install playwright  then  playwright install chromium
# The same file is on both branches: the XSS tests FAIL on insecure (the attack works)
# and PASS on secure (the attack is blocked).
import os
import sys
import threading
import pytest
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as clinic

XSS = '<script>alert("XSS")</script>'


@pytest.fixture(scope="module")
def base_url(tmp_path_factory):
    clinic.DB = str(tmp_path_factory.mktemp("db") / "test.db")
    clinic.init_db()
    server = make_server("127.0.0.1", 0, clinic.app)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture
def page(base_url):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("BROWSER_PATH"))
        pg = browser.new_page(base_url=base_url)
        pg.dialogs = []   # records any alert() pop-ups (proof that injected script ran)
        pg.on("dialog", lambda d: (pg.dialogs.append(d.message), d.dismiss()))
        yield pg
        browser.close()


def register_and_login(page, username, password="password123"):
    page.goto("/register")
    page.fill("input[name=username]", username)
    page.fill("input[name=password]", password)
    page.click("button")
    login(page, username, password)


def login(page, username, password):
    page.goto("/login")
    page.fill("input[name=username]", username)
    page.fill("input[name=password]", password)
    page.click("button")


def test_b01_register_search_and_book(page):
    register_and_login(page, "patient1")
    page.fill("input[name=q]", "GP")
    page.click("text=Search")
    assert "Dr Mary Byrne" in page.content()
    page.fill("input[name=reason]", "Check-up")
    page.click("form[action='/book'] button")
    assert "Dr Mary Byrne" in page.content()      # now on My appointments


def test_b02_reflected_xss_does_not_run(page):
    register_and_login(page, "patient2")
    page.goto("/?q=" + XSS)
    page.wait_for_timeout(500)
    assert page.dialogs == []


def test_b03_stored_xss_does_not_run_for_admin(page):
    register_and_login(page, "patient3")
    page.fill("input[name=reason] >> nth=0", XSS)
    page.click("form[action='/book'] button >> nth=0")
    login(page, "admin", "admin123")
    page.goto("/admin")
    page.wait_for_timeout(500)
    assert page.dialogs == []


def test_b04_dom_xss_does_not_run(page):
    register_and_login(page, "patient4")
    page.goto('/appointments#<img src=x onerror=alert("XSS")>')
    page.wait_for_timeout(500)
    assert page.dialogs == []
