"""Evaluate eligibility-clause screening using keywords and TensorFlow."""
import argparse
import json
import re

from auditor import ROOT

KEYWORDS = re.compile(r"\b(cgpa|backlogs?|eligible|eligibility|graduat(?:e|es|ion)|branches|aggregate)\b", re.I)


def scores(expected, predicted):
    tp = sum(a == b == 1 for a, b in zip(expected, predicted))
    fp = sum(a == 0 and b == 1 for a, b in zip(expected, predicted))
    fn = sum(a == 1 and b == 0 for a, b in zip(expected, predicted))
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    return {"precision": precision, "recall": recall, "missed_clauses": fn,
            "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keywords-only", action="store_true")
    parser.add_argument("--save", help="Optional output path ending in .keras")
    args = parser.parse_args()
    corpus = json.loads((ROOT / "data" / "clauses.json").read_text(encoding="utf-8"))
    train, test = corpus["train"], corpus["test"]
    expected = [label for _, label in test]
    report = {"dataset": "Synthetic clause-screening examples",
              "training_examples": len(train), "test_examples": len(test),
              "keywords": scores(expected, [int(bool(KEYWORDS.search(text))) for text, _ in test])}
    if not args.keywords_only:
        import tensorflow as tf

        tf.keras.utils.set_random_seed(42)
        inputs = tf.constant([text for text, _ in train])
        labels = tf.constant([label for _, label in train], dtype=tf.float32)
        vectorizer = tf.keras.layers.TextVectorization(max_tokens=1000, output_sequence_length=24)
        vectorizer.adapt(inputs)
        model = tf.keras.Sequential([
            tf.keras.Input(shape=(), dtype=tf.string),
            vectorizer,
            tf.keras.layers.Embedding(1000, 16, mask_zero=True),
            tf.keras.layers.GlobalAveragePooling1D(),
            tf.keras.layers.Dense(1, activation="sigmoid"),
        ])
        model.compile(optimizer="adam", loss="binary_crossentropy")
        model.fit(inputs, labels, batch_size=4, epochs=20, verbose=0)
        probabilities = model.predict(tf.constant([text for text, _ in test]), verbose=0).ravel()
        predicted = [int(probability >= 0.5) for probability in probabilities]
        report["tensorflow"] = scores(expected, predicted)
        report["tensorflow_errors"] = [
            {"clause": text, "expected": label, "predicted": prediction}
            for (text, label), prediction in zip(test, predicted) if label != prediction
        ]
        if args.save:
            model.save(args.save)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

