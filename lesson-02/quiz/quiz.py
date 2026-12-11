"""Lesson 2 review quiz, in the terminal. Python 3 only, no other dependency.

Usage: python3 quiz.py [--lang pt|en|es]
Answers can also come from stdin, one per line:  printf 'b\nc\na\n' | python3 quiz.py --lang en
"""
import json
import os
import pathlib
import sys

LETTERS = "abcd"


def _color(code):
    """Brand colors in the terminal (24-bit ANSI). Off when piped, with NO_COLOR or TERM=dumb."""
    on = sys.stdout.isatty() and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"
    return (lambda s: f"\033[{code}m{s}\033[0m") if on else (lambda s: s)


BLUE, GREEN, RED, BOLD = _color("1;38;2;0;178;255"), _color("38;2;54;179;126"), _color("38;2;229;56;77"), _color("1")


def pick_lang():
    if "--lang" in sys.argv:
        i = sys.argv.index("--lang")
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1][:2].lower()
    return (os.environ.get("LANG") or "en")[:2].lower()


def main():
    data = json.loads((pathlib.Path(__file__).parent / "questions.json").read_text(encoding="utf-8"))
    lang = pick_lang()
    T = data.get(lang, data["en"])
    qs = T["questions"]
    piped = not sys.stdin.isatty()

    print(f"\n{BLUE(T['title'])}\n{T['intro'].format(n=len(qs))}\n")
    score = 0
    for n, item in enumerate(qs, 1):
        print(BOLD(f"{n}. {item['q']}"))
        for letter, opt in zip(LETTERS, item["options"]):
            print(f"   {letter}) {opt}")
        while True:
            try:
                raw = input(T["prompt"])
            except EOFError:
                print(f"\n\n{T['score'].format(s=score, n=len(qs))}")
                return 0
            if piped:
                print(raw)  # show the answer that came from stdin
            choice = raw.strip().lower()[:1]
            if choice.isdigit() and 1 <= int(choice) <= 4:
                choice = LETTERS[int(choice) - 1]
            if choice and choice in LETTERS:
                break
            print(T["invalid"])
        right = LETTERS[item["answer"]]
        if choice == right:
            score += 1
            print(f"   {GREEN(T['right'])} {item['why']}\n")
        else:
            print(f"   {RED(T['wrong'].format(a=right))} {item['why']}\n")

    print(BLUE(T["score"].format(s=score, n=len(qs))))
    print(T["score_note"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
