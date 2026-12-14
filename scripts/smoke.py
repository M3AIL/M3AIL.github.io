"""Run local navigation and carousel checks on the static site."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
errors = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page(viewport={"width": 390, "height": 900})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("requestfailed", lambda req: errors.append((req.url, req.failure)))
    pages = sorted([*root.glob("*.html"), *root.glob("news/*.html")])
    for path in pages:
        page.goto(path.as_uri())
        assert page.locator("nav li.active").count() == 1, path
        assert page.evaluate("Array.from(document.images).every(img => img.naturalWidth > 0)"), path
        page.locator(".navbar-toggle").click()
        page.wait_for_selector("#site-menu.in", timeout=2000)
        assert page.locator("#site-menu a:visible").count() == 6, path
    for width in (320, 390, 768, 1024, 1440):
        page.goto("about:blank")
        page.set_viewport_size({"width": width, "height": 900})
        page.goto((root / "index.html").as_uri())
        assert page.evaluate("Array.from(document.images).every(img => img.naturalWidth > 0)")
        slides = page.locator(".image-item")
        dots = page.locator(".pagination-dots .dot")
        assert dots.count() == slides.count() > 0
        for i in range(slides.count()):
            dots.nth(i).click()
            page.wait_for_timeout(560)
            assert dots.nth(i).evaluate("el => el.classList.contains('active')")
            frame = page.locator(".slider-container").bounding_box()
            slide = slides.nth(i)
            box = slide.bounding_box()
            assert abs(frame["x"] + frame["width"]/2 - box["x"] - box["width"]/2) < 2
            x = frame["x"] + frame["width"]/2
            y = frame["y"] + frame["height"]
            for dx, dy in [(0, 4), (66, 26), (-66, 26), (0, 49)]:
                page.mouse.click(x+dx, y-dy)
            assert len(page.context.pages) == 1
            with page.expect_popup(timeout=2500) as popup:
                slide.click()
            tab = popup.value
            tab.wait_for_load_state()
            assert tab.url == (root / slide.get_attribute("href")).as_uri()
            tab.close()
    page.reload()
    for i in [*range(1, dots.count()), 0]:
        page.wait_for_selector(f'.dot.active[data-index="{i}"]', timeout=3500)
    assert not errors, errors
    print(f"{len(pages)} pages, menu, images, slide controls, links and autoplay passed.")
