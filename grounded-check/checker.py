#!/usr/bin/env python3
"""Grounded or not: which claims in an AI answer does a reference document support?

No dependencies, Python 3.8+.

    python checker.py                       run every example case in cases/
    python checker.py policy.txt answer.txt check one answer against one document
"""
import argparse
import glob
import json
import os
import re
import sys

# ---- verdicts -------------------------------------------------------------
SUPPORTED, PARTIAL, CONTRADICTED, UNSUPPORTED, NO_CLAIM = (
    "SUPPORTED", "PARTIAL", "CONTRADICTED", "UNSUPPORTED", "NO_CLAIM")
GROUNDED, MIXED, NOT_GROUNDED, NO_CLAIMS = "GROUNDED", "MIXED", "NOT_GROUNDED", "NO_CLAIMS"

# ---- thresholds: share of a claim's content words found in one document sentence
RELATED = 0.6      # at least this: the sentence is about the same thing as the claim
SUPPORT = 0.8      # at least this: the claim is essentially in the document
PARTIAL_MIN = 0.4  # between this and SUPPORT: part of the claim is in the document
EPS = 1e-9

STOPWORDS = set("""a an the of to by is are was were be been being can could will would shall should may
might you your yours we our ours us it its for in on at as and or if they them their this that these
those with from do does did so also any all i me my just than then but about""".split())
NEGATIONS = {"not", "no", "never", "cannot", "without", "unable", "neither", "nor"}
NUMBER_WORDS = {w: str(i) for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split()) if w != "one"}
NUMBER_WORDS.update(fourteen="14", thirty="30", sixty="60", ninety="90")
OPPOSITES = [("free", "paid"), ("free", "charged"), ("allowed", "prohibited"), ("before", "after"),
             ("increase", "decrease"), ("include", "exclude"), ("open", "closed"),
             ("available", "unavailable")]
SMALLTALK = re.compile(r"^(hi|hello|hey|thanks|thank you|sure|of course|happy to help|hope this helps|"
                       r"let me know|is there anything)\b", re.I)


def stem(w):
    """Crude suffix stripping so 'returned', 'returns' and 'return' match."""
    for suf in ("able", "ing", "ed", "s"):
        if w.endswith(suf) and len(w) > len(suf) + 2 and not (suf == "s" and w.endswith("ss")):
            w = w[:-len(suf)]
            if suf in ("ing", "ed") and w[-1] == w[-2] and w[-1] not in "aeious":
                w = w[:-1]  # shipping -> shipp -> ship
            return w
    return w


OPPOSITE_STEMS = [(stem(a), stem(b)) for a, b in OPPOSITES]


def analyse(text):
    """Return (content words {stem: original}, numbers, has_negation)."""
    words, nums, neg = {}, set(), False
    for tok in re.findall(r"\d+(?:\.\d+)?|[a-z]+(?:'[a-z]+)?", text.lower()):
        if tok[0].isdigit():
            nums.add(tok)
        elif tok.endswith("n't") or tok in NEGATIONS:
            neg = True
        else:
            tok = re.sub(r"'(ll|re|ve|d|s)$", "", tok)
            if tok in NUMBER_WORDS:
                nums.add(NUMBER_WORDS[tok])
            elif tok not in STOPWORDS:
                words.setdefault(stem(tok), tok)
    return words, nums, neg


def split_claims(text):
    """One claim per sentence, semicolon-separated clause, or line."""
    parts = re.split(r"(?<=[.!?])\s+|\n+|;\s*", text.strip())
    parts = [re.sub(r"^(?:[-*\u2022]|\d+[.)])\s+", "", p.strip()) for p in parts]
    return [p for p in parts if p]


def coverage(claim_words, sentence_words):
    return len(set(claim_words) & set(sentence_words)) / len(claim_words) if claim_words else 0.0


def conflict(cw, cn, cneg, sw, sn, sneg, numbers=True):
    """Why a document sentence contradicts the claim, or None."""
    if numbers and cn and sn and not cn <= sn:
        return "number differs: answer says %s, document says %s" % (
            ", ".join(sorted(cn - sn)), ", ".join(sorted(sn)))
    if cneg != sneg:
        return ("the document negates this" if sneg
                else "the answer negates something the document states")
    for a, b in OPPOSITE_STEMS:
        for x, y in ((a, b), (b, a)):
            if x in cw and y in sw and x not in sw:
                return "opposite wording: answer says '%s', document says '%s'" % (cw[x], sw[y])
    return None


def judge(claim, ref):
    """Verdict for one claim against analysed reference sentences."""
    out = dict(claim=claim, verdict=None, evidence=None, reason="", score=0.0)
    if claim.rstrip().endswith("?") or SMALLTALK.match(claim):
        return dict(out, verdict=NO_CLAIM, reason="greeting or question, nothing to verify")
    cw, cn, cneg = analyse(claim)
    if not cw and not cn:
        return dict(out, verdict=NO_CLAIM, reason="no checkable content")
    scored = [(coverage(cw, sw), s, sw, sn, sneg) for s, sw, sn, sneg in ref]
    best = max(scored, key=lambda t: t[0], default=(0.0, None, {}, set(), False))
    out["score"] = round(best[0], 2)

    # Numbers are compared only with the single best-matching sentence.
    # Negation and opposite words are checked against every related sentence,
    # so an exception ("Sale items cannot be returned") can overrule a general rule.
    for cov, s, sw, sn, sneg in scored:
        if cov >= RELATED - EPS:
            why = conflict(cw, cn, cneg, sw, sn, sneg, numbers=(s == best[1]))
            if why:
                return dict(out, verdict=CONTRADICTED, evidence=s, reason=why, score=round(cov, 2))

    cov, s, sw, sn, _ = best
    if cov >= SUPPORT - EPS:
        if cn and not cn <= sn:
            return dict(out, verdict=PARTIAL, evidence=s, reason="number not found in the document")
        return dict(out, verdict=SUPPORTED, evidence=s)
    if cov >= PARTIAL_MIN - EPS:
        absent = [cw[k] for k in cw if k not in sw]
        return dict(out, verdict=PARTIAL, evidence=s, reason="not in the document: " + ", ".join(absent))
    return dict(out, verdict=UNSUPPORTED, reason="nothing in the document backs this")


