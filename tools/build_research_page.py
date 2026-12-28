"""Build research.html (papers and software, linked by DOI) from data/zenodo_records.json."""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REC = json.load(open(ROOT / "data" / "zenodo_records.json", encoding="utf-8"))

AREAS = [
    ("Medical and health AI", r"chest|x-ray|ecg|ptb-xl|fracture|brats|glioma|heart|longevity|biological-age|cox|survival|clinical risk|hospital|carepath|medical|drug-label|cochrane|bigquery ml"),
    ("Vision, speech and signals", r"jersey|speech|wavlm|deepfake|bird or drone|spacecraft|telemetry|pump rig|alarm thresholds"),
    ("AI agents and language models", r"agent|llm|rag|react|tool|roman urdu|roman variant|memory|retry|provenance|cancellation|pagination|revocation|decomposition|abstention|fact-check|factcheck|time-qualified|chronofact|treaty|procure|kepler|exovet|a11y|accessibility|router|tutor|uncertainty|capability|permission|summar|newssum|translat|oguz|turkic|vision-language|caption|ocr|routing|civicbridge|dialysis|arabic|stance"),
    ("Security, finance and software engineering", r"openssh|sshd|sbom|cisa|intrusion|log template|logtriage|security log|data contract|pipeline faults|blockchain|bitcoin"),
    ("Climate, environment and society", r"."),
]


def area(title):
    t = title.lower()
    for name, pat in AREAS:
        if re.search(pat, t):
            return name
    return AREAS[-1][0]


# A few Zenodo records carry a repository link that was cut short; map them to the real repository name.
REPO_FIX = {"tool-call-reliability-benc": "tool-call-reliability-bench"}

# Shown first on the page, in this order: the papers that best show the research direction.
SELECTED = [
    ("10.5281/zenodo.24045042", "Low-resource language · AI agents"),
    ("10.5281/zenodo.24545705", "Agent safety"),
    ("10.5281/zenodo.24720800", "Medical imaging"),
    ("10.5281/zenodo.23840864", "Medical imaging"),
    ("10.5281/zenodo.24141725", "Speech"),
]


def github(rec):
    for r in rec["related"]:
        m = re.match(r"https://github\.com/MHKhan50/([\w.\-]+)", r or "")
        if m:
            name = REPO_FIX.get(m.group(1), m.group(1))
            return f"https://github.com/MHKhan50/{name}"
    return None


def esc(s):
    return html.escape(s, quote=True)


papers = [r for r in REC if r["type"] == "publication"]
by_title = {}
for r in REC:
    if r["type"] == "publication":
        continue
    key = r["title"].strip().lower()
    if key not in by_title or (github(r) and not github(by_title[key])):  # keep the copy that links to GitHub
        by_title[key] = r
software = list(by_title.values())


def links_for(r, kind):
    doi = r["doi"]; gh = github(r)
    links = [f'<a href="https://doi.org/{doi}" target="_blank" rel="noopener">DOI {doi}</a>']
    if gh:
        links.append(f'<a href="{gh}" target="_blank" rel="noopener">code</a>')
    elif kind == "paper":
        sw = next((x for x in r["related"] if (x or "").startswith("10.5281/zenodo.")), None)
        if sw:
            links.append(f'<a href="https://doi.org/{sw}" target="_blank" rel="noopener">code and data</a>')
    return links


def selected():
    by_doi = {r["doi"]: r for r in papers}
    out = ['      <ul class="pubs">']
    for doi, topic in SELECTED:
        r = by_doi[doi]  # fails loudly if a selected paper is missing from the records
        out.append(f'        <li><a href="https://doi.org/{doi}" target="_blank" rel="noopener"><i>{esc(r["title"])}</i></a>'
                   f'<br><small>{" · ".join([esc(topic)] + links_for(r, "paper"))}</small></li>')
    out.append("      </ul>")
    return "\n".join(out)


