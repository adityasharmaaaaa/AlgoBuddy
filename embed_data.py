import json
import numpy as np
from sentence_transformers import SentenceTransformer

# 1. Load the lightweight, super-fast BERT model
# This model converts text into a 384-dimensional vector
print("Loading AI Model (this might take a minute the first time)...")
model = SentenceTransformer('all-MiniLM-L6-v2')

# 2. Load your unified problems
with open('unified_problems.json', 'r', encoding='utf-8') as f:
    problems = json.load(f)

# 3. Create the "documents" to embed
# We combine the title, difficulty, and tags into one descriptive sentence for the AI to read.
sentences = []
for p in problems:
    tags_str = ", ".join(p['tags'])
    text = f"Title: {p['title']}. Difficulty: {p['difficulty']}. Topics: {tags_str}."
    sentences.append(text)

# 4. Generate the embeddings (This is the heavy ML lifting!)
print(f"Generating embeddings for {len(sentences)} problems... (Grab a coffee ☕)")
embeddings = model.encode(sentences)

# 5. Save the embeddings and the problem order
# We save it as an .npz file (NumPy zipped format) because it's much faster/smaller than JSON for huge arrays of floats.
np.savez_compressed('problem_embeddings.npz', embeddings=embeddings)

print("✅ Success! Embeddings saved to 'problem_embeddings.npz'")