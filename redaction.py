import re
import json
import spacy
from docx import Document


# ============================================================
# CONFIGURATION
# ============================================================

INPUT_FILE = "redhiring.docx"
OUTPUT_FILE = "redacted_output.docx"
REPORT_FILE = "detection_report.json"

nlp = spacy.load("en_core_web_sm")


# ============================================================
# FAKE VALUE COUNTERS
# ============================================================

replacement_maps = {
    "PERSON": {},
    "EMAIL": {},
    "PHONE": {},
    "ORG": {},
    "ADDRESS": {},
    "DOB": {},
    "IP_ADDRESS": {},
    "SSN": {},
    "CREDIT_CARD": {},
}

occurrence_counts = {
    "PERSON": 0,
    "EMAIL": 0,
    "PHONE": 0,
    "ORG": 0,
    "ADDRESS": 0,
    "DOB": 0,
    "IP_ADDRESS": 0,
    "SSN": 0,
    "CREDIT_CARD": 0,
}


# ============================================================
# REGEX PATTERNS
# ============================================================

PATTERNS = {

    "EMAIL": re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    ),

    "PHONE": re.compile(
        r"(?<!\d)"
        r"(?:"
        r"\+91[\s-]?\d{2,5}[\s-]?\d{5,8}"
        r"|"
        r"0\d{2,4}[\s-]\d{6,8}"
        r")"
        r"(?!\d)"
    ),

    "IP_ADDRESS": re.compile(
        r"\b(?:\d{1,3}\.){3}\d{1,3}\b"
    ),

    "SSN": re.compile(
        r"\b\d{3}-\d{2}-\d{4}\b"
    ),

    "CREDIT_CARD": re.compile(
        r"\b(?:\d[ -]?){13,19}\b"
    ),

    "DOB": re.compile(
        r"\b(?:"
        r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
        r"|"
        r"\d{1,2}\s+"
        r"(?:January|February|March|April|May|June|July|August|"
        r"September|October|November|December)"
        r"\s+\d{4}"
        r")\b",
        re.IGNORECASE
    ),
}


# ============================================================
# IP VALIDATION
# ============================================================

def valid_ip(ip):

    parts = ip.split(".")

    if len(parts) != 4:
        return False

    try:
        return all(
            0 <= int(part) <= 255
            for part in parts
        )
    except ValueError:
        return False


# ============================================================
# CREDIT CARD VALIDATION
# ============================================================

def luhn_check(number):

    digits = re.sub(r"\D", "", number)

    if not 13 <= len(digits) <= 19:
        return False

    total = 0

    for i, digit in enumerate(digits[::-1]):

        value = int(digit)

        if i % 2 == 1:

            value *= 2

            if value > 9:
                value -= 9

        total += value

    return total % 10 == 0


# ============================================================
# PERSON FILTER
# ============================================================

def looks_like_person_name(name):

    name = name.strip()

    words = re.findall(
        r"[A-Za-z]+(?:'[A-Za-z]+)?",
        name
    )

    if len(words) < 2:
        return False

    if len(words) > 5:
        return False

    NON_PII_TERMS = {

        "offer",
        "directors",
        "promoters",
        "promoter",
        "reference rate",
        "delay",
        "selling shareholder",
        "pre offer",
        "post offer",
        "secondary transfer",
        "split",
        "excludes",
        "key managerial personnel",
        "registrar",
        "email",
        "website",
        "telephone",
        "particulars",
        "date",
        "fraud",
        "bid",
        "bidder",
        "allotment",
        "company",
        "operations",
        "payment",
        "shareholder",
        "shareholders",
        "independent directors",
        "mutual funds",
        "long term",
        "short term bank facilities",
        "customer",
        "customers",
        "server ip",
        "ip address",
    }

    if name.lower() in NON_PII_TERMS:
        return False

    for word in words:

        if len(word) == 1:
            continue

        if not word[0].isupper():
            return False

    return True


# ============================================================
# ORGANIZATION FILTER
# ============================================================

def clean_org_name(name):

    name = name.strip()

    prefixes = [

        r"^employer\s+is\s+",
        r"^company\s+is\s+",
        r"^company\s*:\s*",
        r"^employer\s*:\s*",
        r"^organization\s+is\s+",
        r"^organization\s*:\s*",
        r"^the\s+company\s+",
    ]

    for prefix in prefixes:

        name = re.sub(
            prefix,
            "",
            name,
            flags=re.IGNORECASE
        )

    return name.strip(" ,.;:")


