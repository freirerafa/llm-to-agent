"""Build the course site (docs/, served by GitHub Pages) and the README banners.

    python3 site/build.py            # site pages in pt, en and es
    python3 site/build.py --images   # also the banners and the social preview (needs Chrome)

Standard library only. The banners are screenshots of small HTML pages taken by
headless Chrome/Chromium (set CHROME=/path/to/chrome if it is not found).
"""
import html
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
IMG = DOCS / "assets" / "img"
REPO = "https://github.com/freirerafa/llm-to-agent"
SITE = "https://freirerafa.github.io/llm-to-agent"
VIDEO_ID = "mL4p7oDi4EU"  # YouTube id of lesson 1 (one video, three audio tracks); empty shows the placeholder
LANGS = ["pt", "en", "es"]
HTML_LANG = {"pt": "pt-BR", "en": "en", "es": "es"}
UTM = "utm_source=llm-to-agent&utm_medium=referral&utm_campaign=lesson-01"
MYRMEX_URL = {"pt": f"https://myrmex.ai/pt-br?{UTM}", "en": f"https://myrmex.ai/?{UTM}", "es": f"https://myrmex.ai/es?{UTM}"}

T = {
    "pt": {
        "series": "Do LLM ao agente", "lessons": "6 aulas",
        "desc": "Aula 1 de 6, gratuita: quatro experimentos com um modelo local, um desafio com teste automático e um quiz de revisão.",
        "kick": "Aula 1 de 6", "title": "Do LLM ao agente",
        "lead": "Quatro experimentos que rodam na sua máquina, com um modelo local. Um desafio com teste automático e um quiz de revisão.",
        "idea": "O modelo é uma função: entra texto, sai texto. Tudo o que você chama de “a inteligência artificial” é programa em volta dele.",
        "pdf": "Baixar o PDF", "gh": "Ver no GitHub", "video": "Vídeo da aula 1",
        "ladder": ["LLM", "harness", "agente"],
        "start": "Comece", "start_lead": "Funciona em macOS e Linux. No Windows, use o WSL.",
        "req": ["<b>Ollama</b> rodando, com o modelo da aula (uns 3,3 GB)", "<b>Python 3.8</b> ou mais novo, só a biblioteca padrão",
                "<b>curl</b> e <b>jq</b> para o experimento 3", "<b>openssl</b> e <b>Docker</b> para o experimento 4",
                "Opcional: um agente de terminal e o <code>tiktoken</code>"],
        "exps_title": "Os experimentos",
        "exps": [("O próximo token", "Um modelo pequeno responde sem internet, e você vê a chance de cada próximo pedaço de texto.", "make exp1"),
                 ("Tokens", "Texto comum, log, IPv6 e hash cortados pelo tokenizador. E o modelo errando ao contar letras.", "make exp2"),
                 ("O modelo não lembra de você", "Três chamadas, o histórico reenviado e a janela de contexto que enche.", "make exp3"),
                 ("A mesma tarefa em três degraus", "O certificado vence em 30 dias? No chat, no agente no terminal e no agente que trabalha sozinho.", "make exp4-up")],
        "ch": "Desafio", "ch_t": "Três fatos, sem repetir a pergunta",
        "ch_d": "Faça o modelo local lembrar três fatos montando o histórico. Um teste automático confere.",
        "qz": "Quiz", "qz_t": "10 perguntas de revisão", "qz_d": "No terminal, com a explicação de cada resposta. O gabarito também está no PDF.",
        "m_kick": "Do lab para a empresa",
        "m_body": "No experimento 4 você liberou três comandos e bloqueou o resto. Em uma empresa, o MYRMEX trabalha assim: assume os chamados do dia a dia e o cuidado com as ferramentas de segurança, executa dentro da regra que você aprovou e registra cada passo.",
        "m_lema": "Você decide, o MYRMEX executa e a AINEXT governa.", "m_cta": "Conheça o MYRMEX", "m_cap": "Interface demonstrativa do MYRMEX",
        "ads": [("Da auditoria à correção.", "Verifique os desvios de configuração e prepare as correções.", ["Encontre desvios", "Autorize a correção", "Registre evidências"]),
                ("Do alerta à investigação.", "Investigue este alerta e reúna as evidências.", ["Relacione os sinais", "Investigue a causa", "Decida como agir"])],
        "ad_cta": "Veja em ação",
        "role": "CTO na", "foot": "Material sob licença MIT. Todos os dados do lab são fictícios.",
    },
    "en": {
        "series": "From LLM to agent", "lessons": "6 lessons",
        "desc": "Lesson 1 of 6, free: four experiments with a local model, a challenge with an automatic check and a review quiz.",
        "kick": "Lesson 1 of 6", "title": "From LLM to agent",
        "lead": "Four experiments that run on your machine, with a local model. A challenge with an automatic check and a review quiz.",
        "idea": "The model is a function: text in, text out. Everything you call “the AI” is a program around it.",
        "pdf": "Download the PDF", "gh": "View on GitHub", "video": "Lesson 1 video",
        "ladder": ["LLM", "harness", "agent"],
        "start": "Get started", "start_lead": "Works on macOS and Linux. On Windows, use WSL.",
        "req": ["<b>Ollama</b> running, with the lesson's model (about 3.3 GB)", "<b>Python 3.8</b> or newer, standard library only",
                "<b>curl</b> and <b>jq</b> for experiment 3", "<b>openssl</b> and <b>Docker</b> for experiment 4",
                "Optional: a terminal agent and <code>tiktoken</code>"],
        "exps_title": "The experiments",
        "exps": [("The next token", "A small model answers with no internet, and you see the chance of each next piece of text.", "make exp1"),
                 ("Tokens", "Plain text, logs, IPv6 and hashes cut by the tokenizer. And the model getting letter counts wrong.", "make exp2"),
                 ("The model does not remember you", "Three calls, the history sent again and the context window filling up.", "make exp3"),
                 ("The same task on three steps", "Does the certificate expire in 30 days? In a chat, in a terminal agent and in an agent that works on its own.", "make exp4-up")],
        "ch": "Challenge", "ch_t": "Three facts, without repeating the question",
        "ch_d": "Make the local model remember three facts by building the history. An automatic check grades it.",
        "qz": "Quiz", "qz_t": "10 review questions", "qz_d": "In the terminal, with an explanation for each answer. The answer key is also in the PDF.",
        "m_kick": "From the lab to the company",
        "m_body": "In experiment 4 you allowed three commands and blocked the rest. In a company, MYRMEX works the same way: it handles the day-to-day tickets and runs your security tools, works within the rule you approved and records every step.",
        "m_lema": "You decide. MYRMEX does the work. AINEXT governs.", "m_cta": "Meet MYRMEX", "m_cap": "MYRMEX demo interface",
        "ads": [("From audit to remediation.", "Check configuration gaps and prepare the fixes.", ["Find configuration gaps", "Authorize remediation", "Record evidence"]),
                ("From alert to investigation.", "Investigate this alert and gather the evidence.", ["Connect the signals", "Investigate the cause", "Decide what comes next"])],
        "ad_cta": "See it in action",
        "role": "CTO at", "foot": "MIT licensed. All lab data is fictional.",
    },
    "es": {
        "series": "Del LLM al agente", "lessons": "6 clases",
        "desc": "Clase 1 de 6, gratuita: cuatro experimentos con un modelo local, un desafío con prueba automática y un quiz de repaso.",
        "kick": "Clase 1 de 6", "title": "Del LLM al agente",
        "lead": "Cuatro experimentos que corren en tu máquina, con un modelo local. Un desafío con prueba automática y un quiz de repaso.",
        "idea": "El modelo es una función: entra texto, sale texto. Todo lo que llamas “la inteligencia artificial” es un programa alrededor de él.",
        "pdf": "Descargar el PDF", "gh": "Ver en GitHub", "video": "Video de la clase 1",
        "ladder": ["LLM", "harness", "agente"],
        "start": "Empieza", "start_lead": "Funciona en macOS y Linux. En Windows, usa WSL.",
        "req": ["<b>Ollama</b> corriendo, con el modelo de la clase (unos 3,3 GB)", "<b>Python 3.8</b> o más nuevo, solo la biblioteca estándar",
                "<b>curl</b> y <b>jq</b> para el experimento 3", "<b>openssl</b> y <b>Docker</b> para el experimento 4",
                "Opcional: un agente de terminal y <code>tiktoken</code>"],
        "exps_title": "Los experimentos",
        "exps": [("El siguiente token", "Un modelo pequeño responde sin internet, y ves la probabilidad de cada siguiente trozo de texto.", "make exp1"),
                 ("Tokens", "Texto común, logs, IPv6 y hashes cortados por el tokenizador. Y el modelo equivocándose al contar letras.", "make exp2"),
                 ("El modelo no se acuerda de ti", "Tres llamadas, el historial reenviado y la ventana de contexto que se llena.", "make exp3"),
                 ("La misma tarea en tres escalones", "¿El certificado vence en 30 días? En un chat, en un agente de terminal y en un agente que trabaja solo.", "make exp4-up")],
        "ch": "Desafío", "ch_t": "Tres datos, sin repetir la pregunta",
        "ch_d": "Haz que el modelo local recuerde tres datos armando el historial. Una prueba automática lo revisa.",
        "qz": "Quiz", "qz_t": "10 preguntas de repaso", "qz_d": "En la terminal, con la explicación de cada respuesta. Las respuestas también están en el PDF.",
        "m_kick": "Del lab a la empresa",
        "m_body": "En el experimento 4 habilitaste tres comandos y bloqueaste el resto. En una empresa, MYRMEX trabaja así: asume los tickets del día a día y el cuidado de las herramientas de seguridad, ejecuta dentro de la regla que aprobaste y registra cada paso.",
        "m_lema": "Tú decides, MYRMEX ejecuta y AINEXT gobierna.", "m_cta": "Conoce MYRMEX", "m_cap": "Interfaz demostrativa de MYRMEX",
        "ads": [("De la auditoría a la corrección.", "Verifica los desvíos de configuración y prepara las correcciones.", ["Encuentra desvíos", "Autoriza la corrección", "Registra evidencias"]),
                ("De la alerta a la investigación.", "Investiga esta alerta y reúne las evidencias.", ["Relaciona las señales", "Investiga la causa", "Decide cómo actuar"])],
        "ad_cta": "Ver en acción",
        "role": "CTO en", "foot": "Material con licencia MIT. Todos los datos del lab son ficticios.",
    },
}
# The six lessons. Only lesson 1 is out; the others show "coming soon" (no dates on purpose).
LESSONS = {
    "pt": ["Do LLM ao agente", "Como o agente ganha ferramentas", "Onde o agente quebra",
           "Guardrails e privacidade", "Gateway de IA", "Seu primeiro agente em Go com ADK"],
    "en": ["From LLM to agent", "How the agent gets tools", "Where the agent breaks",
           "Guardrails and privacy", "AI gateway", "Your first agent in Go with ADK"],
    "es": ["Del LLM al agente", "Cómo el agente obtiene herramientas", "Dónde se rompe el agente",
           "Guardrails y privacidad", "Gateway de IA", "Tu primer agente en Go con ADK"],
}
LESSONS_OUT = 1
SCHED = {"pt": ("As 6 aulas", "Aula", "Esta aula", "Em breve"),
         "en": ("The 6 lessons", "Lesson", "This lesson", "Coming soon"),
         "es": ("Las 6 clases", "Clase", "Esta clase", "Próximamente")}
