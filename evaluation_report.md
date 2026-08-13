# PII Redaction Tool - Evaluation Report

## 1. Objective

The objective of this evaluation is to measure the performance of the PII Redaction Tool in detecting personally identifiable information (PII) and avoiding unnecessary redaction of non-PII content.

The evaluation measures:

- Precision
- Recall
- Accuracy

The evaluation also reports the number of True Positives (TP), True Negatives (TN), False Positives (FP), and False Negatives (FN).

---

## 2. Evaluation Methodology

A controlled evaluation dataset was created containing examples representing all PII categories required by the assignment.

The positive test set contained one example for each required PII category:

1. Full Name
2. Email Address
3. Phone Number
4. Company / Organization Name
5. Physical / Mailing Address
6. Social Security Number (SSN)
7. Credit Card Number
8. Date of Birth
9. IP Address

This resulted in a total of **9 positive test cases**.

A negative test set was also created containing examples that should not be classified as PII:

1. Order Number
2. Ticket Number
3. Offer Price
4. Normal Date
5. Normal Number

This resulted in a total of **5 negative test cases**.

The detector output was compared against the expected classification for each test case.

---

## 3. Confusion Matrix

The evaluation produced the following results:

| Classification | Count |
|---|---:|
| True Positives (TP) | 9 |
| True Negatives (TN) | 5 |
| False Positives (FP) | 0 |
| False Negatives (FN) | 0 |
| Total Test Cases | 14 |

### Interpretation

- **True Positive:** A PII value was correctly detected.
- **True Negative:** A non-PII value was correctly left unchanged.
- **False Positive:** A value that was not PII was incorrectly detected.
- **False Negative:** A PII value was present but was not detected.

The tool correctly detected all 9 positive cases and correctly left all 5 negative cases unchanged.

---

## 4. Precision

Precision measures the proportion of detected PII instances that were actually PII.

### Formula

```text
Precision = TP / (TP + FP)