from fastapi import FastAPI, HTTPException
import json
import random
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import os
from google import genai

# Initialize the API
app = FastAPI(title="DSA Smart Coach API", version="2.0")

print("Loading standard data...")
try:
    with open("unified_problems.json", "r", encoding="utf-8") as f:
        problem_list = json.load(f)  # Note: Standardized variable name
    
    with open("inverted_index.json", "r", encoding="utf-8") as f:
        inverted_index = json.load(f)
        
    # Build an O(1) lookup table for classical search
    problem_db = {prob["problem_id"]: prob for prob in problem_list}

    problem_id_to_index={prob["problem_id"]:idx for idx, prob in enumerate(problem_list)}
    
except FileNotFoundError:
    raise RuntimeError("JSON files not found. Ensure they are in the same directory.")



print("Loading AI model and embeddings...")
# Load the AI Model
embedder = SentenceTransformer('all-MiniLM-L6-v2')

# Load the vector embeddings
try:
    data = np.load('problem_embeddings.npz')
    problem_vectors = data['embeddings']
except FileNotFoundError:
    print("Warning: problem_embeddings.npz not found. Semantic search won't work yet.")
    problem_vectors = None


# ==========================================
# 2. Define API Endpoints
# ==========================================

@app.get("/")
def health_check():
    """Simple endpoint to verify the API is running."""
    return {"status": "active", "total_problems": len(problem_list)}

@app.get("/tags")
def get_all_tags():
    """Returns all available topics a user can ask to practice."""
    return {"available_tags": list(inverted_index.keys())}

@app.get("/recommend")
def recommend_problems(tag: str, difficulty: str = None, limit: int = 3):
    """
    Core Recommendation Engine (V1 - Classical Algorithm).
    Uses the inverted index for O(1) tag lookup.
    """
    tag = tag.lower()
    
    if tag not in inverted_index:
        raise HTTPException(status_code=404, detail=f"Tag '{tag}' not found.")
    
    matched_ids = inverted_index[tag]
    recommendations = [problem_db[pid] for pid in matched_ids]
    
    if difficulty:
        recommendations = [p for p in recommendations if p.get("difficulty", "").lower() == difficulty.lower()]
    
    if not recommendations:
         raise HTTPException(status_code=404, detail="No problems match your criteria.")
    
    selected = random.sample(recommendations, min(limit, len(recommendations)))
    
    return {
        "query_tag": tag,
        "results_count": len(selected),
        "recommendations": selected
    }

@app.get("/semantic-search")
def semantic_search(query: str, limit: int = 3):
    """
    Core AI Engine (V2 - Semantic Search).
    Understands natural language using BERT embeddings.
    """
    if problem_vectors is None:
        raise HTTPException(status_code=500, detail="Embeddings not loaded.")

    # 1. Convert the user's text into a vector
    query_vector = embedder.encode([query])

    # 2. Calculate Cosine Similarity
    similarities = cosine_similarity(query_vector, problem_vectors)[0]

    # 3. Get the indices of the top matches
    top_indices = np.argsort(similarities)[-limit:][::-1]

    # 4. Fetch the problems
    results = []
    for idx in top_indices:
        prob = problem_list[idx]  # Fixed variable name
        results.append({
            "problem": prob,
            "match_score": round(float(similarities[idx] * 100), 2)
        })

    return {
        "query": query,
        "results": results
    }

api_key = os.environ.get("GOOGLE_API_KEY") 

try:
    # The new SDK uses a Client object
    client = genai.Client(api_key=api_key)
    print("Modern Gemini SDK successfully initialized!")
except Exception as e:
    print(f"Warning could not initialise Gemini: {e}")
    client = None

