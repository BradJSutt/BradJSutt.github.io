"""Build the project documentation pages for bradjsutt.github.io from ../projects/*.md.

Run from this folder (or anywhere):
    python build_site.py

Outputs:
    projects/index.html
    projects/<slug>/index.html
    assets/docs.css
"""
from __future__ import annotations

import html
import re
from pathlib import Path

import markdown

SITE = Path(__file__).resolve().parent
PROJECTS_SRC = SITE.parent / "projects"
OUT = SITE / "projects"
ASSETS = SITE / "assets"

PROJECTS = [
    {
        "slug": "windshield",
        "file": "windshield.md",
        "title": "Windshield",
        "subtitle": "Self-hosted server health & security dashboard",
        "blurb": "A single-screen, phone-reachable dashboard for backups, disks, SMART, security, containers and networking — built after a silent 26-day backup failure.",
        "tags": ["Python (stdlib)", "systemd", "Docker", "Tailscale", "ntfy", "Local LLM"],
        "accent": "infra",
    },
    {
        "slug": "trellis",
        "file": "trellis.md",
        "title": "Trellis",
        "subtitle": "Local-first household health companion",
        "blurb": "A full-stack TypeScript PWA that connects schedule-aware workouts, weekly meal plans, honestly-priced grocery lists and progress insights.",
        "tags": ["TypeScript", "React 19", "Hono", "SQLite", "Playwright", "Docker"],
        "accent": "software",
    },
    {
        "slug": "stage-fright",
        "file": "stage-fright.md",
        "title": "STAGE FRIGHT",
        "subtitle": "Adversary simulation & defensive validation",
        "blurb": "An end-to-end malware attack chain built, validated and reversed on an isolated lab VM — with zero detections against an active Defender baseline, mapped to MITRE ATT&CK.",
        "tags": ["Adversary simulation", "Windows internals", "ATT&CK", "Defensive validation", "Academic lab"],
        "accent": "security",
        "badge": "Academic · code not published",
    },
    {
        "slug": "homelab-zero-trust",
        "file": "homelab-zero-trust.md",
        "title": "Zero-Trust Segmented Home Lab",
        "subtitle": "VLAN segmentation, default-deny policy and self-hosted services",
        "blurb": "A working multi-VLAN home lab on MikroTik, Cisco and Linux with least-privilege inter-VLAN policy and a NIST SP 800-53 / CSF compliance matrix.",
        "tags": ["MikroTik", "Cisco IOS", "VLANs", "WireGuard", "NIST 800-53"],
        "accent": "infra",
    },
    {
        "slug": "cybersec-digest",
        "file": "cybersec-digest.md",
        "title": "CyberSec Weekly Digest",
        "subtitle": "Self-hosted security news platform",
        "blurb": "A locally hosted pipeline that turns 15 RSS feeds into a PDF issue, email, searchable web reader and narrated audio podcast — with an SSRF guard on every fetch.",
        "tags": ["Python", "Flask", "SQLite FTS5", "PDF", "Piper TTS", "SSRF guard"],
        "accent": "software",
    },
    {
        "slug": "bandito-framework",
        "file": "bandito-framework.md",
        "title": "Bandito Framework",
        "subtitle": "Modular authorized exploitation lab",
        "blurb": "A Metasploit-inspired Python framework for structured DVWA and buffer-overflow lab exercises, with dynamic module loading and a shared operator console.",
        "tags": ["Python", "DVWA", "SQLi", "XSS", "Buffer overflow"],
        "accent": "security",
        "badge": "Authorized labs only",
    },
    {
        "slug": "academic-security-projects",
        "file": "academic-security-projects.md",
        "title": "Academic Security Projects",
        "subtitle": "NSCC assessments, 2026",
        "blurb": "Nessus vulnerability assessment, physical security and CPTED, OSINT, Windows auditing and Python anomaly detection, wireless, Android forensics, OWASP Top 10, prompt injection and more.",
        "tags": ["Nessus", "CPTED", "OSINT", "Forensics", "OWASP", "Auditing"],
        "accent": "security",
    },
]

