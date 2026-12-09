"""Automatic check for the lesson 1 challenge.

Loads build_messages() from the student's file, checks the history, sends it to the
local model (Ollama, qwen3.5:4b-q4_K_M, temperature 0) and checks the answer.

Usage: python3 check.py [path/to/solution.py] [--lang pt|en|es]
Exit code: 0 = passed, 1 = failed, 2 = environment problem (Ollama, model, file).
"""
import importlib.util
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

MODEL = "qwen3.5:4b-q4_K_M"
URL = "http://localhost:11434/api/chat"


def _color(code):
    """Brand colors in the terminal (24-bit ANSI). Off when piped, with NO_COLOR or TERM=dumb."""
    on = sys.stdout.isatty() and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"
    return (lambda s: f"\033[{code}m{s}\033[0m") if on else (lambda s: s)


BLUE, GREEN, RED, BOLD = _color("1;38;2;0;178;255"), _color("38;2;54;179;126"), _color("38;2;229;56;77"), _color("1")

# Each fact: the words that prove it is there (any of them, case-insensitive),
# and the words the final question must NOT contain. "domingo" covers pt and es.
FACTS = [
    {"name": "host", "answer": ["portal.loopback.lab"], "forbidden": ["portal", "loopback"]},
    {"name": "port", "answer": ["8443"], "forbidden": ["8443"]},
    {"name": "window", "answer": ["sunday", "domingo"], "forbidden": ["sunday", "domingo", "03:00", "3:00"]},
]

