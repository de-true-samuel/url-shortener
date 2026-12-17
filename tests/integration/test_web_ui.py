"""Integration tests for plain HTML + vanilla JS web page at GET / (T-13, FR-9)."""

from pathlib import Path

from fastapi.testclient import TestClient

STATIC_INDEX = (
    Path(__file__).resolve().parents[2] / "src" / "url_shortener" / "static" / "index.html"
)


def test_web_ui_page_loads_with_form_controls_and_portfolio_notice(client: TestClient) -> None:
    """T-13 / FR-9 AC-9.1: GET / serves clean HTML form, /docs link, and demo notice."""
    resp = client.get("/")

    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")

    html = resp.text
    assert 'id="shorten-form"' in html
    assert 'id="target-url"' in html
    assert 'id="custom-alias"' in html
    assert 'type="datetime-local"' in html
    assert 'id="expires-at"' in html
    assert 'id="submit-btn"' in html
    assert 'id="result-panel"' in html
    assert 'id="short-link"' in html
    assert 'id="copy-btn"' in html
    assert 'id="error-panel"' in html
    assert 'href="/docs"' in html
    assert "portfolio demo" in html.lower()


def test_web_ui_uses_safe_vanilla_js_without_frameworks_or_unsafe_dom() -> None:
    """T-13 / FR-9 AC-9.2, AC-9.3, AC-9.4: Zero frameworks, zero unsafe DOM injection."""
    assert STATIC_INDEX.is_file()
    content = STATIC_INDEX.read_text(encoding="utf-8")

    # Never use the banned unsafe DOM property anywhere in index.html.
    banned_dom_prop = "inner" + "HTML"
    assert banned_dom_prop not in content

    # Zero external JS frameworks or CDNs.
    lower = content.lower()
    for forbidden_vendor in ("react", "vue", "svelte", "unpkg", "jsdelivr", "cdnjs"):
        assert forbidden_vendor not in lower

    # Verify required vanilla JS safety & contract behaviors.
    assert ".textContent" in content
    assert ".toISOString()" in content
    assert "navigator.clipboard" in content
    assert "/api/links" in content
    assert ".disabled = true" in content
