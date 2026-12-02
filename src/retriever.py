"""Find the Q&A pairs in our dataset that are most similar to a user's question.

We use TF-IDF on character n-grams, so small spelling differences
("kerja" / "bekerja", "OT" / "overtime") still match. English questions are
first expanded with Malay keywords from GLOSSARY, because the dataset is in
Bahasa Melayu.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "akta_kerja_qa.csv"

# English (and slang) words -> Malay words used in the dataset.
GLOSSARY = {
    "hour": "jam", "hours": "jam", "work": "kerja", "working": "bekerja",
    "day": "hari", "days": "hari", "daily": "sehari", "week": "minggu",
    "weekly": "seminggu", "month": "bulan", "monthly": "sebulan",
    "year": "tahun", "years": "tahun", "maximum": "maksimum", "max": "maksimum",
    "limit": "had maksimum", "rest": "rehat", "break": "rehat",
    "tanpa": "berturut-turut",
    "leave": "cuti", "annual": "cuti tahunan", "sick": "cuti sakit",
    "mc": "cuti sakit", "hospital": "hospital", "wad": "hospital",
    "ward": "hospital", "maternity": "cuti bersalin", "pregnant": "mengandung",
    "paternity": "cuti paterniti", "isteri": "paterniti lelaki",
    "wife": "paterniti lelaki", "overtime": "lebih masa OT",
    "ot": "kadar kerja lebih masa OT",
    "holiday": "cuti umum", "holidays": "cuti umum", "public": "umum",
    "merdeka": "cuti umum hari kebangsaan", "raya": "cuti umum",
    "salary": "gaji", "wage": "gaji", "wages": "gaji", "pay": "bayar gaji",
    "paid": "bergaji", "late": "lewat",
    "lambat": "gaji mesti dibayar hari ke-7", "many": "berapa", "long": "berapa lama",
    "minimum": "minimum", "deduct": "potong gaji", "cut": "potong gaji",
    "everyday": "sehari", "dibuang": "dibuang kerja secara tidak adil",
    "buang": "dibuang kerja secara tidak adil", "sebab": "tidak adil",
    "resign": "berhenti notis",
    "notice": "notis", "quit": "berhenti notis", "fired": "buang kerja",
    "dismissed": "buang kerja", "dismissal": "buang kerja", "pecat": "berhenti",
    "suspend": "gantung", "suspended": "gantung", "disiasat": "siasatan gantung",
    "flexible": "fleksibel", "complaint": "aduan", "complain": "aduan",
    "report": "aduan", "aduan": "aduan Jabatan Tenaga Kerja melanggar",
    "employer": "majikan", "boss": "majikan",
    "bos": "majikan", "company": "majikan", "contract": "kontrak bertulis",
    "harassment": "gangguan seksual", "harassed": "gangguan seksual",
    "retrenchment": "pemberhentian faedah", "retrenched": "pemberhentian faedah",
    "sarawak": "sabah sarawak", "kuching": "sarawak", "kk": "sabah",
    "covered": "dilindungi", "act": "akta",
}

# Everyday phrases whose meaning is lost when the words are read one by one.
PHRASES = {
    "tak dapat gaji": "gaji tidak dibayar aduan Jabatan Tenaga Kerja melanggar",
    "tak bayar gaji": "gaji tidak dibayar aduan Jabatan Tenaga Kerja melanggar",
    "gaji tak masuk": "gaji tidak dibayar aduan Jabatan Tenaga Kerja melanggar",
    "not paid": "gaji tidak dibayar aduan Jabatan Tenaga Kerja melanggar",
    "unpaid salary": "gaji tidak dibayar aduan Jabatan Tenaga Kerja melanggar",
}

_WORD = re.compile(r"[a-zA-Z]+")


def expand_query(question: str) -> str:
    """Add Malay keywords for any English or slang words in the question."""
    lower = question.lower()
    extra = [GLOSSARY[w] for w in _WORD.findall(lower) if w in GLOSSARY]
    extra += [meaning for phrase, meaning in PHRASES.items() if phrase in lower]
    return question + " " + " ".join(extra)


@dataclass
class Match:
    question: str
    answer: str
    category: str
    reference: str
    score: float


class Retriever:
    def __init__(self, csv_path: Path = DATA_PATH):
        self.df = pd.read_csv(csv_path).fillna("")
        # Each row is searched by its question plus its category and answer,
        # with the question repeated so that it counts the most.
        docs = (
            self.df["Question"] + " " + self.df["Question"] + " "
            + self.df["Category"] + " " + self.df["Answer"]
        ).str.lower()
        self.vectorizer = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True
        )
        self.matrix = self.vectorizer.fit_transform(docs)

    def search(self, question: str, top_k: int = 3) -> list[Match]:
        query = self.vectorizer.transform([expand_query(question).lower()])
        scores = cosine_similarity(query, self.matrix)[0]
        best = scores.argsort()[::-1][:top_k]
        return [
            Match(
                question=self.df.at[i, "Question"],
                answer=self.df.at[i, "Answer"],
                category=self.df.at[i, "Category"],
                reference=self.df.at[i, "Reference"],
                score=float(scores[i]),
            )
            for i in best
        ]
