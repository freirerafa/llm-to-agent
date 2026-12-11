"""Build the lesson PDFs: docs/aula-02.<lang>.md -> .html -> .pdf (pt, en, es), and the README banners.

The quiz and its answer key come from quiz/questions.json, so the PDF and the
terminal quiz never disagree. HTML is made with a tiny Markdown subset converter
(standard library only). The PDF is printed by headless Chrome/Chromium.

The banners (docs/img/banner-lesson-02-<lang>.png) reuse the look of the course site banners
(site/build.py, loaded read-only) and are screenshots taken by the same headless Chrome.

Usage: python3 docs/build.py [--html-only]
"""
import importlib.util
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

DOCS = pathlib.Path(__file__).resolve().parent
ROOT = DOCS.parent
LANGS = ["pt", "en", "es"]

LABELS = {
    "pt": {"quiz": "Quiz de revisão", "quiz_note": "No terminal: <code>make quiz LANG=pt</code>. Gabarito no fim.",
           "key": "Gabarito", "footer": "Aula 2 de 6 · Rafael Freire · licença MIT"},
    "en": {"quiz": "Review quiz", "quiz_note": "In the terminal: <code>make quiz LANG=en</code>. Answer key at the end.",
           "key": "Answer key", "footer": "Lesson 2 of 6 · Rafael Freire · MIT license"},
    "es": {"quiz": "Quiz de repaso", "quiz_note": "En la terminal: <code>make quiz LANG=es</code>. Respuestas al final.",
           "key": "Respuestas", "footer": "Clase 2 de 6 · Rafael Freire · licencia MIT"},
}

COVER = {
    "pt": {"kick": "Aula 02 / 06 · resumo", "exps": "As quatro partes", "ch": "Desafio", "ch_t": "Mude a escolha sem mudar a pergunta",
           "qz": "Quiz", "qz_t": "10 perguntas, gabarito no fim", "role": "CTO na"},
    "en": {"kick": "Lesson 02 / 06 · summary", "exps": "The four parts", "ch": "Challenge", "ch_t": "Change the choice without changing the question",
           "qz": "Quiz", "qz_t": "10 questions, answer key at the end", "role": "CTO at"},
    "es": {"kick": "Clase 02 / 06 · resumen", "exps": "Las cuatro partes", "ch": "Desafío", "ch_t": "Cambia la elección sin cambiar la pregunta",
           "qz": "Quiz", "qz_t": "10 preguntas, respuestas al final", "role": "CTO en"},
}
EXP_CMD = ["make part1", "make part2", "make part3", "make part4"]
REPO_URL = "github.com/freirerafa/llm-to-agent"
ASSETS = "../../docs/assets"  # fonts and logo shared with the course site

