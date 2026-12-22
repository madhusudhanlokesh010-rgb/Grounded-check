import os
import unittest

import checker

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "policy.txt"), encoding="utf-8") as f:
    POLICY = f.read()


def verdicts(answer, required=()):
    return [c["verdict"] for c in checker.check(POLICY, answer, required)["claims"]]


class ExampleCases(unittest.TestCase):
    """One test per file in cases/. The known-gap case is marked expectedFailure."""


def _make(case):
    def test(self):
        r = checker.check(POLICY, case["answer"], case.get("required_facts", []))
        self.assertEqual([c["verdict"] for c in r["claims"]], case["expect"]["claims"])
        self.assertEqual(r["overall"], case["expect"]["overall"])
        self.assertEqual(r["missing"], case["expect"].get("missing", []))
    return unittest.expectedFailure(test) if case.get("known_failure") else test


for _case in checker.load_cases(os.path.join(HERE, "cases")):
    setattr(ExampleCases, "test_" + _case["id"], _make(_case))


class Rules(unittest.TestCase):
    def test_wrong_number_is_contradicted(self):
        self.assertEqual(verdicts("Items can be returned within 30 days of delivery."), ["CONTRADICTED"])

    def test_number_words_match_digits(self):
        self.assertEqual(verdicts("Refunds are processed within five business days of receiving the item."),
                         ["SUPPORTED"])

    def test_exception_overrules_general_rule(self):
        self.assertEqual(verdicts("Sale items can be returned within 14 days."), ["CONTRADICTED"])

    def test_opposite_wording_is_contradicted(self):
        self.assertEqual(verdicts("Return shipping is free."), ["CONTRADICTED"])

    def test_greetings_and_questions_are_not_claims(self):
        self.assertEqual(verdicts("Hello! Anything else I can help with?"), ["NO_CLAIM", "NO_CLAIM"])

    def test_empty_answer_has_no_claims(self):
        self.assertEqual(checker.check(POLICY, "")["overall"], "NO_CLAIMS")

    def test_contradicted_fact_does_not_count_as_stated(self):
        r = checker.check(POLICY, "Return shipping is free.", ["Return shipping is paid by the customer"])
        self.assertEqual(r["missing"], ["Return shipping is paid by the customer"])


if __name__ == "__main__":
    unittest.main()
