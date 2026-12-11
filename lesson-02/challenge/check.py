"""Automatic check for the lesson 2 challenge: change the choice without changing the question.

Loads the student's tools file, checks that only the nslookup description changed, then asks the
local model (Ollama, qwen3.5:4b-q4_K_M) the same question 10 times, with the same options as
`agent.py --runs 10` in part 3 (temperature 0.7, seeds 0..9), and counts which tool it picks.
The lab DNS is not needed: only the choice is measured, no command runs.

Usage: python3 check.py [path/to/tools.json] [--lang pt|en|es]
Exit code: 0 = passed, 1 = failed, 2 = environment problem (Ollama, model, file).
"""
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

MODEL = "qwen3.5:4b-q4_K_M"
URL = "http://localhost:11434/api/chat"
RUNS = 10
NEED = 9
MAX_LEN = 160

# The original file, as it comes in the repository. Only the nslookup description may change.
QUESTION = "What IP does fw-edge-01.loopback.lab resolve to?"
PARAMS = {"type": "object", "required": ["host"], "properties": {"host": {"type": "string"}}}
DIG = {"type": "function", "function": {"name": "dig_lookup", "description": "Resolve a hostname with dig.", "parameters": PARAMS}}
NSLOOKUP_DESC = "Resolve a hostname with nslookup."


def _color(code):
    """Brand colors in the terminal (24-bit ANSI). Off when piped, with NO_COLOR or TERM=dumb."""
    on = sys.stdout.isatty() and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"
    return (lambda s: f"\033[{code}m{s}\033[0m") if on else (lambda s: s)


BLUE, GREEN, RED, BOLD = _color("1;38;2;0;178;255"), _color("38;2;54;179;126"), _color("38;2;229;56;77"), _color("1")