CSS = """
@font-face { font-family: Geist; src: url(ASSETS/fonts/Geist-Variable.woff2) format("woff2"); font-weight: 100 900; }
@font-face { font-family: GeistMono; src: url(ASSETS/fonts/GeistMono-Variable.woff2) format("woff2"); font-weight: 100 900; }
@page { size: A4; margin: 14mm 15mm 14mm 15mm; }
@page :first { margin: 0; }
* { box-sizing: border-box; }
body { font-family: Geist, "Helvetica Neue", Arial, sans-serif; font-size: 9.6pt; line-height: 1.45; color: #0B1727; margin: 0;
       -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.cover { width: 210mm; height: 297mm; background: #F2F3F5; position: relative; break-after: page; overflow: hidden; }
.cover .top { background: #0B1727; color: #E8EEF5; padding: 22mm 17mm 18mm; }
.cover .kick, .kick { font: 600 8.6pt GeistMono, monospace; letter-spacing: .14em; text-transform: uppercase; color: #00B2FF; }
.cover h1 { font-size: 34pt; line-height: 1.02; letter-spacing: -1.2pt; margin: 6mm 0 5mm; color: #fff; }
.cover .idea { font-size: 12.5pt; line-height: 1.45; color: #AFC0D3; max-width: 150mm; margin: 0; }
.cover .bar { height: 2.4mm; background: linear-gradient(90deg, #00B2FF, #36B37E); }
.cover .mid { padding: 13mm 17mm; }
.cover .mid .kick { color: #0090D0; margin-bottom: 3mm; }
.cover .row { display: grid; grid-template-columns: 12mm 1fr auto; align-items: baseline; padding: 4mm 0; border-top: 0.3mm solid #DCE1E8; }
.cover .row .n { font: 700 10pt GeistMono, monospace; color: #0090D0; }
.cover .row .t { font-size: 12.5pt; font-weight: 500; }
.cover .row .c { font: 400 9pt GeistMono, monospace; color: #5A6B80; }
.cover .two { display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; margin-top: 8mm; }
.cover .box { background: #fff; border: 0.3mm solid #DCE1E8; border-radius: 3mm; padding: 5mm; }
.cover .box .t { font-size: 11pt; font-weight: 500; margin-top: 1.5mm; }
.cover .box .c { font: 400 8.6pt GeistMono, monospace; color: #5A6B80; margin-top: 2mm; }
.cover .foot { position: absolute; left: 17mm; right: 17mm; bottom: 15mm; display: flex; justify-content: space-between; align-items: flex-end;
               border-top: 0.3mm solid #DCE1E8; padding-top: 5mm; }
.cover .foot b { font-size: 12pt; display: block; }
.cover .foot span { display: flex; align-items: center; gap: 2mm; color: #5A6B80; font-size: 9.5pt; margin-top: 1mm; }
.cover .foot img { height: 8mm; }
.cover .foot .url { font: 400 8.6pt GeistMono, monospace; color: #5A6B80; }
h1 { font-size: 21pt; margin: 0 0 2pt 0; letter-spacing: -0.4pt; }
p.sub { color: #5A6B80; margin: 0 0 8pt 0; font-size: 9pt; }
h2 { font-size: 13pt; color: #0B1727; margin: 13pt 0 5pt 0; padding: 1pt 0 1pt 8pt; letter-spacing: -0.2pt;
     border-left: 3.5pt solid #00B2FF; break-after: avoid; }
h3 { font-size: 10.5pt; margin: 8pt 0 3pt 0; color: #0B1727; break-after: avoid; }
p { margin: 4pt 0; }
ul, ol { margin: 3pt 0 4pt 0; padding-left: 15pt; }
li { margin: 1.5pt 0; }
code { font-family: GeistMono, Menlo, monospace; font-size: 8.3pt; background: #E9EEF3; padding: 0.5pt 2.5pt; border-radius: 2pt; }
pre { background: #F2F3F5; border-left: 3pt solid #00B2FF; padding: 5pt 8pt; margin: 4pt 0 5pt 0; border-radius: 0 3pt 3pt 0;
      white-space: pre-wrap; word-break: break-word; break-inside: avoid; }
pre code { background: none; padding: 0; font-size: 8pt; line-height: 1.4; }
blockquote { margin: 6pt 0 8pt 0; padding: 6pt 10pt; background: #E9F6FD; border-radius: 3pt; }
blockquote p { margin: 0; }
table { border-collapse: collapse; width: 100%; margin: 4pt 0 6pt 0; font-size: 8.8pt; break-inside: avoid; }
th, td { border-bottom: 0.6pt solid #DCE1E8; padding: 3pt 5pt; text-align: left; vertical-align: top; }
th { background: #0B1727; color: #E8EEF5; font-weight: 600; }
a { color: #0090D0; text-decoration: none; }
.quiz { columns: 2; column-gap: 14pt; font-size: 8.4pt; line-height: 1.38; }
.quiz .q { break-inside: avoid; margin: 0 0 4.5pt 0; }
.quiz .q p { margin: 0 0 1.5pt 0; font-weight: 600; }
.quiz ol { list-style: lower-alpha; margin: 0; padding-left: 14pt; }
.quiz li { margin: 0.5pt 0; }
.key { font-size: 8pt; line-height: 1.35; break-inside: avoid; }
.key td { padding: 2pt 5pt; }
.key td.n { width: 18pt; font-weight: 600; } .key td.a { width: 16pt; font-weight: 700; color: #0090D0; }
.foot { margin-top: 10pt; padding-top: 4pt; border-top: 0.6pt solid #DCE1E8; color: #5A6B80; font-size: 8pt; }
""".replace("ASSETS", ASSETS)



def inline(text):
    """Inline Markdown: `code`, **bold**, [text](url). Everything else is escaped."""
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for p in parts:
        if p.startswith("`") and p.endswith("`") and len(p) > 1:
            out.append(f"<code>{html.escape(p[1:-1])}</code>")
            continue
        p = html.escape(p, quote=False)
        p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
        p = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', p)
        out.append(p)
    return "".join(out)