DOCS_CSS = r"""
:root{
  --paper:#F4F1F5; --panel:#ECE6F1; --ink:#211A2B; --ink-2:#4C4359; --ink-3:#7C7388;
  --line:#DDD5E4; --violet:#5B2EB8; --violet-br:#8A54E0; --navy:#17324D; --gold:#8A5F0B;
  --ok:#0F6B4F; --maxw:980px; --prose:820px;
}
*,*::before,*::after{box-sizing:border-box;}
html{scroll-behavior:smooth;}
body{margin:0;background:var(--paper);color:var(--ink);font-family:'Hanken Grotesk',system-ui,-apple-system,sans-serif;font-size:1.04rem;line-height:1.72;-webkit-font-smoothing:antialiased;}
a{color:var(--violet);text-decoration-thickness:1px;text-underline-offset:2px;}
a:hover{color:#3d1a85;}
.wrap{max-width:var(--maxw);margin:0 auto;padding:0 1.6rem;}
nav.top{position:sticky;top:0;z-index:50;background:rgba(244,241,245,.9);backdrop-filter:blur(14px);border-bottom:1px solid var(--line);}
.nav-in{max-width:var(--maxw);margin:0 auto;padding:.85rem 1.6rem;display:flex;align-items:center;justify-content:space-between;gap:1rem;flex-wrap:wrap;}
.brand{font-family:'Fraunces',Georgia,serif;font-weight:600;font-size:1.25rem;text-decoration:none;color:var(--ink);}
.brand b{color:var(--violet);font-weight:600;}
.nav-links{display:flex;gap:1.5rem;align-items:center;font-size:.92rem;font-weight:500;}
.nav-links a{color:var(--ink-2);text-decoration:none;}
.nav-links a:hover{color:var(--violet);}
header.hero{padding:3.2rem 0 2.4rem;border-bottom:1px solid var(--line);background:linear-gradient(180deg,rgba(236,230,241,.7),transparent);}
.crumbs{font-size:.84rem;color:var(--ink-3);margin-bottom:.9rem;}
.crumbs a{color:var(--ink-2);text-decoration:none;}
.crumbs a:hover{color:var(--violet);}
.eyebrow{font-family:'Fraunces',Georgia,serif;font-style:italic;font-size:1.02rem;color:var(--violet);margin:0 0 .35rem;}
h1.title{font-family:'Fraunces',Georgia,serif;font-weight:500;font-size:clamp(2.3rem,5vw,3.6rem);line-height:1.04;letter-spacing:-.02em;margin:0 0 .5rem;}
.subtitle{font-size:1.16rem;color:var(--ink-2);max-width:62ch;margin:0 0 1.1rem;}
.tags{display:flex;flex-wrap:wrap;gap:.45rem;margin-top:.9rem;}
.tag{font-size:.76rem;color:var(--ink-2);background:rgba(138,84,224,.09);border:1px solid rgba(138,84,224,.18);padding:.22rem .6rem;border-radius:999px;}
.badge{display:inline-block;font-size:.76rem;font-weight:600;color:var(--gold);background:rgba(138,95,11,.1);border:1px solid rgba(138,95,11,.22);padding:.22rem .65rem;border-radius:999px;margin-bottom:.8rem;}
main{padding:2.4rem 0 3.6rem;}
.prose{max-width:var(--prose);}
.prose h1{font-family:'Fraunces',Georgia,serif;font-weight:500;font-size:2rem;line-height:1.15;margin:2rem 0 .8rem;}
.prose h2{font-family:'Fraunces',Georgia,serif;font-weight:600;font-size:1.55rem;line-height:1.2;margin:2.4rem 0 .7rem;padding-bottom:.35rem;border-bottom:1px solid var(--line);}
.prose h3{font-family:'Fraunces',Georgia,serif;font-weight:600;font-size:1.22rem;margin:1.7rem 0 .45rem;}
.prose p{margin:.65rem 0 1rem;color:var(--ink-2);}
.prose strong{color:var(--ink);}
.prose ul,.prose ol{color:var(--ink-2);padding-left:1.35rem;margin:.5rem 0 1.1rem;}
.prose li{margin:.36rem 0;}
.prose hr{border:none;border-top:1px solid var(--line);margin:2.4rem 0;}
.prose blockquote{margin:1.4rem 0;padding:1rem 1.25rem;border-left:3px solid var(--violet);background:var(--panel);border-radius:0 10px 10px 0;color:var(--ink-2);}
.prose blockquote p{margin:0;}
.prose code{font-family:Consolas,'SFMono-Regular',Menlo,monospace;font-size:.88em;background:rgba(33,26,43,.06);border:1px solid var(--line);border-radius:5px;padding:.1em .35em;color:var(--ink);}
.prose pre{background:#150E2B;color:#E9E1F6;padding:1.1rem 1.2rem;border-radius:12px;overflow:auto;font-size:.85rem;line-height:1.55;}
.prose pre code{background:none;border:none;color:inherit;padding:0;}
.prose table{width:100%;border-collapse:collapse;margin:1.1rem 0 1.5rem;font-size:.92rem;display:block;overflow-x:auto;}
.prose th{text-align:left;background:var(--panel);color:var(--ink);font-weight:600;padding:.6rem .7rem;border-bottom:2px solid var(--line);white-space:nowrap;}
.prose td{padding:.6rem .7rem;border-bottom:1px solid var(--line);vertical-align:top;color:var(--ink-2);}
.prose tr:last-child td{border-bottom:none;}
.back{display:inline-block;margin-top:2.4rem;font-weight:600;text-decoration:none;color:var(--violet);}
footer{border-top:1px solid var(--line);padding:1.8rem 1.6rem;text-align:center;color:var(--ink-3);font-size:.86rem;}
footer a{color:var(--violet);font-weight:500;}
/* Project index */
.cards{display:grid;grid-template-columns:1fr 1fr;gap:1.2rem;margin:1.4rem 0 2rem;}
.card{display:flex;flex-direction:column;background:#fff;border:1px solid var(--line);border-radius:16px;padding:1.5rem;text-decoration:none;color:inherit;transition:transform .18s,border-color .2s,box-shadow .2s;}
.card:hover{transform:translateY(-3px);border-color:rgba(138,84,224,.45);box-shadow:0 14px 30px rgba(33,26,43,.09);}
.card .kicker{font-size:.74rem;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--violet);margin-bottom:.4rem;}
.card h2{font-family:'Fraunces',Georgia,serif;font-weight:600;font-size:1.45rem;line-height:1.15;margin:0 0 .3rem;border:none;padding:0;}
.card .sub{font-size:.9rem;color:var(--ink-3);margin:0 0 .65rem;}
.card p{color:var(--ink-2);font-size:.94rem;margin:0 0 1rem;flex:1;}
.card .more{font-weight:600;color:var(--violet);font-size:.9rem;margin-top:1rem;}
@media(max-width:760px){.cards{grid-template-columns:1fr;} .nav-links{gap:1rem;font-size:.86rem;}}
"""

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>{title} | Brad Sutton</title>
<meta name="description" content="{description}"/>
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,500;0,9..144,600;1,9..144,400&family=Hanken+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet"/>
<link rel="stylesheet" href="/assets/docs.css"/>
</head>
<body>
<nav class="top">
  <div class="nav-in">
    <a href="/" class="brand">Brad <b>Sutton</b></a>
    <div class="nav-links">
      <a href="/">Home</a>
      <a href="/projects/">Projects</a>
      <a href="/#skills">Skills</a>
      <a href="https://github.com/BradJSutt" target="_blank" rel="noopener">GitHub</a>
      <a href="mailto:bradsutt@proton.me">Email</a>
    </div>
  </div>
