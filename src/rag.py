from pathlib import Path
from datetime import date
import re
import yaml
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BASE = Path(__file__).resolve().parents[1]
DATASET = BASE / "dataset" / "Capstone_Project_Dataset_FTTT_2026"
KB_DIR = DATASET / "kb"
PRODUCTS_CSV = DATASET / "data" / "products.csv"
REFERENCE_DATE = date(2026, 10, 20)

def normalize(text):
    text = str(text).lower()
    replacements = {
        "वापस": "return",
        "लौटाने": "return",
        "लौटा": "return",
        "दिन": "days",
        "कितने": "how many",
        "खोल लिया": "opened",
        "खोल": "opened",
        "कर सकती हूँ": "can i",
        "मुझे": "",
        "है क्या": "is it",
        "wala": "",
        "kitne": "how many",
        "din": "days",
        "mein": "in",
        "hai": "is",
        "kya": "",
        "wapas": "return",
        "loutana": "return",
        "khola": "opened",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return re.sub(r"\s+", " ", text).strip()


def load_documents():
    docs = []

    for path in sorted(KB_DIR.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        metadata = {}

        if raw.startswith("---"):
            parts = raw.split("---", 2)
            if len(parts) == 3:
                try:
                    metadata = yaml.safe_load(parts[1]) or {}
                except yaml.YAMLError:
                    for line in parts[1].splitlines():
                        if ":" in line:
                            key, value = line.split(":", 1)
                            metadata[key.strip()] = value.strip().strip("\"'")
                raw = parts[2]

        # Exclude superseded documents, regardless of their filename.
        status = str(metadata.get("status", "unknown")).lower()
        if status in {"superseded", "obsolete", "retired"}:
            continue

        sections = re.split(r"(?=^## )", raw, flags=re.MULTILINE)

        for section in sections:
            section = section.strip()
            if not section:
                continue

            heading = next(
                (line.lstrip("# ").strip()
                 for line in section.splitlines()
                 if line.startswith("#")),
                metadata.get("title", path.stem),
            )
            match = re.search(r"\[([A-Z0-9_.-]+)\]", heading)

            docs.append({
                "text": section,
                "search_text": normalize(heading + " " + section),
                "source": path.name,
                "section_id": match.group(1) if match else path.stem,
                "heading": heading,
                "doc_id": metadata.get("doc_id", path.stem),
                "doc_type": str(metadata.get("doc_type", "unknown")).lower(),
                "status": status,
                "effective_from": str(metadata.get("effective_from", "")),
                "version": str(metadata.get("version", "")),
                "title": metadata.get("title", path.stem),
            })

    if not docs:
        raise RuntimeError(f"No knowledge documents found: {KB_DIR}")
    return docs


class Retriever:
    def __init__(self):
        self.documents = load_documents()
        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            sublinear_tf=True,
            strip_accents="unicode",
            token_pattern=r"(?u)\b\w+\b",
        )
        self.matrix = self.vectorizer.fit_transform(
            d["search_text"] for d in self.documents
        )

        self.products = pd.read_csv(PRODUCTS_CSV, dtype=str).fillna("")
        self.product_vectorizer = TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            strip_accents="unicode",
        )
        product_text = (
            self.products["sku"] + " " +
            self.products["title"] + " " +
            self.products["brand"] + " " +
            self.products["description"]
        )
        self.product_matrix = self.product_vectorizer.fit_transform(product_text)

    def search_products(self, query, limit=3):
        q = normalize(query)
        vector = self.product_vectorizer.transform([q])
        scores = cosine_similarity(vector, self.product_matrix).ravel()
        ranked = scores.argsort()[::-1]
        found = []

        for i in ranked:
            if scores[i] <= 0:
                continue
            row = self.products.iloc[i]
            found.append({
                "sku": row["sku"],
                "title": row["title"],
                "brand": row["brand"],
                "return_category": row["return_category"],
                "score": float(scores[i]),
            })
            if len(found) >= limit:
                break
        return found

    def search(self, query, k=4):
        q = normalize(query)
        vector = self.vectorizer.transform([q])
        scores = cosine_similarity(vector, self.matrix).ravel()
        ranked = scores.argsort()[::-1]
        results = []

        for i in ranked:
            if scores[i] <= 0:
                continue

            item = dict(self.documents[i])

            # Ignore superseded or future-effective policy documents.
            if item["doc_type"] == "policy":
                if item["status"] != "current":
                    continue
                if item["effective_from"]:
                    try:
                        if date.fromisoformat(item["effective_from"]) > REFERENCE_DATE:
                            continue
                    except ValueError:
                        pass

            item["score"] = float(scores[i])
            if item["doc_type"] == "policy":
                item["score"] *= 1.15

            results.append(item)

        results.sort(key=lambda x: x["score"], reverse=True)

        # Add current return policy sections when the question concerns returns.
        return_terms = (
            "return", "refund", "opened", "damaged", "torn",
            "wapas", "returning", "लौट", "वापस", "खोल"
        )
        if any(term in q for term in return_terms):
            existing = {x["section_id"] for x in results}
            for section_id in ("RET-2", "RET-4", "RET-6", "RET-8"):
                if len(results) >= k:
                    break
                for doc in self.documents:
                    if doc["section_id"] == section_id and doc["section_id"] not in existing:
                        item = dict(doc)
                        item["score"] = 0.01
                        results.append(item)
                        existing.add(section_id)
                        break

        return results[:k]
