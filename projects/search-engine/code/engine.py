"""محرك بحث صغير: crawl + tokenize + inverted index + TF-IDF + phrase search."""
import math
import os
import re

DIACRITICS = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0670\u0640]")
WORD = re.compile(r"[0-9A-Za-z_]+|[\u0600-\u06FF]+")
STOPWORDS = {
    "من", "في", "على", "الى", "إلى", "عن", "مع", "هذا", "هذه", "هو", "هي",
    "كان", "كانت", "الذي", "التي", "و", "ف", "ب", "ل", "ك", "ما", "لا",
    "the", "a", "an", "of", "to", "and", "is", "in", "it",
}


def normalize(text: str) -> str:
    text = DIACRITICS.sub("", text)          # نحذف التشكيل والتطويل
    text = re.sub("[أإآ]", "ا", text)         # نوحّد الألف
    text = text.replace("ى", "ي").replace("ة", "ه")
    return text.lower()


def tokenize(text: str):
    return [w for w in WORD.findall(normalize(text)) if len(w) > 1 and w not in STOPWORDS]


class SearchEngine:
    def __init__(self, docs_dir):
        self.docs_dir = docs_dir
        self.docs = {}            # doc_id -> {title, text, length}
        self.index = {}           # term -> {doc_id: [positions]}
        self.crawl()

    def crawl(self):
        """نقرأ كل ملف .txt، ونسجل الكلمات مع مواضعها."""
        for name in sorted(os.listdir(self.docs_dir)):
            if not name.endswith(".txt"):
                continue
            doc_id = name[:-4]
            with open(os.path.join(self.docs_dir, name), encoding="utf-8") as f:
                text = f.read()
            tokens = tokenize(text)
            self.docs[doc_id] = {"title": doc_id, "text": text, "length": len(tokens)}
            for position, term in enumerate(tokens):
                self.index.setdefault(term, {}).setdefault(doc_id, []).append(position)
        print(f"[crawl] {len(self.docs)} وثيقة، {len(self.index)} كلمة مختلفة")

    def idf(self, term: str) -> float:
        df = len(self.index.get(term, {}))
        if df == 0:
            return 0.0
        return math.log((len(self.docs) + 1) / (df + 0.5))

    def score(self, term: str, doc_id: str) -> float:
        positions = self.index.get(term, {}).get(doc_id)
        if not positions:
            return 0.0
        tf = len(positions) / self.docs[doc_id]["length"]   # TF مطبع بالطول
        return tf * self.idf(term)

    def search(self, query: str, limit=3):
        terms = tokenize(query)
        if not terms:
            return []
        scores = {}
        for doc_id in self.docs:
            total = sum(self.score(term, doc_id) for term in terms)
            # مكافأة صغيرة إذا كانت كل الكلمات في الوثيقة نفسها
            if all(term in self.index and doc_id in self.index[term] for term in terms):
                total *= 1.2
            if total > 0:
                scores[doc_id] = total
        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
        return ranked[:limit]

    def phrase(self, phrase: str):
        """بحث دقيق: يجب أن تكون الكلمات متتابعة بالترتيب نفسه."""
        terms = tokenize(phrase)
        if len(terms) < 2:
            return self.search(phrase)
        candidates = set(self.index.get(terms[0], {}))
        for term in terms[1:]:
            candidates &= set(self.index.get(term, {}))
        hits = []
        for doc_id in candidates:
            starts = self.index[terms[0]][doc_id]
            for start in starts:
                if all(start + offset in self.index[t].get(doc_id, [])
                       for offset, t in enumerate(terms)):
                    hits.append(doc_id)
                    break
        return [(doc_id, self.score(terms[0], doc_id)) for doc_id in hits]

    def snippet(self, doc_id: str, query: str, width=90) -> str:
        text = " ".join(self.docs[doc_id]["text"].split())
        first = tokenize(query)[0] if tokenize(query) else ""
        pos = normalize(text).find(first)
        if pos < 0:
            return text[:width] + "..."
        start = max(0, pos - width // 3)
        return ("..." if start else "") + text[start:start + width] + "..."