</nav>
{body}
<footer>
  <p>&copy; 2026 Brad Sutton &nbsp;·&nbsp; <a href="/">bradjsutt.github.io</a> &nbsp;·&nbsp; <a href="https://github.com/BradJSutt">github.com/BradJSutt</a></p>
</footer>
</body>
</html>
"""


def md_to_html(text: str) -> str:
    md = markdown.Markdown(extensions=["extra", "sane_lists", "toc"])
    body = md.convert(text)
    # Remove the first H1 (the template renders the title).
    body = re.sub(r"^\s*<h1[^>]*>.*?</h1>\s*", "", body, count=1, flags=re.S)
    # Rewrite relative .md links to published project pages.
    def repl(m):
        target = m.group(1)
        if target.endswith(".md") and (PROJECTS_SRC / target).exists():
            return f'href="/projects/{target[:-3]}/"'
        return m.group(0)
    body = re.sub(r'href="([^"]+)"', repl, body)
    return body


def build_project(project: dict) -> None:
    src = PROJECTS_SRC / project["file"]
    text = src.read_text(encoding="utf-8")
    content = md_to_html(text)
    badge = f'<div class="badge">{html.escape(project["badge"])}</div>' if project.get("badge") else ""
    tags = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in project["tags"])
    body = f"""
