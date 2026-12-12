"""Simple RAG search over the knowledge folder using TF-IDF."""
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

KNOWLEDGE_DIR = Path(__file__).parent / "knowledge"


def load_sections():
    """Split every document into sections at each '## ' heading."""
    sections = []
    for file in sorted(KNOWLEDGE_DIR.glob("*.md")):
        for part in file.read_text(encoding="utf-8").split("\n## ")[1:]:
            title, _, body = part.partition("\n")
            sections.append({"source": file.name, "section": title.strip(),
                             "text": body.strip()})
    return sections


def search(query, top_k=3, min_score=0.1):
    """Return the best matching sections. An empty list means no evidence."""
    sections = load_sections()
    if not sections:
        return []
    texts = [f"{s['section']} {s['section']} {s['text']}" for s in sections]
    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform(texts)
    scores = cosine_similarity(vectorizer.transform([query]), matrix)[0]
    ranked = sorted(zip(scores, sections), key=lambda pair: pair[0], reverse=True)
    return [s for score, s in ranked[:top_k] if score >= min_score]


if __name__ == "__main__":
    for question in ("What is the fee for AI Engineering?", "Is there a hostel?"):
        print("\nQ:", question)
        results = search(question)
        for r in results:
            print(f"  {r['source']} > {r['section']}")
        if not results:
            print("  No evidence found")