LANG_NAME = {"pt": "PT", "en": "EN", "es": "ES"}
README = {"pt": "README.md", "en": "README.en.md", "es": "README.es.md"}
SOCIAL = [("LinkedIn", "https://www.linkedin.com/in/rafael-freire-26381451"),
          ("Instagram", "https://www.instagram.com/rfreire.io"), ("TikTok", "https://www.tiktok.com/@freireio")]

CSS = """
@font-face { font-family: Geist; src: url(../assets/fonts/Geist-Variable.woff2) format("woff2"); font-weight: 100 900; font-display: swap; }
@font-face { font-family: GeistMono; src: url(../assets/fonts/GeistMono-Variable.woff2) format("woff2"); font-weight: 100 900; font-display: swap; }
:root { --bg:#F2F3F5; --card:#FFFFFF; --line:#DCE1E8; --txt:#0B1727; --mut:#5A6B80; --blue:#0090D0; --sky:#00B2FF;
        --green:#2E9C6C; --amber:#B97800; --navy:#0B1727; --navy2:#121E2D; --navyline:#1E2E44; --soft:#AFC0D3; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html { scroll-behavior: smooth; }
body { font-family: Geist, system-ui, sans-serif; background: var(--bg); color: var(--txt); -webkit-font-smoothing: antialiased; line-height: 1.5; }
a { color: inherit; }
code, .mono { font-family: GeistMono, ui-monospace, Menlo, monospace; }
.wrap { max-width: 1200px; margin: 0 auto; padding: 0 32px; }
.kick { font: 600 13px GeistMono, monospace; letter-spacing: .14em; text-transform: uppercase; color: var(--blue); }
header.top { background: #fff; border-bottom: 1px solid var(--line); }
header.top .wrap { display: flex; justify-content: space-between; align-items: center; height: 64px; }
.brand { font-weight: 700; font-size: 17px; text-decoration: none; }
.brand span { font: 400 13px GeistMono, monospace; color: var(--mut); margin-left: 10px; }
.langs { display: flex; gap: 4px; }
.langs a { font: 500 13px GeistMono, monospace; text-decoration: none; color: var(--mut); padding: 6px 10px; border-radius: 7px; }
.langs a.on { background: var(--navy); color: #fff; }
.hero { background: var(--navy); color: #E8EEF5; }
.hero .wrap { display: grid; grid-template-columns: 1.05fr 1fr; gap: 48px; align-items: center; padding-top: 64px; padding-bottom: 68px; }
.hero .kick { color: var(--sky); }
.hero h1 { font-size: 56px; line-height: 1.04; letter-spacing: -1.6px; margin: 14px 0 16px; }
.hero p.lead { font-size: 19px; color: var(--soft); max-width: 540px; }
.ladder { font: 500 17px GeistMono, monospace; color: var(--soft); margin-top: 24px; }
.ladder i { font-style: normal; color: var(--sky); margin: 0 8px; }
.btns { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 30px; }
.btn { font-weight: 600; font-size: 16px; text-decoration: none; padding: 12px 18px; border-radius: 10px; display: inline-block; }
.btn.pri { background: var(--sky); color: var(--navy); }
.btn.sec { border: 1px solid #2B3D55; color: #E8EEF5; }
.video { aspect-ratio: 16/9; border-radius: 14px; background: var(--navy2); border: 1px solid var(--navyline); overflow: hidden;
         display: flex; align-items: center; justify-content: center; color: #8FA3BA; font: 500 15px GeistMono, monospace; }
.video iframe { width: 100%; height: 100%; border: 0; }
.bar { height: 6px; background: linear-gradient(90deg, var(--sky), #36B37E); }
section { padding: 56px 0 8px; }
section h2 { margin-bottom: 20px; }
.idea { font-size: 22px; line-height: 1.45; max-width: 860px; border-left: 4px solid var(--sky); padding: 4px 0 4px 20px; }
.start { display: grid; grid-template-columns: 1fr 1fr; gap: 28px; align-items: start; }
.start ul { list-style: none; }
.start li { padding: 10px 0; border-top: 1px solid var(--line); font-size: 16px; }
.start li:first-child { border-top: 0; }
.start p { color: var(--mut); margin-bottom: 10px; }
pre.term { background: var(--navy); color: #E8EEF5; border-radius: 12px; padding: 20px 22px; font-size: 14.5px; line-height: 1.7; overflow-x: auto; }
pre.term .c { color: #7F93AB; }
.cards4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 22px; display: flex; flex-direction: column; }
.card .n { font: 700 14px GeistMono, monospace; color: var(--blue); }
.card h3 { font-size: 19px; line-height: 1.3; margin: 8px 0; }
.card p { color: var(--mut); font-size: 15px; flex: 1; }
.cmd { font: 500 14px GeistMono, monospace; background: var(--navy); color: #E8EEF5; padding: 7px 11px; border-radius: 8px; display: inline-block; margin-top: 16px; align-self: flex-start; }
.cards2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.card .kick.amber { color: var(--amber); } .card .kick.green { color: var(--green); }
.myrmex { background: var(--navy); color: #E8EEF5; border-radius: 18px; padding: 40px; display: grid; grid-template-columns: 1fr 1.05fr; gap: 40px; align-items: center; }
.myrmex img.logo { height: 34px; }
.myrmex .kick { color: var(--sky); margin-top: 22px; }
.myrmex p.body { color: #C9D5E3; font-size: 17px; margin-top: 10px; }
.myrmex p.lema { font-weight: 600; font-size: 19px; margin-top: 16px; }
.myrmex .shot img { width: 100%; border-radius: 12px; border: 1px solid var(--navyline); display: block; }
.myrmex .shot small { display: block; color: #8FA3BA; font-size: 12px; margin-top: 8px; }
.ads { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; }
.ad { background: var(--card); border: 1px solid var(--line); border-radius: 18px; padding: 28px 30px; text-decoration: none; display: flex; flex-direction: column; }
.ad img { height: 28px; align-self: flex-start; }
.ad h3 { font-size: 30px; line-height: 1.1; letter-spacing: -0.8px; margin: 22px 0 16px; }
.ad q { display: block; border: 1px solid var(--line); border-radius: 12px; padding: 12px 16px; font-size: 16px; }
.ad ul { list-style: none; margin: 16px 0 22px; }
.ad li { font-size: 15px; padding: 3px 0; }
.ad li::before { content: "✓"; color: var(--blue); font-weight: 700; margin-right: 10px; }
.ad .go { margin-top: auto; display: flex; justify-content: space-between; align-items: center; }
.ad .go b { background: var(--navy); color: #fff; padding: 10px 16px; border-radius: 999px; font-size: 15px; }
.ad .go span { color: var(--mut); font-size: 14px; }
footer { margin-top: 64px; background: #fff; border-top: 1px solid var(--line); }
footer .wrap { display: flex; justify-content: space-between; align-items: center; gap: 24px; padding-top: 32px; padding-bottom: 32px; flex-wrap: wrap; }
footer .who b { font-size: 17px; display: block; }
footer .who span { display: flex; align-items: center; gap: 8px; color: var(--mut); font-size: 14px; margin-top: 4px; }
footer .who img { height: 30px; }
footer nav { display: flex; gap: 18px; font-size: 14px; }
footer nav a { color: var(--mut); }
footer small { color: var(--mut); font-size: 13px; width: 100%; }
.cards6 { display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; }
.lesson { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 16px; display: flex; flex-direction: column; gap: 6px; }
.lesson .n { font: 600 12px GeistMono, monospace; letter-spacing: .08em; text-transform: uppercase; color: var(--mut); }
.lesson b { font-size: 15px; line-height: 1.3; flex: 1; }
.lesson .st { font: 600 12px GeistMono, monospace; color: var(--mut); }
.lesson.on { background: var(--navy); border-color: var(--navy); color: #E8EEF5; }
.lesson.on .n { color: var(--soft); } .lesson.on .st { color: var(--sky); }
@media (max-width: 900px) {
  .cards6 { grid-template-columns: repeat(3, 1fr); }
  .hero .wrap, .start, .myrmex, .ads, .cards2 { grid-template-columns: 1fr; }
  .cards4 { grid-template-columns: 1fr 1fr; }
  .hero h1 { font-size: 42px; }
}
@media (max-width: 560px) { .cards4 { grid-template-columns: 1fr; } .cards6 { grid-template-columns: 1fr 1fr; } .wrap { padding: 0 20px; } .myrmex { padding: 26px; } }
"""