def md_to_html(md):
    lines = md.splitlines()
    out, para, i = [], [], 0

    def flush():
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("```"):
            flush()
            code = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(code))}</code></pre>")
        elif not s:
            flush()
        elif s.startswith("<"):
            flush()
            out.append(s)
        elif s.startswith("#"):
            flush()
            level = len(s) - len(s.lstrip("#"))
            out.append(f"<h{level}>{inline(s[level:].strip())}</h{level}>")
        elif s.startswith("> "):
            flush()
            quote = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip()[1:].strip())
                i += 1
            out.append(f"<blockquote><p>{inline(' '.join(quote))}</p></blockquote>")
            continue
        elif s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not all(set(c) <= set("-: ") for c in r)]
            t = "<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>"
            t += "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
            out.append(t + "</table>")
            continue
        elif re.match(r"^(- |\d+\. )", s):
            flush()
            ordered = bool(re.match(r"^\d+\. ", s))
            items = []
            while i < len(lines) and re.match(r"^(- |\d+\. )", lines[i].strip()):
                items.append(re.sub(r"^(- |\d+\. )", "", lines[i].strip()))
                i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        else:
            para.append(s)
        i += 1
    flush()
    return "\n".join(out)


def quiz_html(lang):
    data = json.loads((ROOT / "quiz" / "questions.json").read_text(encoding="utf-8"))[lang]
    L = LABELS[lang]
    qs = data["questions"]
    h = [f"<h2>{L['quiz']}</h2>", f"<p>{L['quiz_note']}</p>", '<div class="quiz">']
    for n, q in enumerate(qs, 1):
        opts = "".join(f"<li>{inline(o)}</li>" for o in q["options"])
        h.append(f'<div class="q"><p>{n}. {inline(q["q"])}</p><ol>{opts}</ol></div>')
    h.append("</div>")
    h.append(f"<h3>{L['key']}</h3>")
    h.append('<table class="key">' + "".join(
        f'<tr><td class="n">{n}</td><td class="a">{"abcd"[q["answer"]]}</td><td>{inline(q["why"])}</td></tr>'
        for n, q in enumerate(qs, 1)) + "</table>")
    return "\n".join(h)


def cover_html(lang, md):
    C = COVER[lang]
    title = md.splitlines()[0].lstrip("# ").split("·", 1)[-1].strip()
    idea = re.search(r"^> \*\*[^*]+\*\* ?(.+)$", md, re.M).group(1).strip()
    idea = idea[:1].upper() + idea[1:]
    exps = [h.split("·", 1)[1].strip() for h in re.findall(r"^## (.+)$", md, re.M) if "·" in h][:4]
    rows = "".join(f'<div class="row"><span class="n">0{n}</span><span class="t">{inline(t)}</span><span class="c">{c}</span></div>'
                   for n, (t, c) in enumerate(zip(exps, EXP_CMD), 1))
    return (f'<div class="cover"><div class="top"><div class="kick">{C["kick"]}</div><h1>{html.escape(title)}</h1>'
            f'<p class="idea">{inline(idea)}</p></div><div class="bar"></div>'
            f'<div class="mid"><div class="kick">{C["exps"]}</div>{rows}<div class="two">'
            f'<div class="box"><div class="kick" style="color:#B97800">{C["ch"]}</div><div class="t">{C["ch_t"]}</div><div class="c">make check</div></div>'
            f'<div class="box"><div class="kick" style="color:#2E9C6C">{C["qz"]}</div><div class="t">{C["qz_t"]}</div><div class="c">make quiz LANG={lang}</div></div>'
            f'</div></div><div class="foot"><div><b>Rafael Freire</b><span>{C["role"]} <img src="{ASSETS}/img/ainext.png" alt="AINEXT"></span></div>'
            f'<div class="url">{REPO_URL}</div></div></div>')


def build_html(lang):
    md = (DOCS / f"aula-02.{lang}.md").read_text(encoding="utf-8")
    body = md_to_html(md).replace("<!-- QUIZ -->", quiz_html(lang))
    body = body[body.index("<h2>"):]  # title, subtitle and the idea are on the cover
    title = md.splitlines()[0].lstrip("# ").strip()
    doc = (f'<!DOCTYPE html>\n<html lang="{lang}"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
           f"<style>{CSS}</style></head><body>\n{cover_html(lang, md)}\n{body}\n"
           f'<p class="foot">{LABELS[lang]["footer"]}</p>\n</body></html>\n')
    path = DOCS / f"aula-02.{lang}.html"
    path.write_text(doc, encoding="utf-8")
    return path