@app.get("/explain")
def explain_problem(problem_id: str, user_query: str):
    if client is None:
        raise HTTPException(status_code=500, detail="Gemini Client failed to load.")
    
    if problem_id not in problem_db:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    prob = problem_db[problem_id]
    tags_str = ", ".join(prob.get("tags", []))

    context_str="No specific similar problems found"
    similar_problem_titles=[]

    if problem_vectors is not None:
        query_vector=embedder.encode([user_query])
        
        similarities=cosine_similarity(query_vector,problem_vectors)[0]

        top_indices=np.argsort(similarities)[-4:][::-1]

        for idx in top_indices:
            p=problem_list[idx]
            if p["problem_id"]!=problem_id:
                similar_problem_titles.append(f"- {p['title']} (Topics: {','.join(p.get('tags',[]))})")
        
        similar_problem_titles=similar_problem_titles[:3]

        if similar_problem_titles:
            context_str="\n".join(similar_problem_titles)

    prompt=f""" 
    You are an expert Data Structures and Algorithms coach.
    A student is asking for help with the following problem:
    
    Problem Title: {prob['title']}
    Difficulty: {prob['difficulty']}
    Topics: {tags_str}

    The student is asking: "{user_query}"
    
    --- System Database Context ---
    To help you answer if the student asks for comparisons or related concepts, 
    here are semantically similar problems in our database retrieved based on their query:
    {context_str}
    -------------------------------

    Provide a clear, encouraging and structured response.
    Do NOT give them the exact code solution. Instead, break down the logic, 
    suggest which algorithmic approach to use based on the tags, and provide 
    a hint on how to handle the time complexity. 
    If appropriate, reference the similar problems from the System Database Context to draw comparisons.
    """

    try:
        response=client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt
        )
        return{
            "problem_id": problem_id,
            "retrieved_context": similar_problem_titles, # Helpful for you to see what the RAG pulled
            "coach_explanation": response.text
        }
    except Exception as e:
        raise HTTPException(status_code=500,detail=f"LLM Error: {str(e)}")

@app.get("/learning_path")
def generate_learning_path(tag:str):
    """
    Traverses problems from east->medium->hard usin semantic similarity edges
    """
    tag=tag.lower()

    if tag not in inverted_index:
        raise HTTPException(status_code=404, detail=f"Tag {tag} not found")
    
    if problem_vectors is None:
        raise HTTPException(status_code=500,detail="Embeddings required for path generation")
    
    matched_ids=inverted_index[tag]
    tag_problems=[problem_db[pid] for pid in matched_ids]

    buckets={"easy":[],"medium":[],"hard":[]}

    for prob in tag_problems:
        diff=prob.get("difficulty","").lower()
        if diff in buckets:
            buckets[diff].append(prob)

    if not buckets["easy"] or not buckets["medium"] or not buckets["hard"]:
        raise HTTPException(status_code=400,detail=f"Not enough difficult variance in '{tag}' to build a full path")
    
    learning_path=[]

    start_node=random.choice(buckets["easy"])
    learning_path.append(start_node)

    def find_best_edge(current_node,next_bucket):
        current_idx=problem_id_to_index[current_node["problem_id"]]
        current_vector=problem_vectors[current_idx].reshape(1,-1)

        best_match=None
        highest_sim=-1

        for candidate in next_bucket:
            candidate_idx=problem_id_to_index[candidate["problem_id"]]
            candidate_vector=problem_vectors[candidate_idx].reshape(1,-1)

            sim=cosine_similarity(current_vector,candidate_vector)[0][0]

            if sim>highest_sim:
                highest_sim=sim
                best_match=candidate

        return best_match
    
    medium_node=find_best_edge(start_node,buckets["medium"])
    learning_path.append(medium_node)

    hard_node=find_best_edge(medium_node,buckets["hard"])
    learning_path.append(hard_node)

    return {
        "topic": tag,
        "path_type": "Progressive Difficulty (Semantic BFS)",
        "path": [
            {"step": 1, "logic": "Foundation", "problem": learning_path[0]},
            {"step": 2, "logic": "Extension (Similar to Step 1)", "problem": learning_path[1]},
            {"step": 3, "logic": "Mastery (Similar to Step 2)", "problem": learning_path[2]}
        ]
    }