def e(s):
    return html.escape(s, quote=False)


def page(lang):
    t = T[lang]
    pdf = f"../assets/pdf/aula-01.{lang}.pdf"
    gh = f"{REPO}/blob/main/lesson-01/{README[lang]}"
    langs = "".join(f'<a href="../{l}/" hreflang="{HTML_LANG[l]}"{" class=on" if l == lang else ""}>{LANG_NAME[l]}</a>' for l in LANGS)
    alt = "".join(f'<link rel="alternate" hreflang="{HTML_LANG[l]}" href="{SITE}/{l}/">' for l in LANGS)
    video = (f'<iframe src="https://www.youtube-nocookie.com/embed/{VIDEO_ID}" title="{e(t["video"])}" allowfullscreen '
             f'allow="accelerometer; encrypted-media; gyroscope; picture-in-picture"></iframe>' if VIDEO_ID else f"▶ {e(t['video'])}")
    ladder = '<i>→</i>'.join(t["ladder"])
    exps = "".join(f'<div class="card"><div class="n">0{i}</div><h3>{e(a)}</h3><p>{e(b)}</p><span class="cmd">$ {c}</span></div>'
                   for i, (a, b, c) in enumerate(t["exps"], 1))
    req = "".join(f"<li>{r}</li>" for r in t["req"])
    ads = "".join(f'''<a class="ad" href="{MYRMEX_URL[lang]}" target="_blank" rel="noopener">
<img src="../assets/img/myrmex-on-light.svg" alt="MYRMEX"><h3>{e(h)}</h3><q>{e(q)}</q>
<ul>{"".join(f"<li>{e(x)}</li>" for x in xs)}</ul><div class="go"><b>{e(t["ad_cta"])} ↗</b><span>myrmex.ai</span></div></a>'''
                  for h, q, xs in t["ads"])
    st, word, here, soon = SCHED[lang]
    sched = "".join(f'<div class="lesson{" on" if i == 1 else ""}"><span class="n">{word} {i}</span><b>{e(x)}</b>'
                    f'<span class="st">{e(here if i == 1 else "" if i <= LESSONS_OUT else soon)}</span></div>'
                    for i, x in enumerate(LESSONS[lang], 1))
    social = "".join(f'<a href="{u}" target="_blank" rel="noopener">{n}</a>' for n, u in SOCIAL)
    return f"""<!DOCTYPE html>
<html lang="{HTML_LANG[lang]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(t["title"])} · {e(t["kick"])} · Rafael Freire</title>
<meta name="description" content="{html.escape(t['desc'])}">
<meta property="og:title" content="{html.escape(t['title'])} · {html.escape(t['kick'])}">
<meta property="og:description" content="{html.escape(t['desc'])}">
<meta property="og:image" content="{SITE}/assets/img/social-preview.png">
<meta property="og:url" content="{SITE}/{lang}/"><meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{SITE}/{lang}/">{alt}
<link rel="icon" href="../assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="../assets/site.css"></head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="./">{e(t["series"])}<span>{e(t["lessons"])}</span></a><nav class="langs">{langs}</nav></div></header>
<div class="hero"><div class="wrap"><div>
<div class="kick">{e(t["kick"])}</div><h1>{e(t["title"])}</h1><p class="lead">{e(t["lead"])}</p>
<div class="ladder">{ladder}</div>
<div class="btns"><a class="btn pri" href="{pdf}">{e(t["pdf"])}</a><a class="btn sec" href="{gh}">{e(t["gh"])}</a></div>
</div><div class="video">{video}</div></div></div>
<div class="bar"></div>
<main class="wrap">
<section><p class="idea">{e(t["idea"])}</p></section>
<section id="start"><h2 class="kick">{e(t["start"])}</h2><div class="start">
<div><p>{e(t["start_lead"])}</p><ul>{req}</ul></div>
<pre class="term"><span class="c"># 1</span>
ollama pull qwen3.5:4b-q4_K_M
<span class="c"># 2</span>
git clone {REPO}.git
cd llm-to-agent/lesson-01
make setup-check
make help</pre></div></section>
<section><h2 class="kick">{e(t["exps_title"])}</h2><div class="cards4">{exps}</div></section>
<section><div class="cards2">
<div class="card"><div class="kick amber">{e(t["ch"])}</div><h3>{e(t["ch_t"])}</h3><p>{e(t["ch_d"])}</p><span class="cmd">$ make check</span></div>
<div class="card"><div class="kick green">{e(t["qz"])}</div><h3>{e(t["qz_t"])}</h3><p>{e(t["qz_d"])}</p><span class="cmd">$ make quiz LANG={lang}</span></div>
</div></section>
<section id="lessons"><h2 class="kick">{e(st)}</h2><div class="cards6">{sched}</div></section>
<section id="myrmex"><div class="myrmex"><div>
<img class="logo" src="../assets/img/myrmex-on-dark.svg" alt="MYRMEX">
<div class="kick">{e(t["m_kick"])}</div><p class="body">{e(t["m_body"])}</p><p class="lema">{e(t["m_lema"])}</p>
<div class="btns"><a class="btn pri" href="{MYRMEX_URL[lang]}" target="_blank" rel="noopener">{e(t["m_cta"])} →</a></div></div>
<div class="shot"><img src="../assets/img/myrmex-rule.jpg" alt="{html.escape(t['m_cap'])}"><small>{e(t["m_cap"])}</small></div></div>
<div class="ads">{ads}</div></section>
</main>
<footer><div class="wrap"><div class="who"><b>Rafael Freire</b><span>{e(t["role"])} <img src="../assets/img/ainext.png" alt="AINEXT"></span></div>
<nav>{social}<a href="{REPO}">GitHub</a></nav><small>{e(t["foot"])}</small></div></footer>
</body></html>
"""


