"""Capture the fictional Streamlit sample at a supplied local URL."""

import argparse
import csv
from pathlib import Path

from playwright.sync_api import Locator, Page, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "docs/img"
SIZE = {"width": 1600, "height": 1000}


def wait_dashboard(page: Page) -> None:
    """Wait for real sample values and the rendered Plotly bars."""
    expect(page.get_by_test_id("stMetricValue").nth(2)).to_have_text("$355,660.00", timeout=30_000)
    page.get_by_test_id("stDownloadButton").wait_for()
    page.locator(".waterfalllayer .point > path").last.wait_for()
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(500)


def tab(page: Page, name: str) -> Locator:
    return page.get_by_test_id("stTab").filter(has_text=name)


def wait_trends(page: Page) -> None:
    page.locator(".barlayer .point > path").last.wait_for()
    page.locator(".scatterlayer .js-line").last.wait_for()


def editor_grid(page: Page) -> Locator:
    """Scope the canvas to Adjustments since inactive tabs also contain grids."""
    grid = page.get_by_test_id("stTabPanel").nth(1).locator(".dvn-scroller")
    grid.wait_for()
    return grid


def settlement_offset(grid: Locator) -> tuple[int, int]:
    """Put the settlement in the fourth visible row beneath the column headings."""
    with (ROOT / "data/sample/adjustments.csv").open(newline="", encoding="utf-8") as file:
        index = next(i for i, row in enumerate(csv.DictReader(file))
                     if row["name"] == "Legal settlement")
    # Streamlit uses the same 2.1875 rem height for headers and body rows.
    height = grid.evaluate("() => Math.round(2.1875 * parseFloat(getComputedStyle(document.documentElement).fontSize))")
    return (index - 3) * height, round(4.5 * height)


def capture(page: Page, url: str) -> None:
    """Show headline earnings, the settlement evidence, trends and review flags."""
    IMAGES.mkdir(parents=True, exist_ok=True)
    page.goto(url, wait_until="domcontentloaded")
    wait_dashboard(page)
    main = page.get_by_test_id("stMain")

    def save(name: str) -> None:
        page.mouse.move(0, 0)
        main.evaluate("el => el.scrollTop = 0")
        page.wait_for_timeout(500)
        path = IMAGES / f"{name}.png"
        page.screenshot(path=path, animations="disabled")
        print(path)

    save("dashboard")
    # Give the rationale and evidence columns the full width of the window.
    page.get_by_test_id("stSidebarContent").hover()
    page.get_by_role("button", name="Collapse sidebar").click()
    page.wait_for_timeout(650)
    tab(page, "Adjustments").click()
    grid = editor_grid(page)
    top, _ = settlement_offset(grid)
    grid.evaluate("(el, top) => el.scrollTop = top", top)
    save("detail")

    tab(page, "Revenue & margins").click()
    wait_trends(page)
    save("charts")

    tab(page, "Flags").click()
    page.get_by_text("Related-party dealings require market evidence.").wait_for()
    save("flags")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", help="Running app URL")
    parser.add_argument("--url", dest="app_url", help="Alternative to the positional URL")
    args = parser.parse_args()
    with sync_playwright() as api:
        browser = api.chromium.launch()
        try:
            page = browser.new_page(viewport=SIZE, device_scale_factor=1)
            capture(page, args.app_url or args.url or "http://127.0.0.1:8501")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