MSG = {
    "en": {
        "title": "Lesson 1 challenge: three facts, history, one question",
        "file": "File",
        "no_file": "File not found: {p}",
        "bad_load": "Could not load {p}: {e}",
        "no_func": "{p} has no build_messages() function.",
        "bad_shape": "build_messages() must return a list of {{\"role\": ..., \"content\": ...}} messages.",
        "last_user": "The last message is a user question",
        "last_user_fail": "the last message must have role \"user\" (it is the question).",
        "history": "There is history before the question",
        "history_fail": "only {n} message(s) before the question, and {a} reply from the model. Put the facts in earlier messages, with the model's replies in between (see exp3-history/3-history.sh).",
        "fact_in_history": "Fact \"{f}\" is in an earlier message",
        "fact_missing": "fact \"{f}\" was not found in any earlier user/assistant message (the system prompt does not count here).",
        "no_repeat": "The final question does not repeat the facts",
        "repeat_fail": "the final question contains {w}. Ask for the facts without giving them.",
        "calling": "Sending {n} messages to {m} (temperature 0)...",
        "answer": "Model answer",
        "tokens": "tokens_in={t}",
        "fact_in_answer": "The answer contains the fact \"{f}\"",
        "fact_not_in_answer": "the answer does not mention the fact \"{f}\". Is the fact in the history? Does the question ask for it?",
        "pass": "PASSED: the model answered with the three facts, and the question did not repeat them.",
        "fail": "FAILED: {n} check(s) did not pass. Fix them in {p} and run `make check` again.",
        "no_ollama": "Ollama is not answering at {u}.\n  - Start it: open the Ollama app, or run `ollama serve` in another terminal.\n  - Then check: `ollama list` should show {m}.",
        "no_model": "The model {m} is not installed.\n  Run: ollama pull {m}",
        "http_err": "Ollama returned an error: {e}",
        "names": {"host": "host name", "port": "TLS port", "window": "maintenance day"},
    },
    "pt": {
        "title": "Desafio da aula 1: três fatos, histórico, uma pergunta",
        "file": "Arquivo",
        "no_file": "Arquivo não encontrado: {p}",
        "bad_load": "Não consegui carregar {p}: {e}",
        "no_func": "{p} não tem a função build_messages().",
        "bad_shape": "build_messages() precisa devolver uma lista de mensagens {{\"role\": ..., \"content\": ...}}.",
        "last_user": "A última mensagem é uma pergunta do usuário",
        "last_user_fail": "a última mensagem precisa ter role \"user\" (é a pergunta).",
        "history": "Existe histórico antes da pergunta",
        "history_fail": "só {n} mensagem(ns) antes da pergunta e {a} resposta do modelo. Coloque os fatos em mensagens anteriores, com as respostas do modelo no meio (veja exp3-history/3-history.sh).",
        "fact_in_history": "O fato \"{f}\" está em uma mensagem anterior",
        "fact_missing": "o fato \"{f}\" não está em nenhuma mensagem anterior de user/assistant (o prompt de sistema não conta aqui).",
        "no_repeat": "A pergunta final não repete os fatos",
        "repeat_fail": "a pergunta final contém {w}. Peça os fatos sem entregar a resposta.",
        "calling": "Enviando {n} mensagens para o {m} (temperatura 0)...",
        "answer": "Resposta do modelo",
        "tokens": "tokens_in={t}",
        "fact_in_answer": "A resposta traz o fato \"{f}\"",
        "fact_not_in_answer": "a resposta não cita o fato \"{f}\". O fato está no histórico? A pergunta pede esse dado?",
        "pass": "PASSOU: o modelo respondeu com os três fatos, e a pergunta não repetiu nenhum.",
        "fail": "FALHOU: {n} verificação(ões) não passaram. Corrija em {p} e rode `make check` de novo.",
        "no_ollama": "O Ollama não está respondendo em {u}.\n  - Para subir: abra o app do Ollama ou rode `ollama serve` em outro terminal.\n  - Depois confira: `ollama list` tem que mostrar {m}.",
        "no_model": "O modelo {m} não está instalado.\n  Rode: ollama pull {m}",
        "http_err": "O Ollama devolveu um erro: {e}",
        "names": {"host": "nome do host", "port": "porta TLS", "window": "dia da manutenção"},
    },
    "es": {
        "title": "Desafío de la clase 1: tres datos, historial, una pregunta",
        "file": "Archivo",
        "no_file": "Archivo no encontrado: {p}",
        "bad_load": "No pude cargar {p}: {e}",
        "no_func": "{p} no tiene la función build_messages().",
        "bad_shape": "build_messages() debe devolver una lista de mensajes {{\"role\": ..., \"content\": ...}}.",
        "last_user": "El último mensaje es una pregunta del usuario",
        "last_user_fail": "el último mensaje debe tener role \"user\" (es la pregunta).",
        "history": "Hay historial antes de la pregunta",
        "history_fail": "solo {n} mensaje(s) antes de la pregunta y {a} respuesta del modelo. Pon los datos en mensajes anteriores, con las respuestas del modelo en medio (mira exp3-history/3-history.sh).",
        "fact_in_history": "El dato \"{f}\" está en un mensaje anterior",
        "fact_missing": "el dato \"{f}\" no está en ningún mensaje anterior de user/assistant (el prompt de sistema no cuenta aquí).",
        "no_repeat": "La pregunta final no repite los datos",
        "repeat_fail": "la pregunta final contiene {w}. Pide los datos sin darlos.",
        "calling": "Enviando {n} mensajes a {m} (temperatura 0)...",
        "answer": "Respuesta del modelo",
        "tokens": "tokens_in={t}",
        "fact_in_answer": "La respuesta trae el dato \"{f}\"",
        "fact_not_in_answer": "la respuesta no menciona el dato \"{f}\". ¿El dato está en el historial? ¿La pregunta lo pide?",
        "pass": "APROBADO: el modelo respondió con los tres datos, y la pregunta no repitió ninguno.",
        "fail": "NO APROBADO: {n} verificación(es) no pasaron. Corrígelas en {p} y vuelve a ejecutar `make check`.",
        "no_ollama": "Ollama no responde en {u}.\n  - Para iniciarlo: abre la app de Ollama o ejecuta `ollama serve` en otra terminal.\n  - Luego verifica: `ollama list` debe mostrar {m}.",
        "no_model": "El modelo {m} no está instalado.\n  Ejecuta: ollama pull {m}",
        "http_err": "Ollama devolvió un error: {e}",
        "names": {"host": "nombre del host", "port": "puerto TLS", "window": "día de mantenimiento"},
    },
}