INDEX = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Do LLM ao agente · From LLM to agent · Del LLM al agente</title>
<link rel="icon" href="assets/img/favicon.svg" type="image/svg+xml">
<script>
  var l = (navigator.languages && navigator.languages[0] || navigator.language || "en").toLowerCase();
  location.replace(l.indexOf("pt") === 0 ? "pt/" : l.indexOf("es") === 0 ? "es/" : "en/");
</script></head>
<body style="font-family:system-ui,sans-serif;padding:40px">
<p><a href="pt/">Português</a> · <a href="en/">English</a> · <a href="es/">Español</a></p>
</body></html>
"""

FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#0B1727"/>
<path d="M14 22h12M14 32h20M14 42h28" stroke="#00B2FF" stroke-width="5" stroke-linecap="round"/><circle cx="50" cy="42" r="5" fill="#36B37E"/></svg>
"""

# ------------------------------------------------------------------ banners (README) and social preview
BANNER_CSS = CSS.replace("../assets/", "assets/") + """
body { width: 1280px; height: 400px; overflow: hidden; }
.b { width: 1280px; height: 400px; display: grid; grid-template-columns: 1fr 380px; }
.b .l { padding: 54px 60px; border-left: 10px solid var(--sky); position: relative; }
.b h1 { font-size: 64px; letter-spacing: -2px; line-height: 1.02; margin: 12px 0 14px; color: var(--navy); }
.b p { font-size: 21px; color: var(--mut); max-width: 700px; line-height: 1.38; }
.b .by { position: absolute; left: 60px; bottom: 44px; display: flex; align-items: center; gap: 10px; font-weight: 600; font-size: 18px; }
.b .by span { color: var(--mut); font-weight: 400; } .b .by img { height: 40px; }
.b .r { background: var(--navy); color: #E8EEF5; padding: 48px 34px; }
.b .r .kick { color: var(--sky); margin-bottom: 14px; }
.b .r div.i { display: flex; gap: 12px; align-items: baseline; padding: 11px 0; border-top: 1px solid var(--navyline); font-size: 17px; font-weight: 500; }
.b .r div.i span { font: 700 14px GeistMono, monospace; color: var(--sky); }
"""
BANNER_ITEMS = {"pt": ["o próximo token", "tokens", "histórico · janela de contexto", "LLM → harness → agente"],
                "en": ["the next token", "tokens", "history · context window", "LLM → harness → agent"],
                "es": ["el siguiente token", "tokens", "historial · ventana de contexto", "LLM → harness → agente"]}
