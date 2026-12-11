
from pathlib import Path

BASE_DIR = Path(__file__).parent

# Dataset paths
KB_PATH = BASE_DIR / "data" / "license_kb.csv"
TEST_PATH = BASE_DIR / "data" / "test_queries.csv"

# Knowledge base configuration
REQUIRED_COLUMNS = [
    "id",
    "title",
    "text",
    "source_url",
    "last_updated",
    "language"
]

# Query configuration
MAX_QUERY_LENGTH = 500

# Retrieval configuration
TOP_K = 3
MIN_SCORE = 0.15

# Refusal response
REFUSAL_MESSAGE = (
    "Maazrat! Yeh maloomat official record mein nahi mili. "
    "Baraye meharbani DLIMS ya qareebi licence centre se tasdeeq karein."
)