def check(reference, answer, required=()):
    """Check an answer against a reference text.

    Returns {"claims": [...], "overall": str, "missing": [required facts the answer left out]}.
    """
    ref = [(s,) + analyse(s) for s in split_claims(reference)]
    claims = [judge(c, ref) for c in split_claims(answer)]
    real = [c for c in claims if c["verdict"] != NO_CLAIM]
    n_sup = sum(c["verdict"] == SUPPORTED for c in real)
    n_par = sum(c["verdict"] == PARTIAL for c in real)
    if not real:
        overall = NO_CLAIMS
    elif n_sup == len(real):
        overall = GROUNDED
    elif n_sup == 0 and n_par == 0:
        overall = NOT_GROUNDED
    else:
        overall = MIXED

    stated = [analyse(c["claim"]) for c in real if c["verdict"] in (SUPPORTED, PARTIAL)]
    missing = []
    for fact in required:
        fw, fn, _ = analyse(fact)
        if not any(fw and coverage(fw, cw) >= RELATED - EPS and fn <= cn for cw, cn, _ in stated):
            missing.append(fact)
    return {"claims": claims, "overall": overall, "missing": missing}


# ---- command line ---------------------------------------------------------
class Style:
    def __init__(self):
        on = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
        self.c = {SUPPORTED: "32", PARTIAL: "33", CONTRADICTED: "31", UNSUPPORTED: "31",
                  NO_CLAIM: "90", "dim": "90", "bold": "1"} if on else {}

    def __call__(self, kind, text):
        return "\033[%sm%s\033[0m" % (self.c[kind], text) if kind in self.c else text


ICON = {SUPPORTED: "\u2713", PARTIAL: "\u25d0", CONTRADICTED: "\u2717", UNSUPPORTED: "\u2717", NO_CLAIM: "-"}


def show(result, st):
    for c in result["claims"]:
        v = c["verdict"]
        print("  %s %-13s %s" % (st(v, ICON[v]), st(v, v), c["claim"]))
        if c["evidence"]:
            print(st("dim", "      \u21b3 document: " + c["evidence"]))
        if c["reason"] and v != SUPPORTED:
            print(st("dim", "      \u21b3 " + c["reason"]))
    print("  Overall: " + st("bold", result["overall"]))
    if result["missing"]:
        print("  Left out: " + "; ".join(result["missing"]))


def load_cases(folder):
    cases = []
    for path in sorted(glob.glob(os.path.join(folder, "*.json"))):
        with open(path, encoding="utf-8") as f:
            cases.append(json.load(f))
    return cases


def matches(result, expect):
    return ([c["verdict"] for c in result["claims"]] == expect["claims"]
            and result["overall"] == expect["overall"]
            and result["missing"] == expect.get("missing", []))


def demo(here, st):
    with open(os.path.join(here, "policy.txt"), encoding="utf-8") as f:
        policy = f.read()
    print(st("bold", "Reference policy"))
    print("\n".join("  " + l for l in policy.strip().splitlines()))
    ok = known = 0
    cases = load_cases(os.path.join(here, "cases"))
    for i, case in enumerate(cases, 1):
        r = check(policy, case["answer"], case.get("required_facts", []))
        print("\n%s  %s" % (st("bold", "Case %d" % i), case["title"]))
        print(st("dim", "  Q: " + case["question"]))
        show(r, st)
        if matches(r, case["expect"]):
            ok += 1
            print(st(SUPPORTED, "  matches what I expected"))
        elif case.get("known_failure"):
            known += 1
            print(st(PARTIAL, "  known gap: " + case["why"]))
        else:
            print(st(CONTRADICTED, "  UNEXPECTED: does not match the expected verdicts"))
    bad = len(cases) - ok - known
    print("\n%d cases: %d as expected, %d known gap, %d unexpected" % (len(cases), ok, known, bad))
    return 1 if bad else 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    if os.name == "nt":
        os.system("")  # lets Windows terminals show colours
    p = argparse.ArgumentParser(description="Check which claims in an AI answer a reference document supports.")
    p.add_argument("reference", nargs="?", help="reference document (text file)")
    p.add_argument("answer", nargs="?", help="AI answer to check (text file)")
    p.add_argument("--required", metavar="FILE", help="facts the answer should include, one per line")
    p.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = p.parse_args(argv)
    st = Style()
    if not args.reference and not args.answer:
        return demo(os.path.dirname(os.path.abspath(__file__)), st)
    if not (args.reference and args.answer):
        p.error("give both a reference file and an answer file, or neither to run the demo")
    read = lambda path: open(path, encoding="utf-8").read()
    required = [l.strip() for l in read(args.required).splitlines() if l.strip()] if args.required else []
    result = check(read(args.reference), read(args.answer), required)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        show(result, st)
    return 0 if result["overall"] == GROUNDED else 1


if __name__ == "__main__":
    sys.exit(main())
