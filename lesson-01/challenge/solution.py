"""Lesson 1 challenge: make the local model remember three facts by building the history.

The three facts:
  1. The lab host is portal.loopback.lab.
  2. Its TLS port is 8443.
  3. The maintenance window is Sunday at 03:00.

Your job: edit build_messages() below.
  - Put the three facts in EARLIER messages of the conversation (user messages,
    and the model's replies, like the "ok" in exp3-history/3-history.sh).
  - End with ONE final question that needs all three facts to be answered,
    WITHOUT repeating them (no host name, no port, no day in the question).

Then run:  make check
The check sends your messages to the local model (temperature 0) and tells you what passed.
"""


def build_messages():
    # TODO: add the history before the question.
    # Each message is {"role": "user" | "assistant", "content": "..."}.
    # Right now the model only gets the question, so it cannot know the answer.
    return [
        {"role": "user", "content": "What are the host name, the TLS port and the maintenance day of my lab?"},
    ]
