"""Check the static site: every page parses, every local link and image exists, and the sitemap is valid."""
import sys, pathlib, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urlparse, unquote

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://masmatixinnovations.co.uk/"

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.refs = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for key in ("href", "src"):
            if a.get(key) and not (tag == "link" and a.get("rel") in ("preconnect", "canonical")):
                self.refs.append(a[key])

def local_target(page, ref):
    u = urlparse(ref)
    if u.scheme in ("http", "https", "mailto", "tel", "data", "javascript") or ref.startswith("#"):
        return None
    path = unquote(u.path)
    if not path:
        return None
    t = (ROOT / path.lstrip("/")) if path.startswith("/") else (page.parent / path)
    return t / "index.html" if path.endswith("/") or t.is_dir() else t

errors = []
pages = sorted(p for p in ROOT.rglob("*.html") if ".git" not in p.parts)
for page in pages:
    p = Links(); p.feed(page.read_text(encoding="utf-8"))
    for ref in p.refs:
        t = local_target(page, ref)
        if t is not None and not t.resolve().exists():
            errors.append(f"{page.relative_to(ROOT)}: missing {ref}")

ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
for loc in ET.parse(ROOT / "sitemap.xml").getroot().findall("s:url/s:loc", ns):
    rel = loc.text.strip().removeprefix(SITE)
    t = ROOT / (rel or "index.html")
    if t.is_dir(): t = t / "index.html"
    if not t.exists():
        errors.append(f"sitemap.xml: {loc.text} has no page")

print(f"{len(pages)} pages checked, {len(errors)} problems")
for e in errors: print(" ", e)
sys.exit(1 if errors else 0)
