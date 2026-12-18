import os
import json
from functools import lru_cache
import chromadb
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

_collection = None


def _build_bank(db):
    """Create the question bank from question_bank.json (used when none exists yet, e.g. on Streamlit Cloud)."""
    with open("question_bank.json", encoding="utf-8") as f:
        questions = json.load(f)
    texts = [f"{q['topic']}: {q['question']}" for q in questions]
    response = client.embeddings.create(model="text-embedding-3-small", input=texts)
    collection = db.create_collection("question_bank", metadata={"hnsw:space": "cosine"})
    collection.add(
        ids=[q["id"] for q in questions],
        documents=[q["question"] for q in questions],
        embeddings=[item.embedding for item in response.data],
        metadatas=[{"role": q["role"], "topic": q["topic"], "difficulty": q["difficulty"]} for q in questions],
    )
    return collection


def _get_collection():
    """Open the Chroma question bank once and reuse it. Build it first if it doesn't exist."""
    global _collection
    if _collection is None:
        db = chromadb.PersistentClient(path="chroma_db")
        try:
            _collection = db.get_collection("question_bank")
        except Exception:
            _collection = _build_bank(db)
    return _collection


@lru_cache(maxsize=32)
def _embed(text):
    """Turn text into numbers. Cached, so the same resume is only embedded once."""
    response = client.embeddings.create(model="text-embedding-3-small", input=text)
    return tuple(response.data[0].embedding)


def build_candidate_query(resume_data):
    """Describe the candidate in one line: their skills and their projects."""
    skills = ", ".join(resume_data.get("skills", []))
    projects = ", ".join(resume_data.get("projects", []))
    return f"Skills: {skills}. Projects: {projects}."


def retrieve_questions(resume_data, role="ML Engineer", difficulty="medium", k=5):
    """Return the k bank questions that best fit this candidate, role and difficulty."""
    try:
        query_vector = list(_embed(build_candidate_query(resume_data)))
        results = _get_collection().query(
            query_embeddings=[query_vector],
            n_results=k,
            where={"$and": [{"role": role}, {"difficulty": difficulty}]},
        )
        return [
            {"question": doc, "topic": meta["topic"]}
            for doc, meta in zip(results["documents"][0], results["metadatas"][0])
        ]
    except Exception as e:
        # If anything goes wrong, the interview still works, just without the bank.
        print(f"Retrieval failed: {e}")
        return []


if __name__ == "__main__":
    fake_resume = {
        "skills": ["Python", "Streamlit", "SQL", "TF-IDF", "OpenAI API"],
        "projects": ["Movie Recommendation System", "InterviewOS"],
    }
    for q in retrieve_questions(fake_resume, "ML Engineer", "medium"):
        print(f"[{q['topic']}] {q['question']}")