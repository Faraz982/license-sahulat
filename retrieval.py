import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import KB_PATH, REQUIRED_COLUMNS, TOP_K
from preprocessing import clean_text


def load_kb(path=KB_PATH):
    """Load and validate the knowledge base. Returns (dataframe, report_dict)."""
    report = {"warnings": []}
    try:
        df = pd.read_csv(path, encoding="utf-8", dtype=str)
    except FileNotFoundError:
        raise FileNotFoundError(f"Knowledge base not found: {path}")
    report["rows_loaded"] = len(df)

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")

    df = df[REQUIRED_COLUMNS].fillna("")
    for col in REQUIRED_COLUMNS:
        df[col] = df[col].str.strip()

    bad = (df["id"] == "") | (df["text"] == "")
    if bad.sum() > 0:
        report["warnings"].append(f"Dropped {bad.sum()} rows with empty id or text")
    df = df[~bad]

    # Duplicate ids: keep the LAST row, so a newer row overrides an older one
    dup = df["id"].duplicated(keep="last")
    if dup.sum() > 0:
        report["warnings"].append(f"Replaced {dup.sum()} older rows with duplicate ids")
    df = df[~dup]

    no_url = (df["source_url"] == "").sum()
    if no_url > 0:
        report["warnings"].append(f"{no_url} rows have no source_url")

    df = df.reset_index(drop=True)
    report["rows_final"] = len(df)
    report["languages"] = df["language"].value_counts().to_dict()
    return df, report


class Retriever:
    """TF-IDF (word + character n-grams) with cosine similarity."""

    def __init__(self, df):
        self.df = df
        corpus = (df["title"] + " " + df["text"]).apply(clean_text)
        self.v_word = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        self.v_char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        self.m_word = self.v_word.fit_transform(corpus)
        self.m_char = self.v_char.fit_transform(corpus)

    def search(self, query, top_k=TOP_K + 3):
        """Fetch a few extra so unsafe passages can be filtered out later."""
        q = clean_text(query)
        if not q:
            return []
        s_word = cosine_similarity(self.v_word.transform([q]), self.m_word).ravel()
        s_char = cosine_similarity(self.v_char.transform([q]), self.m_char).ravel()
        scores = 0.6 * s_word + 0.4 * s_char
        best = scores.argsort()[::-1][:top_k]
        results = []
        for i in best:
            row = self.df.iloc[i]
            results.append({
                "id": row["id"], "title": row["title"], "text": row["text"],
                "source_url": row["source_url"], "last_updated": row["last_updated"],
                "language": row["language"], "score": float(scores[i]),
            })
        return results