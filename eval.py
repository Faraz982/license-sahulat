import re
import pandas as pd
from retrieval import load_kb, Retriever
from answer import build_answer

df, _ = load_kb()
r = Retriever(df)
t = pd.read_csv("data/test_queries.csv", encoding="utf-8", dtype=str).fillna("")

hits = n = 0
for _, row in t.iterrows():
    res = r.search(row["query"], top_k=3)
    out = build_answer(res)
    exp = [x for x in re.split(r"[;,|\s]+", row["expected_ids"]) if x]
    if exp:
        n += 1
        ok = any(x["id"] in exp for x in res)
        hits += ok
        print("OK  " if ok else "MISS", row["id"], row["type"], exp, [x["id"] for x in res])
    else:
        print("REFUSED" if out["status"] == "refused" else "ANSWERED", row["id"], row["type"])
print(f"\nRecall@3: {hits}/{n} = {hits/max(n,1):.2f}")