BANNER_KICK = {"pt": "Aula 01 / 06", "en": "Lesson 01 / 06", "es": "Clase 01 / 06"}
BANNER_SUB = {"pt": "Quatro experimentos com um modelo local, um desafio com teste automático e um quiz.",
              "en": "Four experiments with a local model, a challenge with an automatic check and a quiz.",
              "es": "Cuatro experimentos con un modelo local, un desafío con prueba automática y un quiz."}


def banner(lang):
    t = T[lang]
    items = "".join(f'<div class="i"><span>0{i}</span>{e(s)}</div>' for i, s in enumerate(BANNER_ITEMS[lang], 1))
    return (f'<div class="b"><div class="l"><div class="kick">{BANNER_KICK[lang]}</div><h1>{e(t["title"])}</h1>'
            f'<p>{e(BANNER_SUB[lang])}</p><div class="by">Rafael Freire <span>· {e(t["role"])}</span> <img src="assets/img/ainext.png"></div></div>'
            f'<div class="r"><div class="kick">make exp1 … exp4</div>{items}</div></div>')


def series_banner(w, h):
    rows = "".join(f'<div class="i"><span>{l.upper()}</span>{e(T[l]["series"])}</div>' for l in LANGS)
    big = h > 500
    extra = (".b .l{padding-top:150px} .b h1{font-size:104px;margin:18px 0 18px} .b p{font-size:28px} .b .r{padding-top:150px}"
             " .b .r div.i{font-size:22px;padding:16px 0}") if big else ""
    return f"""<style>body{{width:{w}px;height:{h}px}} .b{{width:{w}px;height:{h}px}} {extra}</style>
<div class="b"><div class="l"><div class="kick">pt · en · es</div><h1>LLM → agent</h1>
<p>{e(T["pt"]["lessons"])} · {e(T["en"]["lessons"])} · {e(T["es"]["lessons"])}</p>
<div class="by">Rafael Freire <span>· CTO</span> <img src="assets/img/ainext.png"></div></div>
<div class="r"><div class="kick">github.com/freirerafa</div>{rows}</div></div>"""