def looks_like_organization(name):

    name = clean_org_name(name)

    if not name:
        return False

    lower_name = name.lower()

    NON_ORG_TERMS = {

        "customer",
        "customers",
        "ssn",
        "server ip",
        "ip address",
        "email",
        "website",
        "telephone",
        "phone",
        "address",
        "company",
        "employer",
        "employee",
        "employees",
        "organization",
        "organisation",
        "person",
        "date",
        "date of birth",
        "dob",
        "order number",
        "order",
        "ticket number",
        "ticket",
        "offer price",
        "normal number",
        "normal date",
        "promoter",
        "promoters",
        "directors",
        "key managerial personnel",
        "mutual funds",
        "shareholder",
        "shareholders",
        "bidder",
        "bidders",
        "registrar",
        "particulars",
    }

    if lower_name in NON_ORG_TERMS:
        return False

    strong_indicators = [

        "private limited",
        "pvt ltd",
        "pvt. ltd",
        "limited",
        " ltd",
        " llp",
        " l.l.p",
        "corporation",
        "inc.",
        " inc",
        "incorporated",
        "industries",
        "technologies",
        "technology",
        "foundation",
        "bank",
        "insurance",
        "securities",
        "capital",
        "financial services",
        "finance",
        "investments",
        "investment",
        "holdings",
        "group",
        "trust",
        "society",
        "institute",
        "university",
        "hospital",
        "authority",
        "agency",
        "exchange",
    ]

    return any(
        indicator in lower_name
        for indicator in strong_indicators
    )


# ============================================================
# REGEX DETECTION
# ============================================================

def detect_regex_pii(text):

    detections = []

    for match in PATTERNS["EMAIL"].finditer(text):

        detections.append(
            (
                "EMAIL",
                match.group(),
                match.start(),
                match.end()
            )
        )

    for match in PATTERNS["PHONE"].finditer(text):

        detections.append(
            (
                "PHONE",
                match.group(),
                match.start(),
                match.end()
            )
        )

    for match in PATTERNS["IP_ADDRESS"].finditer(text):

        ip = match.group()

        if valid_ip(ip):

            detections.append(
                (
                    "IP_ADDRESS",
                    ip,
                    match.start(),
                    match.end()
                )
            )

    for match in PATTERNS["SSN"].finditer(text):

        detections.append(
            (
                "SSN",
                match.group(),
                match.start(),
                match.end()
            )
        )

    for match in PATTERNS["CREDIT_CARD"].finditer(text):

        card = match.group()

        if luhn_check(card):

            detections.append(
                (
                    "CREDIT_CARD",
                    card,
                    match.start(),
                    match.end()
                )
            )

    return detections


# ============================================================
# PERSON DETECTION
# ============================================================

def detect_names(text):

    detections = []

    doc = nlp(text)

    for entity in doc.ents:

        if entity.label_ != "PERSON":
            continue

        name = entity.text.strip()

        candidates = re.split(
            r"\s*/\s*",
            name
        )

        for candidate in candidates:

            candidate = candidate.strip()

            if looks_like_person_name(candidate):

                detections.append(
                    {
                        "type": "PERSON",
                        "value": candidate,
                        "start": None,
                        "end": None
                    }
                )

    return detections


# ============================================================
# ORGANIZATION DETECTION
# ============================================================

def detect_organizations(text):

    detections = []

    doc = nlp(text)

    for entity in doc.ents:

        if entity.label_ != "ORG":
            continue

        org = clean_org_name(
            entity.text
        )

        if looks_like_organization(org):

            detections.append(
                {
                    "type": "ORG",
                    "value": org,
                    "start": None,
                    "end": None
                }
            )

    return detections


# ============================================================
# ADDRESS DETECTION
# ============================================================

