"""Check static pages, local links, images, fonts and anchors using Python 3."""
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parents[1]
links = []
ids = {}
errors = set()


class Page(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.file = file
        ids[file] = set()

    def handle_starttag(self, tag, attributes):
        for key, value in attributes:
            if key == 'id':
                ids[self.file].add(value)
            if key in ('href', 'src', 'poster'):
                links.append((self.file, value or ''))
            if key == 'srcset':
                for item in value.split(','):
                    links.append((self.file, item.strip().split(' ')[0]))


for folder in (root, root / 'news', root / 'images'):
    for file in folder.glob('*.html'):
        Page(file).feed(file.read_text(encoding='utf-8'))

for route in (root / 'scripts/routes.txt').read_text().splitlines():
    if root / route not in ids:
        errors.add('Missing page: ' + route)

for folder in (root / 'css', root / 'font-awesome/css'):
    for file in folder.glob('*.css'):
        css = re.sub(r'/\*.*?\*/', '', file.read_text(), flags=re.S)
        for value in re.findall(r'url\(([^)]+)\)', css):
            links.append((file, value.strip().strip("'\"")))

checked = 0
for file, value in links:
    url = urlsplit(value)
    if url.scheme or url.netloc:
        continue
    checked += 1
    base = root if url.path.startswith('/') else file.parent
    target = (base / unquote(url.path).lstrip('/')).resolve() if url.path else file
    if target.is_dir():
        target /= 'index.html'
    missing_anchor = url.fragment and target in ids and unquote(url.fragment) not in ids[target]
    if not value or root not in target.parents or not target.is_file() or missing_anchor:
        errors.add(f'{file.relative_to(root)} → {value}')

if errors:
    raise SystemExit('\n'.join(sorted(errors)))
print(f'Checked {len(ids)} HTML files and {checked} local references.')