<header class="hero">
  <div class="wrap">
    <div class="crumbs"><a href="/">Home</a> / <a href="/projects/">Projects</a> / {html.escape(project['title'])}</div>
    {badge}
    <p class="eyebrow">Project documentation</p>
    <h1 class="title">{html.escape(project['title'])}</h1>
    <p class="subtitle">{html.escape(project['subtitle'])}</p>
    <div class="tags">{tags}</div>
  </div>
</header>
<main>
  <div class="wrap">
    <article class="prose">
      {content}
      <a class="back" href="/projects/">← All projects</a>
    </article>
  </div>
</main>
"""
    out_dir = OUT / project["slug"]
    out_dir.mkdir(parents=True, exist_ok=True)
    page = PAGE.format(title=html.escape(project["title"]), description=html.escape(project["blurb"]), body=body)
    (out_dir / "index.html").write_text(page, encoding="utf-8")


def build_index() -> None:
    cards = []
    for p in PROJECTS:
        cards.append(f"""
    <a class="card" href="/projects/{p['slug']}/">
      <div class="kicker">{html.escape(p['subtitle'])}</div>
      <h2>{html.escape(p['title'])}</h2>
      <p>{html.escape(p['blurb'])}</p>
      <div class="tags">{''.join(f'<span class="tag">{html.escape(t)}</span>' for t in p['tags'])}</div>
      <span class="more">Read the case study →</span>
    </a>""")
    body = f"""
<header class="hero">
  <div class="wrap">
    <div class="crumbs"><a href="/">Home</a> / Projects</div>
    <p class="eyebrow">Documentation &amp; case studies</p>
    <h1 class="title">Projects</h1>
    <p class="subtitle">Each case study follows the same structure: the problem, what was built, the skill → action → result evidence, verified numbers, honest limitations and next steps.</p>
  </div>
</header>
<main>
  <div class="wrap">
    <div class="cards">{''.join(cards)}
    </div>
    <p style="color:var(--ink-3);font-size:.9rem;">Some repositories are private. Guided code walkthroughs and additional reports are available on request via <a href="mailto:bradsutt@proton.me">email</a>.</p>
  </div>
</main>
"""
    OUT.mkdir(parents=True, exist_ok=True)
    page = PAGE.format(title="Projects", description="Project documentation and case studies by Brad Sutton.", body=body)
    (OUT / "index.html").write_text(page, encoding="utf-8")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "docs.css").write_text(DOCS_CSS.strip() + "\n", encoding="utf-8")
    for p in PROJECTS:
        build_project(p)
        print("built", p["slug"])
    build_index()
    print("built projects index")


if __name__ == "__main__":
    main()