def section(items, kind):
    out = []
    for name, _ in AREAS:
        group = sorted([r for r in items if area(r["title"]) == name], key=lambda r: r["title"].lower())
        if not group:
            continue
        out.append(f'      <h3>{esc(name)}</h3>\n      <ul class="pubs">')
        for r in group:
            doi = r["doi"]; links = links_for(r, kind)
            out.append(f'        <li><a href="https://doi.org/{doi}" target="_blank" rel="noopener"><i>{esc(r["title"])}</i></a>'
                       f'<br><small>{" · ".join(links)}</small></li>')
        out.append("      </ul>")
    return "\n".join(out)


ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Papers and software by Muzammal Hussain",
      "url": "https://masmatixinnovations.co.uk/research.html",
      "author": {"@type": "Person", "name": "Muzammal Hussain", "identifier": "https://orcid.org/0009-0001-2570-5686",
                 "url": "https://masmatixinnovations.co.uk/muzammal-hussain.html"},
      "hasPart": [{"@type": "ScholarlyArticle" if r["type"] == "publication" else "SoftwareSourceCode",
                   "name": r["title"], "url": f"https://doi.org/{r['doi']}",
                   "author": {"@type": "Person", "name": "Muzammal Hussain"}} for r in papers + software]}

page = (ROOT / "muzammal-hussain.html").read_text(encoding="utf-8")
head_end = page.index("<body>")
head = page[:head_end]
head = re.sub(r"<title>.*?</title>", "<title>Papers and software – Muzammal Hussain</title>", head, flags=re.S)
desc = (f"{len(papers)} papers and {len(software)} software releases by Muzammal Hussain, software engineer, data scientist and AI "
        "researcher in Glasgow: medical AI, AI agents, Roman Urdu NLP and data science, each with a DOI and open code.")
head = re.sub(r'(<meta name="description" content=")[^"]*', r"\g<1>" + desc, head)
head = re.sub(r'(<meta property="og:description" content=")[^"]*', r"\g<1>" + desc, head)
head = re.sub(r'(<meta property="og:title" content=")[^"]*', r"\g<1>Papers and software – Muzammal Hussain", head)
head = head.replace('href="https://masmatixinnovations.co.uk/muzammal-hussain.html">', 'href="https://masmatixinnovations.co.uk/research.html">')
head = re.sub(r'(<meta property="og:url" content=")[^"]*', r"\g<1>https://masmatixinnovations.co.uk/research.html", head)
head = re.sub(r'<script type="application/ld\+json">.*?</script>',
              '<script type="application/ld+json">\n' + json.dumps(ld, ensure_ascii=False, indent=1) + "\n  </script>", head, flags=re.S)
header = page[head_end:page.index("<main")]
footer = page[page.index("<footer>"):]

main = f"""<main class="policy article">
    <div class="wrap">
      <p class="a-kicker">Research · <a href="muzammal-hussain.html">Muzammal Hussain</a></p>
      <h1>Papers and software</h1>
      <p class="a-sub">{len(papers)} papers and {len(software)} software releases, each archived on Zenodo with a DOI. Every paper links to the
      code and data needed to reproduce it. Plain-English write-ups are in <a href="insights/">Insights</a>.</p>
      <p style="font-size:.95rem"><a href="https://orcid.org/0009-0001-2570-5686" target="_blank" rel="noopener">ORCID 0009-0001-2570-5686</a> ·
      <a href="https://github.com/MHKhan50" target="_blank" rel="noopener">GitHub</a> ·
      <a href="https://huggingface.co/MHkhan50" target="_blank" rel="noopener">Hugging Face</a> ·
      <a href="https://www.kaggle.com/muzammalhussain11" target="_blank" rel="noopener">Kaggle</a></p>

      <h2 id="selected">Selected papers</h2>
      <p>Five papers that best show the research direction: small local AI agents for clinics in a low-resource language,
      and careful evaluation of medical imaging and speech models. All papers follow below.</p>
{selected()}

      <h2 id="papers">All papers</h2>
{section(papers, "paper")}

      <h2 id="software">Software</h2>
{section(software, "software")}
    </div>
  </main>

"""
(ROOT / "research.html").write_text(head + header + main + footer, encoding="utf-8")
print(len(papers), "papers,", len(software), "software")
for name, _ in AREAS:
    print(name, sum(area(r["title"]) == name for r in papers), sum(area(r["title"]) == name for r in software))
