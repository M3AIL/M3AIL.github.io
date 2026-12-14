"""Capture static site pages with Chromium. Usage: visual.py ROOT OUTPUT [BASELINE]"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops

root, output = map(Path, sys.argv[1:3])
output.mkdir(parents=True, exist_ok=True)
differences = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    page = browser.new_page()
    page.route('http**/*', lambda route: route.abort())
    page.add_init_script('window.setInterval = () => 0')
    for width in [390, 1440]:
        page.set_viewport_size(dict(width=width, height=900))
        for file in sorted([*root.glob('*.html'), *root.glob('news/*.html')]):
            page.goto(file.resolve().as_uri())
            page.evaluate('document.fonts.ready')
            dest = output / f'{width}-{file.stem}.png'
            page.screenshot(path=str(dest), full_page=True, animations='disabled')
            if len(sys.argv) > 3:
                old = Image.open(Path(sys.argv[3])/dest.name).convert('RGB')
                new = Image.open(dest).convert('RGB')
                if old.size != new.size or ImageChops.difference(old, new).getbbox():
                    differences.append(dest.name)
                    print(dest.name, old.size, new.size, ImageChops.difference(old,new).getbbox())
if differences:
    sys.exit(f"{len(differences)} different screenshots")
