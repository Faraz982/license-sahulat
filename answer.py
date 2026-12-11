from config import MIN_SCORE, REFUSAL_MESSAGE, TOP_K


def build_answer(results, min_score=MIN_SCORE):
    """Build a deterministic answer from retrieved passages.

    Returns a dict:
      status   : "ok" or "refused"
      answer   : text to show (copied from the best passage, or the refusal)
      evidence : list of passages used (empty if refused)
    """
    if not results or results[0]["score"] < min_score:
        return {"status": "refused", "answer": REFUSAL_MESSAGE, "evidence": []}

    evidence = [r for r in results if r["score"] >= min_score][:TOP_K]
    best = evidence[0]

    answer = (
        f"{best['text']}\n\n"
        f"Source: [{best['id']}] {best['title']} "
        f"(last updated: {best['last_updated'] or 'unknown'})\n"
        f"Link: {best['source_url'] or 'no link available'}"
    )
    return {"status": "ok", "answer": answer, "evidence": evidence}


if __name__ == "__main__":
    from retrieval import load_kb, Retriever

    df, _ = load_kb()
    retriever = Retriever(df)

    queries = [
        "motorcycle license fee",
        "bike ka lisence banwane ki fees kitni hai",
        "renewal late fine",
        "what is the capital of France",
        "pizza recipe",
        "",
    ]
    for q in queries:
        results = retriever.search(q)
        top = results[0]["score"] if results else 0.0
        out = build_answer(results)
        print("\n" + "=" * 60)
        print("QUERY:", repr(q), "| top score:", round(top, 3), "| status:", out["status"])
        print(out["answer"][:300])
        print("Evidence IDs:", [e["id"] for e in out["evidence"]])