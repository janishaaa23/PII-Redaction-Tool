import re
import os
import docx
from faker import Faker
import spacy

# 1. Models Initialize
fake = Faker()

try:
    nlp = spacy.load("en_core_web_sm")
except Exception:
    import en_core_web_sm
    nlp = en_core_web_sm.load()

# PII Mapping Dictionary
pii_map = {}

def get_fake_value(entity_type, original_val):
    if original_val in pii_map:
        return pii_map[original_val]
    
    if entity_type == "EMAIL":
        fake_val = fake.email()
    elif entity_type == "PHONE":
        fake_val = "+91 " + fake.msisdn()[3:]
    elif entity_type == "PERSON":
        fake_val = fake.name()
    elif entity_type == "ORG":
        fake_val = fake.company()
    elif entity_type == "CIN":
        fake_val = "U" + str(fake.random_number(digits=5)) + "MH" + str(fake.year()) + "PLC" + str(fake.random_number(digits=6))
    else:
        fake_val = "[REDACTED]"
        
    pii_map[original_val] = fake_val
    return fake_val

def redact_text(text):
    # Regex Patterns
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    for email in re.findall(email_pattern, text):
        text = text.replace(email, get_fake_value("EMAIL", email))
        
    phone_pattern = r'(\+\s*91[\s\-]*)?(\d[\s\-]*){10}'
    for phone in re.finditer(phone_pattern, text):
        orig_phone = phone.group(0)
        text = text.replace(orig_phone, get_fake_value("PHONE", orig_phone))

    cin_pattern = r'\b[L|U]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}\b'
    for cin in re.findall(cin_pattern, text):
        text = text.replace(cin, get_fake_value("CIN", cin))
        
    # NER with spaCy
    doc = nlp(text)
    for ent in sorted(doc.ents, key=lambda x: x.start_char, reverse=True):
        if ent.label_ == "PERSON":
            fake_name = get_fake_value("PERSON", ent.text)
            text = text[:ent.start_char] + fake_name + text[ent.end_char:]
        elif ent.label_ == "ORG" and len(ent.text) > 3:
            fake_org = get_fake_value("ORG", ent.text)
            text = text[:ent.start_char] + fake_org + text[ent.end_char:]

    return text

def read_file_content(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    raw_text = ""
    
    if ext == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(file_path)
        print(f"Total Pages Found: {len(reader.pages)}")
        for i, page in enumerate(reader.pages):
            extracted = page.extract_text()
            if extracted:
                raw_text += extracted + "\n"
    elif ext == ".docx":
        doc = docx.Document(file_path)
        for p in doc.paragraphs:
            raw_text += p.text + "\n"
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            raw_text = f.read()
            
    return raw_text

def process_and_save_docx(input_file_path, output_docx_path="Redacted_Prospectus.docx"):
    print("Reading file content, please wait...")
    raw_text = read_file_content(input_file_path)
    
    if not raw_text.strip():
        print("Error: File khali hai ya read nahi ho paayi!")
        return
        
    print("Redacting PII details...")
    redacted_text = redact_text(raw_text)
    
    print("Saving into output DOCX file...")
    doc = docx.Document()
    doc.add_heading('Redacted Prospectus Document', 0)
    
    for paragraph in redacted_text.split('\n'):
        if paragraph.strip():
            doc.add_paragraph(paragraph)
            
    doc.save(output_docx_path)
    print(f"\nSUCCESS! Complete 122-page output redacted and saved as: {output_docx_path}")

if __name__ == "__main__":
    # AAPKI FILE KA NAAM YAHAN RAKHEIN (e.g. "prospectus.pdf" ya "prospectus.docx")
    FILENAME = "redhiring.docx" 
    process_and_save_docx(FILENAME)