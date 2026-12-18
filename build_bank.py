import os
import json
import chromadb
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# 1. Read the question bank
with open("question_bank.json", encoding="utf-8") as f:
    questions = json.load(f)

# 2. Turn every question into numbers (one API call for all of them)
texts = [f"{q['topic']}: {q['question']}" for q in questions]
response = client.embeddings.create(model="text-embedding-3-small", input=texts)
embeddings = [item.embedding for item in response.data]

# 3. Open (or create) a Chroma database saved in the "chroma_db" folder
db = chromadb.PersistentClient(path="chroma_db")
try:
    db.delete_collection("question_bank")  # start fresh each time you rebuild
except Exception:
    pass
collection = db.create_collection("question_bank", metadata={"hnsw:space": "cosine"})

# 4. Store each question with its numbers and its labels
collection.add(
    ids=[q["id"] for q in questions],
    documents=[q["question"] for q in questions],
    embeddings=embeddings,
    metadatas=[{"role": q["role"], "topic": q["topic"], "difficulty": q["difficulty"]} for q in questions],
)
print(f"Stored {collection.count()} questions in Chroma.\n")

# 5. Quick test: pretend a candidate with these skills applies for ML Engineer, medium level
candidate = "Python, Streamlit, SQL, TF-IDF, movie recommendation system, OpenAI API"
query_vector = client.embeddings.create(model="text-embedding-3-small", input=candidate).data[0].embedding

results = collection.query(
    query_embeddings=[query_vector],
    n_results=3,
    where={"$and": [{"role": "ML Engineer"}, {"difficulty": "medium"}]},
)

print(f"Candidate: {candidate}\n")
for doc, meta, dist in zip(results["documents"][0], results["metadatas"][0], results["distances"][0]):
    print(f"[{meta['topic']}] similarity {1 - dist:.2f}")
    print(f"  {doc}\n")