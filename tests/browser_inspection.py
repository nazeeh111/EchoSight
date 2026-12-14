"""Exercise a regenerated published explorer in offline Chrome, with and without JS."""
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright


def check(browser, page_url, width, javascript=True):
    page = browser.new_page(viewport={"width": width, "height": 900}, offline=True,
                            java_script_enabled=javascript, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(page_url)
    expect(page.get_by_role("heading", name="Which pixels persist?")).to_be_visible()
    expect(page.locator(".support-counts tbody tr")).to_have_count(5)
    expect(page.locator(".support-counts tbody tr").nth(2)).to_contain_text("645")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    link = page.get_by_role("link", name="Inspect this pixel")
    if javascript:
        link.focus()
        page.keyboard.press("Enter")
        expect(page.locator("#pixel-row")).to_have_value("35")
        expect(page.locator("#pixel-column")).to_have_value("39")
        expect(page.locator("#exact-bin")).to_have_value("906")
        expect(page.locator("#axial")).to_be_focused()
        expect(page.locator("#threshold-table")).to_be_visible()
        expect(page.locator("#profile-summary")).to_contain_text("1 of 5 rules have no crossing")
        page.keyboard.press("ArrowRight")
        expect(page.locator("#pixel-column")).to_have_value("40")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    else:
        expect(link).to_be_hidden()
        expect(page.locator("#projections img")).to_have_count(2)
        assert page.locator("#projections img").evaluate_all("imgs => imgs.every(i => i.naturalWidth === 55)")
    assert not errors, errors
    page.close()
    print(f"Threshold comparison checked at {width}px, JavaScript {javascript}")


if __name__ == "__main__":
    url = Path(sys.argv[1]).resolve().as_uri()
    with sync_playwright() as playwright:
        chrome = playwright.chromium.launch(channel="chrome")
        try:
            for viewport in (320, 768, 1280):
                check(chrome, url, viewport)
            check(chrome, url, 320, javascript=False)
        finally:
            chrome.close()