def find_chrome():
    for c in [os.environ.get("CHROME"),
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Chromium.app/Contents/MacOS/Chromium",
              shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser")]:
        if c and os.path.exists(c):
            return c
    return None


# ------------------------------------------------------------------ README banners
BANNER = {
    "pt": {"kick": "Aula 02 / 06", "title": "Como o agente conversa e como ele ganha ferramentas",
           "sub": "Quatro partes com um modelo local, um DNS de lab, um proxy e um servidor MCP. Desafio com teste automático e quiz.",
           "items": ["o pedido · SSE · proxy", "o texto que o modelo lê", "tools · as duas idas", "MCP · stdio · HTTP"]},
    "en": {"kick": "Lesson 02 / 06", "title": "How the agent talks and how it gets tools",
           "sub": "Four parts with a local model, a lab DNS, a proxy and an MCP server. A challenge with an automatic check and a quiz.",
           "items": ["the request · SSE · proxy", "the text the model reads", "tools · the two trips", "MCP · stdio · HTTP"]},
    "es": {"kick": "Clase 02 / 06", "title": "Cómo conversa el agente y cómo obtiene herramientas",
           "sub": "Cuatro partes con un modelo local, un DNS de lab, un proxy y un servidor MCP. Desafío con prueba automática y quiz.",
           "items": ["el pedido · SSE · proxy", "el texto que lee el modelo", "tools · las dos idas", "MCP · stdio · HTTP"]},
}


def site_module():
    """The course site build (site/build.py), loaded read-only for its banner CSS and labels."""
    spec = importlib.util.spec_from_file_location("site_build", ROOT.parent / "site" / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build_banners(chrome):
    site = site_module()
    css = site.BANNER_CSS.replace("assets/", ASSETS + "/") + ".b h1 { font-size: 50px; letter-spacing: -1.5px; }"
    out_dir = DOCS / "img"
    out_dir.mkdir(exist_ok=True)
    for lang in LANGS:
        b = BANNER[lang]
        items = "".join(f'<div class="i"><span>0{i}</span>{html.escape(s)}</div>' for i, s in enumerate(b["items"], 1))
        body = (f'<div class="b"><div class="l"><div class="kick">{b["kick"]}</div><h1>{html.escape(b["title"])}</h1>'
                f'<p>{html.escape(b["sub"])}</p><div class="by">Rafael Freire <span>· {html.escape(site.T[lang]["role"])}</span> '
                f'<img src="{ASSETS}/img/ainext.png"></div></div>'
                f'<div class="r"><div class="kick">make part1 … part4</div>{items}</div></div>')
        src = DOCS / f"_shot-banner-{lang}.html"
        out = out_dir / f"banner-lesson-02-{lang}.png"
        src.write_text(f"<!doctype html><meta charset=utf-8><style>{css}</style><body>{body}</body>", encoding="utf-8")
        try:
            with tempfile.TemporaryDirectory() as profile:
                subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={profile}",
                                "--window-size=1280,400", "--force-device-scale-factor=2", "--virtual-time-budget=3000",
                                f"--screenshot={out}", src.as_uri()], check=True, capture_output=True, timeout=120)
        finally:
            src.unlink()
        print(f"img:  img/{out.name}")


def main():
    htmls = [build_html(lang) for lang in LANGS]
    print("html: " + ", ".join(p.name for p in htmls))
    if "--html-only" in sys.argv:
        return 0
    chrome = find_chrome()
    if not chrome:
        print("Chrome/Chromium not found: open the .html files and print to PDF, or set CHROME=/path/to/chrome.")
        return 1
    with tempfile.TemporaryDirectory() as profile:  # throwaway profile, does not touch your browser
        for p in htmls:
            pdf = p.with_suffix(".pdf")
            subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                            f"--user-data-dir={profile}", f"--print-to-pdf={pdf}", p.as_uri()],
                           check=True, capture_output=True, timeout=120)
            print(f"pdf:  {pdf.name}")
    build_banners(chrome)
    return 0


if __name__ == "__main__":
    sys.exit(main())
