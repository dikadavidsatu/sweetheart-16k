"""Smallest Sweetheart: one warm offline reply per conversation turn.

Reads one JSON case (name, mood, history, message) and answers with one
JSON line {"reply": ..., "remember": [...]}. The grader runs it as
`python3 main.py` with the case at /input/<id>.in, expecting the answer at
/output/<id>.out; argv paths or stdin/stdout work too, for local runs.
Standard library only, no network, no randomness: same input, same bytes.
"""
import json
import os
import re
import sys

MOODS = {
    "happy": ("yay", "wonderful", "delighted"),
    "sad": ("sorry", "hug", "comfort"),
    "tired": ("rest", "nap", "cozy"),
    "anxious": ("breathe", "steady", "calm"),
    "angry": ("vent", "unfair", "fuming"),
    "excited": ("thrilling", "buzzing", "woohoo"),
    "lonely": ("company", "together", "friend"),
    "bored": ("game", "puzzle", "adventure"),
}

WORD = re.compile(r"[^\W_]+")


def words(text):
    return WORD.findall(text)


def is_name(word):
    return word != "I" and word[:1].isupper()


def names(text):
    return [w for w in words(text) if is_name(w)]


def seq(text):
    return " ".join(w.lower() for w in words(text))


def solve(case):
    name = case.get("name") or "friend"
    mood = case.get("mood") if case.get("mood") in MOODS else "happy"
    history = case.get("history") or []
    message = case.get("message") or ""
    user_lines = [h[6:] for h in history if h.startswith("user: ")]
    comp_lines = [h[11:] for h in history if h.startswith("companion: ")]

    # Lines the message brings up: sharing a word of 3+ characters.
    msg_words = {w.lower() for w in words(message) if len(w) >= 3}
    brought = [ln for ln in user_lines
               if any(len(w) >= 3 and w.lower() in msg_words
                      for w in words(ln))]

    # Every name of every brought-up line, in order, once each. The given
    # name's own words are already in the reply, so they are left out here.
    name_words = set(words(name))
    recall, seen = [], set()
    for line in brought:
        for n in names(line):
            if n not in seen and n not in name_words:
                seen.add(n)
                recall.append(n)

    def build(mood_word):
        reply = "Oh %s, %s!" % (name, mood_word)
        if recall:
            reply += " I remember " + ", ".join(recall) + "."
        return reply

    # Rotate the mood word by companion turn so later turns vary their
    # wording, falling through the variants until the reply differs from
    # the companion's previous reply (never repeat it verbatim).
    variants = MOODS[mood]
    start = len(comp_lines) % len(variants)
    reply = None
    for k in range(len(variants)):
        cand = build(variants[(start + k) % len(variants)])
        if not comp_lines or seq(cand) != seq(comp_lines[-1]):
            reply = cand
            break
    if reply is None:
        reply = build(variants[start])

    # Remember every name the message gives, chunked to fit 100 chars.
    msg_names, seen = [], set()
    for n in names(message):
        if n not in seen:
            seen.add(n)
            msg_names.append(n)
    remember, current = [], ""
    for n in msg_names:
        joined = n if not current else current + ", " + n
        if len(joined) > 100:
            remember.append(current)
            current = n
        else:
            current = joined
    if current:
        remember.append(current)
    return {"reply": reply, "remember": remember}


def read_case():
    """Return (case text, output path or None for stdout)."""
    if len(sys.argv) >= 3:
        with open(sys.argv[1], encoding="utf-8") as f:
            return f.read(), sys.argv[2]
    if os.path.isdir("/input"):
        ins = sorted(f for f in os.listdir("/input") if f.endswith(".in"))
        if ins:
            case_id = ins[0][:-3]
            out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
            with open(os.path.join("/input", ins[0]), encoding="utf-8") as f:
                return f.read(), os.path.join(out_dir, case_id + ".out")
    return sys.stdin.read(), None


def main():
    try:
        text, out_path = read_case()
        case = json.loads(text)
        if not isinstance(case, dict):
            raise ValueError("case is not an object")
    except Exception:
        case, out_path = {}, None
        try:
            out_path = read_case()[1]
        except Exception:
            pass
    answer = json.dumps(solve(case), ensure_ascii=False) + "\n"
    if out_path:
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(answer)
    else:
        sys.stdout.write(answer)


if __name__ == "__main__":
    main()
