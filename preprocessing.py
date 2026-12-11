import re
import unicodedata

# --- Urdu / Arabic normalization tables ---
CHAR_MAP = str.maketrans({
    "ي": "ی", "ى": "ی", "ئ": "ی", "ك": "ک", "ة": "ہ", "ۃ": "ہ", "ه": "ہ",
})
# Arabic-Indic and Extended Arabic-Indic digits -> 0-9
DIGIT_MAP = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

DIACRITICS = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED]")
HTML_TAGS = re.compile(r"<[^>]*>")
NUM_COMMAS = re.compile(r"(?<=\d),(?=\d{3})")
PUNCT = re.compile(r"[^\w\s]")
SPACES = re.compile(r"\s+")

# Small spelling-variant list. Extend it after testing (Step 8).
VARIANTS = {
    "licence": "license", "licences": "license", "licenses": "license",
    "lisence": "license", "lisense": "license", "lisance": "license",
    "lisnce": "license", "liscence": "license", "lisens": "license",
    "lasence": "license", "laisans": "license",
    "fees": "fee", "fess": "fee", "fis": "fee", "fees": "fee",
    "renewel": "renewal", "renwal": "renewal",
    "bike": "motorcycle", "motorbike": "motorcycle", "motrsaikal": "motorcycle",
    "motorcyle": "motorcycle", "motorcycles": "motorcycle", "motarcycle": "motorcycle",
    "gari": "car", "gadi": "car",
    "umar": "age", "umr": "age",
    "din": "days", "saal": "year", "years": "year",
    "rupay": "rs", "rupee": "rs", "rupees": "rs", "rupye": "rs",
    "real": "verify", "genuine": "verify", "fake": "verify",
}

STOPWORDS = set("""
how do i get a an the is are of to in for what can my and or if be it on at
does will should would me we you your with from this that there
ki ka ke ko hai hain hy hai kya kitni kitna kitne ho se mein me aur ya na
ek kaun kese kaise karna karni karein krna chahiye sakte sakta sakti
liye lie ye woh wo mera meri
""".split())


def strip_html(text: str) -> str:
    """Remove HTML/script tags."""
    return HTML_TAGS.sub(" ", text)


def clean_text(text) -> str:
    """Normalize text for searching only (never shown to the user)."""
    if text is None:
        return ""
    text = str(text)
    text = strip_html(text)
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(CHAR_MAP).translate(DIGIT_MAP)
    text = DIACRITICS.sub("", text)
    text = text.lower()
    text = NUM_COMMAS.sub("", text)      # 2,500 -> 2500
    text = PUNCT.sub(" ", text)          # keeps letters (incl. Urdu) and digits
    text = SPACES.sub(" ", text).strip()
    words = [VARIANTS.get(w, w) for w in text.split()]
    kept = [w for w in words if w not in STOPWORDS]
    return " ".join(kept or words)   # never return empty if the query had words


if __name__ == "__main__":
    tests = [
        "What is the LICENCE Fee for a motorcycle?",
        "Motorcycle lisence ki fees kitni hai???",
        "فیس Rs 2,500 ہے",
        "لائسنس کی فیس ۲۵۰۰ روپے",
        "<script>alert('hi')</script> renewal fee",
        "",
    ]
    for t in tests:
        print(repr(t), "->", repr(clean_text(t)))