# Grounded or not

A support team's AI assistant answers customers from a policy document, and sometimes it adds things the policy never says. This checker takes a **reference document** and an **AI answer**, splits the answer into claims, and says which ones the document supports.

No dependencies. Python 3.8 or newer.

## Run it

**Windows: double-click `run.bat`.** It runs the 7 example cases, then the tests, and keeps the window open so you can read the results. If Python is missing, it tells you where to get it.

**Mac or Linux, or from a terminal:**

```bash
python checker.py                          # runs the 7 example cases and shows every verdict
python -m unittest -v                      # runs the tests
python checker.py policy.txt answer.txt    # checks your own answer against a document
```

On Windows, use `py` instead of `python` if `python` is not found.

Optional flags for file mode: `--required facts.txt` (one fact per line the answer should include) and `--json`. The exit code is 0 only if the whole answer is grounded.

## Example

Policy: *Items can be returned within 14 days of delivery. Return shipping is paid by the customer.*

Answer: *You can return items within 30 days. Return shipping is free.*

```
  ✗ CONTRADICTED  You can return items within 30 days.
      ↳ document: Items can be returned within 14 days of delivery.
      ↳ number differs: answer says 30, document says 14
  ✗ CONTRADICTED  Return shipping is free.
      ↳ document: Return shipping is paid by the customer.
      ↳ opposite wording: answer says 'free', document says 'paid'
  Overall: NOT_GROUNDED
```

## Verdicts

| Verdict | Meaning |
|---|---|
| `SUPPORTED` | A document sentence covers the claim, and any numbers match. |
| `PARTIAL` | Part of the claim is in the document, part is not (an extra detail, or a number it cannot find). |
| `CONTRADICTED` | The document talks about the same thing but disagrees: different number, negation, or opposite word. |
| `UNSUPPORTED` | Nothing in the document backs it. |
| `NO_CLAIM` | Greeting or question, so nothing to check. |

The whole answer is `GROUNDED` (all claims supported), `NOT_GROUNDED` (none supported or partial) or `MIXED`. Facts listed as required but never stated are reported as `missing`.

## How it works

1. Split the answer, and the document, into sentences.
2. Reduce each to its content words: lower-case, drop filler words, strip simple endings (`returned` and `returns` become `return`).
3. For each claim, find the document sentence that contains the largest share of the claim's content words.
4. Check the details that hallucinations usually change: numbers (`30` vs `14`, `five` vs `5`), negation (`can` vs `cannot`) and a short list of opposite words (`free`/`paid`).
5. Numbers are compared with the best-matching sentence only. Negation and opposites are checked against every related sentence, so an exception like *Sale items cannot be returned* overrules the general rule.
6. Decide: 80% or more of the words found is `SUPPORTED`, 40 to 80% is `PARTIAL`, below that is `UNSUPPORTED`. A conflict makes it `CONTRADICTED`.

The thresholds live at the top of `checker.py`.

## Files

```
run.bat           Windows: double-click to run the cases and the tests
checker.py        the checker (function check(), plus the command line)
policy.txt        the example reference document
cases/            7 cases I wrote, each with the verdicts I expect
test_checker.py   runs every case, plus unit tests for each rule
examples/         two sample answers for file mode
NOTES.md          where the checker gets it wrong, and what I would change
```

See [NOTES.md](NOTES.md) for the limits.