def detect_addresses(text):

    detections = []

    patterns = [

        re.compile(
            r"\b(?:Flat|House|H\.No\.|Plot|Room|Office|Shop)"
            r"\s*[\w/-]+"
            r"(?:,\s*[^,\n]{2,50}){1,4}",
            re.IGNORECASE
        ),

        re.compile(
            r"\b\d{1,5}\s+"
            r"[A-Za-z][A-Za-z .'-]{2,40}"
            r"(?:Road|Rd|Street|St|Lane|Marg|Nagar|"
            r"Colony|Society|Park|Complex)"
            r"(?:,\s*[^,\n]{2,50}){0,3}",
            re.IGNORECASE
        ),

        re.compile(
            r"\b[^,\n]{3,60},\s*"
            r"(?:Maharashtra|Karnataka|Delhi|Gujarat|"
            r"Punjab|Haryana|Tamil Nadu|Telangana|"
            r"Uttar Pradesh|West Bengal)"
            r"\s+\d{6}\b",
            re.IGNORECASE
        ),
    ]

    for pattern in patterns:

        for match in pattern.finditer(text):

            value = match.group().strip()

            value = value.rstrip(".,;:")

            if len(value) >= 10:

                detections.append(
                    {
                        "type": "ADDRESS",
                        "value": value,
                        "start": match.start(),
                        "end": match.start() + len(value)
                    }
                )

    return detections


# ============================================================
# DOB DETECTION
# ============================================================

def detect_dob(text):

    detections = []

    pattern = re.compile(
        r"(?:date\s+of\s+birth|dob|birth\s+date)"
        r"\s*[:\-]?\s*"
        r"("
        r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
        r"|"
        r"\d{1,2}\s+"
        r"(?:January|February|March|April|May|June|July|August|"
        r"September|October|November|December)"
        r"\s+\d{4}"
        r")",
        re.IGNORECASE
    )

    for match in pattern.finditer(text):

        value = match.group(1).strip()

        detections.append(
            {
                "type": "DOB",
                "value": value,
                "start": match.start(1),
                "end": match.end(1)
            }
        )

    return detections


# ============================================================
# ALL PII DETECTION
# ============================================================

def detect_all_pii(text):

    detections = []

    for pii_type, value, start, end in detect_regex_pii(text):

        detections.append(
            {
                "type": pii_type,
                "value": value,
                "start": start,
                "end": end
            }
        )

    detections.extend(
        detect_names(text)
    )

    detections.extend(
        detect_organizations(text)
    )

    detections.extend(
        detect_addresses(text)
    )

    detections.extend(
        detect_dob(text)
    )

    return detections


# ============================================================
# GET REPLACEMENT
# ============================================================

def get_replacement(pii_type, value):

    if value in replacement_maps[pii_type]:

        return replacement_maps[pii_type][value]

    occurrence_counts[pii_type] += 1

    count = occurrence_counts[pii_type]

    if pii_type == "PERSON":

        replacement = f"Person_{count:03d}"

    elif pii_type == "EMAIL":

        replacement = f"user{count:03d}@example.com"

    elif pii_type == "PHONE":

        replacement = f"+91 90000 {count:05d}"

    elif pii_type == "ORG":

        replacement = f"Company_{count:03d}"

    elif pii_type == "ADDRESS":

        replacement = (
            f"{count} Example Street, "
            f"Mumbai, Maharashtra 400001"
        )

    elif pii_type == "DOB":

        replacement = "01 January 1990"

    elif pii_type == "IP_ADDRESS":

        replacement = f"192.0.2.{count}"

    elif pii_type == "SSN":

        replacement = "000-00-0000"

    elif pii_type == "CREDIT_CARD":

        replacement = "4111-1111-1111-1111"

    else:

        replacement = "[REDACTED]"

    replacement_maps[pii_type][value] = replacement

    return replacement


# ============================================================
# REDACT TEXT
# ============================================================

def redact_text(
    text,
    statistics=None,
    replacement_maps_arg=None,
    occurrence_counts_arg=None
):

    global replacement_maps
    global occurrence_counts

    # Compatibility with your earlier testing commands
    if replacement_maps_arg is not None:
        replacement_maps = replacement_maps_arg

    if occurrence_counts_arg is not None:
        occurrence_counts = occurrence_counts_arg

    detections = detect_all_pii(text)

    # Remove duplicate detections
    unique = {}

    for detection in detections:

        pii_type = detection["type"]
        value = detection["value"]

        key = (
            pii_type,
            value.lower()
        )

        if key not in unique:

            unique[key] = (
                pii_type,
                value
            )

    replacements = []

    for pii_type, value in unique.values():

        replacement = get_replacement(
            pii_type,
            value
        )

        replacements.append(
            (
                value,
                replacement,
                pii_type
            )
        )

        if statistics is not None:

            statistics[pii_type] = (
                statistics.get(pii_type, 0) + 1
            )

    # Longest first
    replacements.sort(
        key=lambda x: len(x[0]),
        reverse=True
    )

    for original, replacement, _ in replacements:

        text = text.replace(
            original,
            replacement
        )

    return text