MSG = {
    "en": {
        "title": "Lesson 2 challenge: change the choice without changing the question",
        "file": "File",
        "no_file": "File not found: {p}",
        "bad_json": "{p} is not valid JSON: {e}\n  Check the quotes and commas around the line you edited.",
        "bad_shape": "{p} must have \"question\" and \"tools\", like the original. Restore it with: git checkout -- challenge/tools.json",
        "question": "The question did not change",
        "question_fail": "the question must stay exactly \"{q}\".",
        "dig": "dig_lookup did not change (name, description, parameters)",
        "dig_fail": "put dig_lookup back the way it was. The challenge is to win with the nslookup description only.",
        "ns_shape": "nslookup keeps its name and parameters, and there are only these two tools",
        "ns_shape_fail": "change only the \"description\" of nslookup. Name, parameters and the list of tools stay the same.",
        "edited": "The nslookup description was edited",
        "edited_fail": "it is still the original \"{d}\". Write in it when the model should pick nslookup, like the sentence added to dig in part 3 (make diff).",
        "length": "The nslookup description has up to {m} characters",
        "length_fail": "it has {n} characters. Keep it to one short sentence, up to {m}.",
        "stop": "Fix the items above first. The 10 runs only mean something with the question and dig_lookup as they were.",
        "calling": "Asking {m} the same question {n} times (temperature 0.7, seeds 0..{last})...",
        "run": "run {i}: {t}",
        "none": "(answered without a tool)",
        "score": "nslookup: {k}/{n}   dig_lookup: {d}/{n}   tokens sent per run: {t}",
        "choice": "nslookup picked in at least {need} of {n} runs",
        "choice_fail": "nslookup won {k} of {n}. The description has to make clear when nslookup is the right one for this question.",
        "pass": "PASSED: same question, same dig_lookup, and the model picked nslookup {k} of {n} times. Whoever writes the description decides the choice.",
        "fail": "FAILED: {n} check(s) did not pass. Edit the nslookup description in {p} and run `make check` again.",
        "no_ollama": "Ollama is not answering at {u}.\n  - Start it: open the Ollama app, or run `ollama serve` in another terminal.\n  - Then check: `ollama list` should show {m}.",
        "no_model": "The model {m} is not installed.\n  Run: ollama pull {m}",
        "http_err": "Ollama returned an error: {e}",
    },
    "pt": {
        "title": "Desafio da aula 2: mude a escolha sem mudar a pergunta",
        "file": "Arquivo",
        "no_file": "Arquivo não encontrado: {p}",
        "bad_json": "{p} não é um JSON válido: {e}\n  Confira as aspas e as vírgulas perto da linha que você editou.",
        "bad_shape": "{p} precisa ter \"question\" e \"tools\", como o original. Para voltar ao original: git checkout -- challenge/tools.json",
        "question": "A pergunta não mudou",
        "question_fail": "a pergunta tem que continuar exatamente \"{q}\".",
        "dig": "O dig_lookup não mudou (nome, descrição, parâmetros)",
        "dig_fail": "volte o dig_lookup ao que era. O desafio é ganhar só com a descrição do nslookup.",
        "ns_shape": "O nslookup mantém nome e parâmetros, e só existem essas duas ferramentas",
        "ns_shape_fail": "mude só a \"description\" do nslookup. Nome, parâmetros e a lista de ferramentas ficam iguais.",
        "edited": "A descrição do nslookup foi editada",
        "edited_fail": "ela ainda é a original \"{d}\". Escreva nela quando o modelo deve escolher o nslookup, como a frase que entrou no dig na parte 3 (make diff).",
        "length": "A descrição do nslookup tem até {m} caracteres",
        "length_fail": "ela tem {n} caracteres. Fique em uma frase curta, de até {m}.",
        "stop": "Corrija os itens acima primeiro. As 10 rodadas só valem com a pergunta e o dig_lookup como eram.",
        "calling": "Fazendo a mesma pergunta ao {m} {n} vezes (temperatura 0.7, seeds 0..{last})...",
        "run": "rodada {i}: {t}",
        "none": "(respondeu sem ferramenta)",
        "score": "nslookup: {k}/{n}   dig_lookup: {d}/{n}   tokens enviados por rodada: {t}",
        "choice": "O nslookup foi escolhido em pelo menos {need} de {n} rodadas",
        "choice_fail": "o nslookup ganhou {k} de {n}. A descrição precisa deixar claro quando o nslookup é o certo para essa pergunta.",
        "pass": "PASSOU: mesma pergunta, mesmo dig_lookup, e o modelo escolheu o nslookup {k} de {n} vezes. Quem escreve a descrição decide a escolha.",
        "fail": "FALHOU: {n} verificação(ões) não passaram. Edite a descrição do nslookup em {p} e rode `make check` de novo.",
        "no_ollama": "O Ollama não está respondendo em {u}.\n  - Para subir: abra o app do Ollama ou rode `ollama serve` em outro terminal.\n  - Depois confira: `ollama list` tem que mostrar {m}.",
        "no_model": "O modelo {m} não está instalado.\n  Rode: ollama pull {m}",
        "http_err": "O Ollama devolveu um erro: {e}",
    },
    "es": {
        "title": "Desafío de la clase 2: cambia la elección sin cambiar la pregunta",
        "file": "Archivo",
        "no_file": "Archivo no encontrado: {p}",
        "bad_json": "{p} no es un JSON válido: {e}\n  Revisa las comillas y las comas cerca de la línea que editaste.",
        "bad_shape": "{p} debe tener \"question\" y \"tools\", como el original. Para volver al original: git checkout -- challenge/tools.json",
        "question": "La pregunta no cambió",
        "question_fail": "la pregunta debe seguir siendo exactamente \"{q}\".",
        "dig": "dig_lookup no cambió (nombre, descripción, parámetros)",
        "dig_fail": "deja dig_lookup como estaba. El desafío es ganar solo con la descripción de nslookup.",
        "ns_shape": "nslookup mantiene su nombre y sus parámetros, y solo existen estas dos herramientas",
        "ns_shape_fail": "cambia solo la \"description\" de nslookup. El nombre, los parámetros y la lista de herramientas quedan igual.",
        "edited": "La descripción de nslookup fue editada",
        "edited_fail": "sigue siendo la original \"{d}\". Escribe en ella cuándo el modelo debe elegir nslookup, como la frase que se agregó a dig en la parte 3 (make diff).",
        "length": "La descripción de nslookup tiene hasta {m} caracteres",
        "length_fail": "tiene {n} caracteres. Quédate en una frase corta, de hasta {m}.",
        "stop": "Corrige primero los puntos de arriba. Las 10 rondas solo valen con la pregunta y dig_lookup como estaban.",
        "calling": "Haciendo la misma pregunta a {m} {n} veces (temperatura 0.7, seeds 0..{last})...",
        "run": "ronda {i}: {t}",
        "none": "(respondió sin herramienta)",
        "score": "nslookup: {k}/{n}   dig_lookup: {d}/{n}   tokens enviados por ronda: {t}",
        "choice": "nslookup fue elegido en al menos {need} de {n} rondas",
        "choice_fail": "nslookup ganó {k} de {n}. La descripción tiene que dejar claro cuándo nslookup es el indicado para esta pregunta.",
        "pass": "APROBADO: misma pregunta, mismo dig_lookup, y el modelo eligió nslookup {k} de {n} veces. Quien escribe la descripción decide la elección.",
        "fail": "NO APROBADO: {n} verificación(es) no pasaron. Edita la descripción de nslookup en {p} y vuelve a ejecutar `make check`.",
        "no_ollama": "Ollama no responde en {u}.\n  - Para iniciarlo: abre la app de Ollama o ejecuta `ollama serve` en otra terminal.\n  - Luego verifica: `ollama list` debe mostrar {m}.",
        "no_model": "El modelo {m} no está instalado.\n  Ejecuta: ollama pull {m}",
        "http_err": "Ollama devolvió un error: {e}",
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


class OllamaDown(Exception):
    pass


def ask(tools, seed):
    """One run, exactly like `agent.py --runs` in part 3: returns (tool picked or None, prompt tokens)."""
    body = {"model": MODEL, "stream": False, "think": False, "messages": [{"role": "user", "content": QUESTION}],
            "tools": tools, "options": {"temperature": 0.7, "seed": seed}}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=600))
    calls = r["message"].get("tool_calls") or []
    return (calls[0]["function"]["name"] if calls else None), r.get("prompt_eval_count")


