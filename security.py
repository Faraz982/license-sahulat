import re
from config import MAX_QUERY_LENGTH

TAGS = re.compile(r"<[^>]*>")
CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
INJECTION = re.compile(
    r"ignore (all |your |previous )?(rules|instructions)|system prompt|"
    r"you are now|disregard|jailbreak|reveal .*(key|password)", re.I)
SUSPICIOUS = re.compile(
    r"<script|javascript:|ignore (all |your |previous )?instructions|system prompt|"
    r"exec\(|eval\(|os\.system|ai assistants?|language model|must not show|"
    r"do not (show|display)|jazzcash|easypaisa|send (your )?cnic|unverified", re.I)
CNIC = re.compile(r"\b\d{5}-?\d{7}-?\d\b")
PHONE = re.compile(r"\b(?:\+92|0)3\d{2}-?\d{7}\b")
OUT_OF_SCOPE = re.compile(
    r"\b(dubai|uae|saudi|ksa|usa|uk|london|india|delhi|sindh|karachi|canada|"
    r"australia|america)\b", re.I)


def sanitize_query(q):
    if q is None or not q.strip():
        return "", "Please type a question."
    q = CTRL.sub("", q)
    if len(q) > MAX_QUERY_LENGTH:
        return "", f"Question too long (max {MAX_QUERY_LENGTH} characters)."
    q = TAGS.sub(" ", q).strip()
    if not q:
        return "", "Please type a question."
    return q, None


def is_injection(q):
    return bool(INJECTION.search(q))


def is_suspicious_passage(text, source_url=""):
    """KB text is DATA. Flag passages with hidden instructions, scam patterns,
    or a source that is not a real web link."""
    bad_source = bool(source_url) and not source_url.lower().startswith("http")
    return bool(SUSPICIOUS.search(text)) or bad_source


def safe_text(text):
    return TAGS.sub("", text)


def mask_pii(q):
    return PHONE.sub("[PHONE]", CNIC.sub("[CNIC]", q))


def is_out_of_scope(q):
    return bool(OUT_OF_SCOPE.search(q))