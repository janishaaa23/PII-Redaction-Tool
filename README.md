# PII Redaction Tool

A Python-based PII (Personally Identifiable Information) detection and redaction tool for Microsoft Word (`.docx`) documents.

The tool detects sensitive personal information using a combination of **regular expressions, validation algorithms, and spaCy Named Entity Recognition (NER)**, then replaces detected PII with consistent synthetic values.

## Features

- Detects and redacts 9 PII categories
- Supports Microsoft Word `.docx` files
- Processes both document paragraphs and table cells
- Uses regex-based detection for structured PII
- Uses spaCy NER for person and organization detection
- Validates IPv4 addresses before redaction
- Uses Luhn algorithm to validate credit card numbers
- Generates consistent synthetic replacements
- Generates a JSON detection report
- Preserves the original input file by creating a separate redacted output file

## PII Categories Detected

| PII Type | Detection Method | Validation / Filtering |
|---|---|---|
| PERSON | spaCy NER | Name-format filtering |
| EMAIL | Regular Expression | Email format |
| PHONE | Regular Expression | Indian phone-number formats |
| ORG | spaCy NER | Organization-name filtering |
| ADDRESS | Regular Expression | Address pattern matching |
| DOB | Regular Expression | Date-of-birth context |
| IP_ADDRESS | Regular Expression | IPv4 validation |
| SSN | Regular Expression | SSN format |
| CREDIT_CARD | Regular Expression | Luhn algorithm |

## Technology Stack

- Python
- spaCy
- python-docx
- Regular Expressions (`re`)
- JSON
- Luhn validation algorithm

## Results

The tool was executed successfully on the provided DOCX document.

| PII Type | Detected Occurrences |
|---|---:|
| PERSON | 254 |
| ORG | 317 |
| ADDRESS | 45 |
| EMAIL | 68 |
| PHONE | 24 |
| DOB | 0 |
| IP_ADDRESS | 0 |
| SSN | 0 |
| CREDIT_CARD | 0 |
| **Total** | **708** |

The output document was successfully generated as `redacted_output.docx`, along with the `detection_report.json` report.

Additional detector tests confirmed that DOB, IPv4, SSN, and credit-card detection work correctly.

## Repository Contents

- `redaction.py` — Main PII detection and redaction script
- `requirements.txt` — Python dependencies
- `README.md` — Project documentation
- `detection_report.json` — Detection statistics generated during execution

## Project Structure

```text
PII-Redaction-Tool/
├── redaction.py
├── requirements.txt
├── README.md
└── detection_report.json
