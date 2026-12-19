#!/usr/bin/env python3
"""Run the behavioural evals in evals/evals.json against the skill, by hand.

NOT a merge gate. Each run calls the Claude API and costs money. A second
model grades the answer against expected_output; that grader can be wrong, so
read the low scores yourself before acting on them.

    pip install anthropic==2.23.0
    ant auth login            # or set ANTHROPIC_API_KEY
    python3 scripts/run_evals.py --ids 74-81 --out eval-results.json

The skill (SKILL.md plus every references/ file) goes in the system prompt,
cached. The answering model has no web access here, so answers that would
fetch a gazette are graded on whether they say what must be fetched, not on
the fetched figure.
"""
import argparse
import json
import pathlib
import sys

import anthropic

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "za-labour-law-advisor"
CRITERIA = ["legal_accuracy", "citations", "evidence_handling", "calculations", "qualifications"]
GRADER_SYSTEM = (
    "You grade an answer from a South African labour-law skill against the expected "
    "behaviour written by its maintainer. Score each criterion 0-5 (5 = fully meets the "
    "expected behaviour, 0 = contradicts it or is wrong in law). Mark a criterion 5 when "
    "the expected behaviour does not touch it. 'qualifications' covers flagging open points, "
    "unverified figures and the closing not-legal-advice line. List every concrete error."
)
SCHEMA = {
    "type": "object",
    "properties": {
        **{c: {"type": "integer"} for c in CRITERIA},
        "errors": {"type": "array", "items": {"type": "string"}},
        "verdict": {"type": "string", "enum": ["pass", "partial", "fail"]},
    },
    "required": CRITERIA + ["errors", "verdict"],
    "additionalProperties": False,
}


def skill_text() -> str:
    parts = [(SKILL / "SKILL.md").read_text(encoding="utf-8")]
    for f in sorted((SKILL / "references").glob("*.md")):
        parts.append(f"\n\n===== references/{f.name} =====\n\n" + f.read_text(encoding="utf-8"))
    return "".join(parts)


def parse_ids(spec: str | None, n: int) -> list[int]:
    if not spec:
        return list(range(1, n + 1))
    out = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


def text_of(msg) -> str:
    return "".join(b.text for b in msg.content if b.type == "text")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", help="e.g. 1-10,74,80")
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--out", default="eval-results.json")
    a = ap.parse_args()

    evals = json.loads((ROOT / "evals" / "evals.json").read_text(encoding="utf-8"))["evals"]
    by_id = {e["id"]: e for e in evals}
    client = anthropic.Anthropic()
    system = [{"type": "text", "text": skill_text(), "cache_control": {"type": "ephemeral"}}]
    results = []
    for i in parse_ids(a.ids, len(evals)):
        e = by_id[i]
        with client.beta.messages.stream(
            model=a.model, max_tokens=64000, system=system,
            output_config={"effort": a.effort},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            messages=[{"role": "user", "content": e["prompt"]}],
        ) as stream:
            ans = stream.get_final_message()
        if ans.stop_reason == "refusal":
            results.append({"id": i, "verdict": "refused", "errors": ["answer refused"]})
            print(f"{i:>3} refused")
            continue
        answer = text_of(ans)
        grade = client.beta.messages.create(
            model=a.model, max_tokens=16000, system=GRADER_SYSTEM,
            output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            messages=[{"role": "user", "content":
                       f"<prompt>\n{e['prompt']}\n</prompt>\n<expected>\n{e['expected_output']}\n</expected>\n<answer>\n{answer}\n</answer>"}],
        )
        if grade.stop_reason == "refusal":
            g = {"verdict": "ungraded", "errors": ["grader refused"]}
        else:
            g = json.loads(text_of(grade))
        g.update(id=i, adversarial=bool(e.get("adversarial")), answer=answer)
        results.append(g)
        print(f"{i:>3} {g['verdict']:<8} " + " ".join(f"{c[:4]}={g.get(c, '-')}" for c in CRITERIA))
    pathlib.Path(a.out).write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    fails = [r["id"] for r in results if r.get("verdict") != "pass"]
    print(f"\n{len(results) - len(fails)}/{len(results)} pass; not pass: {fails or 'none'}; written to {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
