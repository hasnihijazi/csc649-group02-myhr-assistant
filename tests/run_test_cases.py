"""Run the chatbot test cases in tests/test_cases.csv and write a results table.

Run from the project root:
    python -m tests.run_test_cases --label after --delay 5

--delay waits between messages, so the Gemini free tier (15 requests a
minute) is not used up and the answers really come from the model.

Output (in tests/results/):
    <label>.csv  one row per test: input, expected, actual answer, PASS/FAIL
    <label>.md   the same table plus a summary per test type, for the slides

Test types follow the Class 4 guide: Intent Accuracy, Response Relevance,
Context Retention, Sentiment Analysis, Task Completion and UX, plus Edge Case.

Multi-turn tests put the turns in one cell, separated by " >> ".
They are sent one after another, like a user typing in the app. If
get_answer() accepts a `history` argument, the earlier turns are passed in.

The Check column holds simple rules, separated by ";". All must hold:
    kw:a|b        answer contains every keyword (ignores upper/lower case)
    any:a|b       answer contains at least one keyword
    not_kw:a|b    answer contains none of the keywords
    mode:x        answer mode is x (llm, dataset, out_of_scope, legal_referral...)
    not:x         answer mode is not x
    lang:ms|en    answer is in that language
    maxsent:n     answer has at most n sentences
    ref           answer cites a section of the Act or another law
"""

from __future__ import annotations

import argparse
import csv
import inspect
import re
import time
from collections import Counter
from pathlib import Path

from src.chatbot import detect_language, get_answer

HERE = Path(__file__).parent
CASES_FILE = HERE / "test_cases.csv"
RESULTS_DIR = HERE / "results"
TYPES = [
    "Intent Accuracy", "Response Relevance", "Context Retention",
    "Sentiment Analysis", "Task Completion", "UX", "Edge Case",
]
REFERENCE = re.compile(
    r"seksyen|section|rujukan|reference|perintah|peraturan|akta|act\b|ordinan",
    re.IGNORECASE,
)
SUPPORTS_HISTORY = "history" in inspect.signature(get_answer).parameters


def count_sentences(text: str) -> int:
    # Leave out the "(Rujukan: Seksyen 60A)" line and decimal points like "1.5".
    body = re.sub(r"\([^)]*\)", "", text)
    body = re.sub(r"(\d)\.(\d)", r"\1\2", body)
    return len([s for s in re.split(r"[.!?]+", body) if len(s.strip()) > 2])


def check(rules: str, answer) -> list[str]:
    """Return the rules that the answer breaks (empty list = PASS)."""
    text = answer.text.lower()
    broken = []
    for rule in filter(None, (r.strip() for r in rules.split(";"))):
        name, _, value = rule.partition(":")
        words = [w.lower() for w in value.split("|")]
        ok = {
            "kw": lambda: all(w in text for w in words),
            "any": lambda: any(w in text for w in words),
            "not_kw": lambda: not any(w in text for w in words),
            "mode": lambda: answer.mode == value,
            "not": lambda: answer.mode != value,
            "lang": lambda: detect_language(answer.text) == value,
            "maxsent": lambda: count_sentences(answer.text) <= int(value),
            "ref": lambda: bool(REFERENCE.search(answer.text)),
        }[name]()
        if not ok:
            broken.append(rule)
    return broken


def run_case(case: dict, delay: float = 0.0) -> dict:
    turns = [t.strip() for t in case["User_Input"].split(">>")]
    history: list[dict] = []
    seconds = 0.0
    for turn in turns:
        time.sleep(delay)
        start = time.perf_counter()
        if SUPPORTS_HISTORY:
            answer = get_answer(turn, history=history)
        else:
            answer = get_answer(turn)
        seconds += time.perf_counter() - start
        history += [
            {"role": "user", "text": turn},
            {"role": "assistant", "text": answer.text},
        ]
    broken = check(case["Check"], answer)
    return {
        **case,
        "Actual_Output": " ".join(answer.text.split()),
        "Mode": answer.mode,
        "Seconds": f"{seconds:.1f}",
        "Result": "FAIL" if broken else "PASS",
        "Broken_Rules": "; ".join(broken),
    }


def summary(results: list[dict]) -> list[tuple[str, int, int]]:
    passed = Counter(r["Test_Type"] for r in results if r["Result"] == "PASS")
    total = Counter(r["Test_Type"] for r in results)
    return [(t, passed[t], total[t]) for t in TYPES if total[t]]


def write_markdown(path: Path, label: str, results: list[dict]) -> None:
    cell = lambda s: s.replace("|", "/").replace("\n", " ")  # noqa: E731
    lines = [
        f"# Chatbot test results: {label}",
        "",
        f"History passed to get_answer(): {'yes' if SUPPORTS_HISTORY else 'no'}",
        "",
        "| Test ID | Type | User input | Expected output | Actual output | Pass/Fail | Notes |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        actual = r["Actual_Output"]
        actual = actual if len(actual) <= 220 else actual[:217] + "..."
        notes = r["Notes"] + (f" (failed: {r['Broken_Rules']})" if r["Broken_Rules"] else "")
        lines.append(
            f"| {r['Test_ID']} | {r['Test_Type']} | {cell(r['User_Input'])} | "
            f"{cell(r['Expected_Output'])} | [{r['Mode']}] {cell(actual)} | "
            f"**{r['Result']}** | {cell(notes)} |"
        )
    lines += ["", "## Summary", "", "| Test type | Passed | Failed | Score |", "|---|---|---|---|"]
    for t, p, n in summary(results):
        lines.append(f"| {t} | {p} | {n - p} | {p / n:.0%} |")
    p = sum(r["Result"] == "PASS" for r in results)
    lines += [
        f"| **All** | **{p}** | **{len(results) - p}** | **{p / len(results):.0%}** |",
        "",
        "Task Completion Rate = (tasks completed / tasks attempted) x 100.",
        "UX peer-review scores (1-5) are recorded separately in tests/ux_peer_review.md.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--label", default="results", help="name of the output files")
    parser.add_argument("--delay", type=float, default=0.0,
                        help="seconds to wait before each message (API rate limit)")
    parser.add_argument("--ids", default="",
                        help="run only these tests, e.g. TC23,TC24 (default: all)")
    args = parser.parse_args()

    cases = list(csv.DictReader(open(CASES_FILE, encoding="utf-8")))
    if args.ids:
        wanted = set(args.ids.split(","))
        cases = [c for c in cases if c["Test_ID"] in wanted]
    results = []
    for case in cases:
        r = run_case(case, args.delay)
        results.append(r)
        print(f"{r['Test_ID']} {r['Result']:4} [{r['Mode']}] {r['Actual_Output'][:90]}")

    RESULTS_DIR.mkdir(exist_ok=True)
    with open(RESULTS_DIR / f"{args.label}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    write_markdown(RESULTS_DIR / f"{args.label}.md", args.label, results)

    print()
    for t, p, n in summary(results):
        print(f"{t:20} {p}/{n} = {p / n:.0%}")
    p = sum(r["Result"] == "PASS" for r in results)
    print(f"{'All':20} {p}/{len(results)} = {p / len(results):.0%}")
    print(f"Saved tests/results/{args.label}.csv and .md")


if __name__ == "__main__":
    main()
