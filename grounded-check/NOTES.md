# Notes

## How I checked my own work

I wrote the policy and the seven cases first, with the verdict I expected for every claim, then built the checker until they matched. `python -m unittest` runs all of them.

That is a small sample, and I tuned the thresholds by hand against it. The checker can be right on these seven and still be wrong on text I did not think of. Treat the numbers as "works on these examples", not "accurate".

## Where it gets it wrong

- **Paraphrases.** It matches words, not meaning. "You'll get your money back within five business days" is correct, but the policy says "refund", so the checker reports `PARTIAL`. Case 7 shows this, and the test for it is marked as an expected failure.
- **Several facts in one sentence.** Each sentence gets one verdict. "Items can be returned within 14 days and refunds are instant" is judged as a whole, so a wrong second half can be hidden by a right first half or show up only as `PARTIAL`.
- **Facts spread over two sentences.** A claim that needs two document sentences combined will only be compared with one.
- **Units and rounding.** "Two weeks" does not match "14 days", and "a week" does not match "5 business days".
- **Hedges.** "Usually 14 days" and "exactly 14 days" look the same to it.
- **Negation is blunt.** Any sentence with `not`, `no`, `never` and so on counts as negative. A document sentence that mixes a rule and an exception can cause a false `CONTRADICTED`.
- **The opposite-words list is tiny.** It only knows about eight pairs. "Refunds are issued instantly" is flagged `UNSUPPORTED`, not `CONTRADICTED`, because the checker does not know "instantly" conflicts with "within 5 business days".
- **Required facts are matched the same way,** so a required fact phrased very differently from the answer is reported as left out.
- **Sentence splitting is simple.** Abbreviations such as "e.g." can split a sentence in the wrong place.

## What I would change first

Add an optional second opinion from a language model for the cases the word matcher is unsure about, which means anything it marks `PARTIAL`. That would fix paraphrases, and the word-based checker would stay as the free, offline baseline. I would also build a larger labelled set of answers first, so I could measure whether the change helps instead of guessing.

## Built with

Built with an AI coding assistant. I wrote the cases, reviewed the rules, and checked the output against what I expected.