# ============================================================
# RUN-BASED PARAGRAPH REDACTION
# ============================================================

def redact_paragraph(paragraph, statistics):

    full_text = paragraph.text

    if not full_text.strip():
        return

    new_text = redact_text(
        full_text,
        statistics
    )

    # If no change, don't touch formatting
    if new_text == full_text:
        return

    # Safely replace paragraph content.
    # This guarantees the generated DOCX contains
    # the redacted text instead of the original text.
    paragraph.text = new_text


# ============================================================
# TABLE CELL REDACTION
# ============================================================

def redact_cell(cell, statistics):

    full_text = cell.text

    if not full_text.strip():
        return

    new_text = redact_text(
        full_text,
        statistics
    )

    if new_text == full_text:
        return

    cell.text = new_text


# ============================================================
# PROCESS DOCUMENT
# ============================================================

def process_document():

    global replacement_maps
    global occurrence_counts

    # Reset maps/counters for every fresh run
    replacement_maps = {
        "PERSON": {},
        "EMAIL": {},
        "PHONE": {},
        "ORG": {},
        "ADDRESS": {},
        "DOB": {},
        "IP_ADDRESS": {},
        "SSN": {},
        "CREDIT_CARD": {},
    }

    occurrence_counts = {
        "PERSON": 0,
        "EMAIL": 0,
        "PHONE": 0,
        "ORG": 0,
        "ADDRESS": 0,
        "DOB": 0,
        "IP_ADDRESS": 0,
        "SSN": 0,
        "CREDIT_CARD": 0,
    }

    print("=" * 60)
    print("PII REDACTION TOOL - FINAL")
    print("=" * 60)

    print("\nLoading document...")

    doc = Document(INPUT_FILE)

    statistics = {}

    # --------------------------------------------------------
    # First pass:
    # Build document-level detection map.
    #
    # This is important for names that occur repeatedly in
    # different paragraphs/table cells.
    # --------------------------------------------------------

    print("Building document-level PII map...")

    all_text = []

    for paragraph in doc.paragraphs:

        if paragraph.text.strip():

            all_text.append(
                paragraph.text
            )

    for table in doc.tables:

        for row in table.rows:

            for cell in row.cells:

                if cell.text.strip():

                    all_text.append(
                        cell.text
                    )

    document_text = "\n".join(all_text)

    document_detections = detect_all_pii(
        document_text
    )

    unique_document_values = set()

    for detection in document_detections:

        pii_type = detection["type"]
        value = detection["value"]

        key = (
            pii_type,
            value.lower()
        )

        if key in unique_document_values:
            continue

        unique_document_values.add(key)

        get_replacement(
            pii_type,
            value
        )

    # --------------------------------------------------------
    # Paragraphs
    # --------------------------------------------------------

    print("Processing paragraphs...")

    for paragraph in doc.paragraphs:

        if paragraph.text.strip():

            redact_paragraph(
                paragraph,
                statistics
            )

    # --------------------------------------------------------
    # Tables
    # --------------------------------------------------------

    print("Processing tables...")

    for table in doc.tables:

        for row in table.rows:

            for cell in row.cells:

                if cell.text.strip():

                    redact_cell(
                        cell,
                        statistics
                    )

    # --------------------------------------------------------
    # Save document
    # --------------------------------------------------------

    doc.save(
        OUTPUT_FILE
    )

    # --------------------------------------------------------
    # Save detection report
    # --------------------------------------------------------

    report = {
        "statistics": statistics,
        "total_detections": sum(
            statistics.values()
        ),
        "replacement_counts": {
            key: len(value)
            for key, value in replacement_maps.items()
        }
    }

    with open(
        REPORT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    # --------------------------------------------------------
    # Results
    # --------------------------------------------------------

    print("\n")
    print("=" * 60)
    print("REDACTION COMPLETED")
    print("=" * 60)

    for pii_type in [
        "PERSON",
        "ORG",
        "ADDRESS",
        "EMAIL",
        "PHONE",
        "DOB",
        "IP_ADDRESS",
        "SSN",
        "CREDIT_CARD",
    ]:

        print(
            f"{pii_type}: "
            f"{statistics.get(pii_type, 0)} occurrences"
        )

    print(
        "\nTotal detections: "
        f"{sum(statistics.values())}"
    )

    print("\nOutput:")
    print(OUTPUT_FILE)

    print("\nReport:")
    print(REPORT_FILE)

    print("=" * 60)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    process_document()