def pick_lang(argv):
    if "--lang" in argv:
        i = argv.index("--lang")
        if i + 1 < len(argv):
            code = argv[i + 1]
            del argv[i:i + 2]
            return code[:2].lower() if code[:2].lower() in MSG else "en"
    code = (os.environ.get("LANG") or "en")[:2].lower()
    return code if code in MSG else "en"


def main():
    argv = sys.argv[1:]
    lang = pick_lang(argv)
    T = MSG[lang]
    names = T["names"]
    path = pathlib.Path(argv[0] if argv else pathlib.Path(__file__).parent / "solution.py")
    shown = os.path.relpath(path)  # short path for the messages

    print(f"\n{BLUE(T['title'])}\n{T['file']}: {shown}\n")

    # 1. Load the student's file.
    if not path.exists():
        print(T["no_file"].format(p=path))
        return 2
    try:
        spec = importlib.util.spec_from_file_location("student_solution", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception as e:
        print(T["bad_load"].format(p=path, e=e))
        return 2
    if not hasattr(mod, "build_messages"):
        print(T["no_func"].format(p=path))
        return 2
    msgs = mod.build_messages()
    ok_shape = (isinstance(msgs, list) and msgs and all(
        isinstance(m, dict) and m.get("role") in ("system", "user", "assistant") and isinstance(m.get("content"), str)
        for m in msgs))
    if not ok_shape:
        print(T["bad_shape"])
        return 1

    failures = 0

    def report(ok, label, why=""):
        nonlocal failures
        print(f"  [{GREEN('PASS') if ok else RED('FAIL')}] {label}" + ("" if ok else f"\n         -> {why}"))
        if not ok:
            failures += 1

    # 2. Check the conversation itself, before asking the model.
    last = msgs[-1]
    before = msgs[:-1]
    convo = [m for m in before if m["role"] in ("user", "assistant")]
    replies = sum(1 for m in convo if m["role"] == "assistant")
    report(last["role"] == "user", T["last_user"], T["last_user_fail"])
    report(len(convo) >= 2 and replies >= 1, T["history"], T["history_fail"].format(n=len(convo), a=replies))
    history_text = "\n".join(m["content"] for m in convo).lower()
    for f in FACTS:
        report(any(a in history_text for a in f["answer"]), T["fact_in_history"].format(f=names[f["name"]]),
               T["fact_missing"].format(f=names[f["name"]]))
    q = last["content"].lower()
    found = sorted({w for f in FACTS for w in f["forbidden"] if w in q})
    report(not found, T["no_repeat"], T["repeat_fail"].format(w=", ".join(f'"{w}"' for w in found)))

    # 3. Ask the local model, exactly like exp3-history/3-history.sh, but with temperature 0.
    if last["role"] == "user":
        print("\n" + T["calling"].format(n=len(msgs), m=MODEL))
        body = {"model": MODEL, "stream": False, "think": False, "options": {"temperature": 0}, "messages": msgs}
        req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=600))
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")
            if e.code == 404 and "not found" in detail:
                print("\n" + T["no_model"].format(m=MODEL))
            else:
                print("\n" + T["http_err"].format(e=f"{e.code} {detail}"))
            return 2
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            print("\n" + T["no_ollama"].format(u=URL, m=MODEL))
            return 2
        answer = r["message"]["content"].strip()
        print(f"\n{T['answer']} ({T['tokens'].format(t=r.get('prompt_eval_count'))}):\n  {answer}\n")
        low = answer.lower()
        for f in FACTS:
            report(any(a in low for a in f["answer"]), T["fact_in_answer"].format(f=names[f["name"]]),
                   T["fact_not_in_answer"].format(f=names[f["name"]]))

    print()
    if failures:
        print(RED(T["fail"].format(n=failures, p=shown)))
        return 1
    print(GREEN(T["pass"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