def find_chrome():
    for c in [os.environ.get("CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Chromium.app/Contents/MacOS/Chromium",
              shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser")]:
        if c and os.path.exists(c):
            return c
    return None


def shoot(chrome, body, out, w, h):
    src = DOCS / f"_shot-{out.stem}.html"
    src.write_text(f"<!doctype html><meta charset=utf-8><style>{BANNER_CSS}</style><body>{body}</body>", encoding="utf-8")
    try:
        with tempfile.TemporaryDirectory() as profile:
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={profile}",
                            f"--window-size={w},{h}", "--force-device-scale-factor=2", "--virtual-time-budget=3000",
                            f"--screenshot={out}", src.as_uri()], check=True, capture_output=True, timeout=120)
    finally:
        src.unlink()
    print(f"img:  {out.relative_to(ROOT)}")


def main():
    (DOCS / "assets").mkdir(parents=True, exist_ok=True)
    (DOCS / "assets" / "site.css").write_text(CSS, encoding="utf-8")
    (DOCS / "index.html").write_text(INDEX, encoding="utf-8")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    (IMG / "favicon.svg").write_text(FAVICON, encoding="utf-8")
    pdfdir = DOCS / "assets" / "pdf"
    pdfdir.mkdir(exist_ok=True)
    for lang in LANGS:
        shutil.copyfile(ROOT / "lesson-01" / "docs" / f"aula-01.{lang}.pdf", pdfdir / f"aula-01.{lang}.pdf")
        d = DOCS / lang
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(page(lang), encoding="utf-8")
        print(f"page: docs/{lang}/index.html")
    if "--images" in sys.argv:
        chrome = find_chrome()
        if not chrome:
            print("Chrome/Chromium not found: set CHROME=/path/to/chrome")
            return 1
        for lang in LANGS:
            shoot(chrome, banner(lang), IMG / f"banner-lesson-01-{lang}.png", 1280, 400)
        shoot(chrome, series_banner(1280, 400), IMG / "banner-series.png", 1280, 400)
        shoot(chrome, series_banner(1280, 640), IMG / "social-preview.png", 1280, 640)
    return 0


if __name__ == "__main__":
    sys.exit(main())
