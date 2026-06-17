"""Labeled evaluation cases for classifier routing accuracy."""

from banking_support.schemas import ClassificationCategory

TestCase = tuple[str, ClassificationCategory]

CLASSIFICATION_TEST_CASES: list[TestCase] = [
    ("Thanks for resolving my credit card issue.", "Positive Feedback"),
    ("The service was excellent and quick.", "Positive Feedback"),
    ("My debit card replacement still hasn't arrived.", "Negative Feedback"),
    ("I am unhappy with the delay in my loan application.", "Negative Feedback"),
    ("Could you check the status of ticket 650932?", "Query"),
    ("What is happening with ticket #784521?", "Query"),
    ("What is your current mortgage interest rate?", "General/Other"),
    ("asdf123 this makes no sense", "General/Other"),
]
