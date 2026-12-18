import os
import numpy as np
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def embed(text):
    r = client.embeddings.create(model="text-embedding-3-small", input=text)
    return np.array(r.data[0].embedding)

def similarity(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

base = embed("What is overfitting in machine learning?")
close = embed("Why does a model that memorises training data do badly on new data?")
far = embed("How do you write a SQL query with a JOIN?")

print("overfitting vs memorising:", round(similarity(base, close), 3))
print("overfitting vs SQL:       ", round(similarity(base, far), 3))