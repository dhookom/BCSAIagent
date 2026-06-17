"""Classifier evaluation and optional LLM-as-a-judge scoring."""

from collections import Counter

from banking_support.agents.classifier import classify_message
from banking_support.evaluation.test_cases import CLASSIFICATION_TEST_CASES
from banking_support.schemas import ClassificationCategory


def evaluate_classifier() -> dict:
    """Run labeled test cases through the classifier and compute accuracy metrics.

    Returns:
        dict: Evaluation summary including accuracy and confusion matrix data.

    Side effects:
        May call the OpenAI API for messages that do not match rule-based routing.
    """
    total = len(CLASSIFICATION_TEST_CASES)
    correct = 0
    confusion: Counter[tuple[ClassificationCategory, ClassificationCategory]] = Counter()
    misclassified: list[dict[str, str]] = []

    for message, expected in CLASSIFICATION_TEST_CASES:
        prediction = classify_message(message)
        predicted_category = prediction.category
        confusion[(expected, predicted_category)] += 1

        if predicted_category == expected:
            correct += 1
        else:
            misclassified.append(
                {
                    "message": message,
                    "expected": expected,
                    "predicted": predicted_category,
                    "reasoning": prediction.reasoning,
                }
            )

    accuracy = (correct / total) * 100 if total else 0.0
    return {
        "total_test_cases": total,
        "correct_classifications": correct,
        "incorrect_classifications": total - correct,
        "accuracy_percentage": round(accuracy, 2),
        "confusion_matrix": {
            f"{expected} -> {predicted}": count
            for (expected, predicted), count in confusion.items()
        },
        "misclassified": misclassified,
    }
