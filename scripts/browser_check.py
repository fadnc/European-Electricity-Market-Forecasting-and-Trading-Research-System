"""Optional local Edge acceptance check against the replay dashboard."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as client:
    browser = client.chromium.launch(channel="msedge", headless=True)
    p = browser.new_page(viewport={"width": 1480, "height": 1000})
    p.set_default_timeout(45000)
    p.goto(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8523")
    for i, title in enumerate(
        [
            "Market overview",
            "Fundamentals",
            "Price forecasts",
            "Probability",
            "Event risk",
            "Flexible load",
            "Research lab",
            "Research assistant",
        ]
    ):
        if i:
            p.get_by_text(title, exact=True).first.click()
        p.get_by_role("heading", name=title, exact=True).first.wait_for()
        p.wait_for_timeout(1400)
        if i == 5:
            inp = p.get_by_label("MWh / day", exact=True)
            inp.fill("7")
            inp.press("Enter")
            p.get_by_text("All six schedules meet 7", exact=False).wait_for()
        if i == 7:
            inp = p.get_by_placeholder("Ask about the frozen study")
            inp.fill("What was the frozen price champion?")
            inp.press("Enter")
            p.get_by_text("Frozen price champion retained", exact=False).wait_for()
        if i < 6:
            p.locator(".js-plotly-plot .main-svg").first.wait_for()
        p.wait_for_timeout(1700)
        err = p.locator('[data-testid="stException"]')
        assert not err.count(), err.all_inner_texts()
        if i in (0, 3, 5, 7):
            Path("docs/images").mkdir(parents=True, exist_ok=True)
            p.screenshot(path=f"docs/images/page{i + 1}.png")
        print(title, "OK", flush=True)
    browser.close()