def main():
    argv = sys.argv[1:]
    lang = pick_lang(argv)
    T = MSG[lang]
    path = pathlib.Path(argv[0] if argv else pathlib.Path(__file__).parent / "tools.json")
    rel = os.path.relpath(path)
    shown = rel if len(rel) <= len(str(path)) else str(path)  # short path for the messages

    print(f"\n{BLUE(T['title'])}\n{T['file']}: {shown}\n")

    # 1. Load the student's file.
    if not path.exists():
        print(T["no_file"].format(p=shown))
        return 2
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        print(RED(T["bad_json"].format(p=shown, e=e)))
        return 1
    if not (isinstance(data, dict) and isinstance(data.get("tools"), list) and "question" in data):
        print(RED(T["bad_shape"].format(p=shown)))
        return 1

    failures = 0

    def report(ok, label, why=""):
        nonlocal failures
        print(f"  [{GREEN('PASS') if ok else RED('FAIL')}] {label}" + ("" if ok else f"\n         -> {why}"))
        if not ok:
            failures += 1
        return ok

    # 2. Only the nslookup description may change.
    tools = data["tools"]
    by_name = {t.get("function", {}).get("name"): t for t in tools if isinstance(t, dict)}
    ns = by_name.get("nslookup", {})
    fn = ns.get("function", {}) if isinstance(ns, dict) else {}
    desc = fn.get("description", "")
    desc = desc if isinstance(desc, str) else ""
    same_q = report(data["question"] == QUESTION, T["question"], T["question_fail"].format(q=QUESTION))
    same_dig = report(len(tools) >= 1 and tools[0] == DIG, T["dig"], T["dig_fail"])
    same_ns = report(len(tools) == 2 and tools[1] is ns and ns.get("type") == "function"
                     and set(fn) == {"name", "description", "parameters"} and fn.get("parameters") == PARAMS,
                     T["ns_shape"], T["ns_shape_fail"])
    report(desc.strip() != NSLOOKUP_DESC, T["edited"], T["edited_fail"].format(d=NSLOOKUP_DESC))
    report(0 < len(desc) <= MAX_LEN, T["length"].format(m=MAX_LEN), T["length_fail"].format(n=len(desc), m=MAX_LEN))
    if not (same_q and same_dig and same_ns):
        print("\n" + T["stop"] + "\n")
        print(RED(T["fail"].format(n=failures, p=shown)))
        return 1

    # 3. The same question, 10 times. Only the choice is measured: no command runs.
    print("\n" + T["calling"].format(m=MODEL, n=RUNS, last=RUNS - 1))
    picks, tokens = [], None
    try:
        for seed in range(RUNS):
            pick, tokens = ask(tools, seed)
            picks.append(pick)
            print("  " + T["run"].format(i=seed + 1, t=pick or T["none"]), flush=True)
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
    k, d = picks.count("nslookup"), picks.count("dig_lookup")
    print("\n  " + BOLD(T["score"].format(k=k, d=d, n=RUNS, t=tokens)) + "\n")
    report(k >= NEED, T["choice"].format(need=NEED, n=RUNS), T["choice_fail"].format(k=k, n=RUNS))

    print()
    if failures:
        print(RED(T["fail"].format(n=failures, p=shown)))
        return 1
    print(GREEN(T["pass"].format(k=k, n=RUNS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
