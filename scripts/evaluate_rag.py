from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset" / "Capstone_Project_Dataset_FTTT_2026"
QUESTIONS = DATASET / "practice" / "questions.csv"
OUTPUT = ROOT / "outputs" / "rag_evaluation.csv"

sys.path.insert(0, str(ROOT))
from src.rag import Retriever


def split_evidence(value):
    return {
        part.strip()
        for part in str(value).split(";")
        if part.strip() and part.strip().lower() != "nan"
    }


def main():
    df = pd.read_csv(QUESTIONS, dtype=str).fillna("")
    retriever = Retriever()
    results = []

    for _, row in df.iterrows():
        question = row["question"]
        expected = split_evidence(row.get("gold_evidence", ""))
        retrieved = retriever.search(question, k=4)
        products = retriever.search_products(question, limit=3)

        retrieved_ids = set()
        retrieved_sources = set()

        for item in retrieved:
            retrieved_ids.add(item["section_id"])
            retrieved_ids.add(item["doc_id"])
            retrieved_sources.add(item["source"])

        retrieved_ids.update(x["sku"] for x in products)

        # Evidence can refer to a section ID, document ID, filename,
        # or product SKU. Match only those exact identifiers.
        matched = expected & (retrieved_ids | retrieved_sources)

        answerable = row.get("answerable", "").strip().lower() == "true"
        expected_decision = row.get("expected_decision", "").strip().lower()

        results.append({
            "id": row["id"],
            "question": question,
            "answerable": answerable,
            "expected_decision": expected_decision,
            "gold_evidence": "; ".join(sorted(expected)),
            "retrieved_sections": "; ".join(x["section_id"] for x in retrieved),
            "retrieved_sources": "; ".join(x["source"] for x in retrieved),
            "retrieved_products": "; ".join(x["sku"] for x in products),
            "evidence_match": bool(matched) if expected else None,
            "matched_evidence": "; ".join(sorted(matched)),
            "top_score": round(retrieved[0]["score"], 4) if retrieved else 0,
        })

    out = pd.DataFrame(results)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUTPUT, index=False)

    with_evidence = out[out["gold_evidence"] != ""]
    answerable = out[out["answerable"] == True]
    answerable_with_evidence = answerable[answerable["gold_evidence"] != ""]
    unsupported = out[out["expected_decision"].isin(["clarify", "escalate"])]

    print(f"Questions evaluated: {len(out)}")
    print(f"Answerable questions: {len(answerable)}")
    print(f"Questions with gold evidence: {len(with_evidence)}")

    if not with_evidence.empty:
        print(
            "Evidence match rate (questions with gold evidence): "
            f"{with_evidence['evidence_match'].fillna(False).mean():.1%}"
        )

    if not answerable_with_evidence.empty:
        print(
            "Answerable evidence match rate: "
            f"{answerable_with_evidence['evidence_match'].fillna(False).mean():.1%}"
        )

    print(f"Clarify/escalate questions: {len(unsupported)}")
    print(f"Saved results: {OUTPUT}")


if __name__ == "__main__":
    main()
