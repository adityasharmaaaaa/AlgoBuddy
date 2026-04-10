import json
import os

# ==========================================
# 1. Configuration & Helper Functions
# ==========================================

# This dictionary forces different platforms to speak the same language.
# Add more mappings here as you review your generated inverted_index.json!
tag_mapper = {
    "hash table": "hashing",
    "linked list": "linked lists",
    "math": "mathematics",
    "array": "arrays",
    "number theory": "mathematics" 
}

def normalize_tags(tags):
    """Lowercases tags and maps them to a standard vocabulary."""
    if not tags: return []
    return [tag_mapper.get(tag.lower(), tag.lower()) for tag in tags]

def get_cf_difficulty(rating):
    """Converts Codeforces integer ratings to LeetCode-style string difficulties."""
    if not rating:
        return "Unrated"
    if rating < 1200:
        return "Easy"
    elif 1200 <= rating <= 1800:
        return "Medium"
    else:
        return "Hard"

# ==========================================
# 2. Load Raw Data
# ==========================================

# Ensure files exist before trying to open them
if not os.path.exists('leetcode_problems_api.json') or not os.path.exists('codeforces_problems_api.json'):
    raise FileNotFoundError("Make sure your JSON files are in the same folder as this script.")

with open('leetcode_problems_api.json', 'r', encoding='utf-8') as f:
    lc_raw = json.load(f)

with open('codeforces_problems_api.json', 'r', encoding='utf-8') as f:
    cf_raw = json.load(f)

unified_problems = []

# ==========================================
# 3. Unify LeetCode Data
# ==========================================
for prob in lc_raw:
    unified_problems.append({
        "problem_id": prob.get("problem_id"),
        "platform": "LeetCode",
        "title": prob.get("title"),
        "difficulty": prob.get("difficulty_score"),
        "tags": normalize_tags(prob.get("tags", [])),
        "url": prob.get("url")
    })

# ==========================================
# 4. Unify Codeforces Data
# ==========================================
for prob in cf_raw:
    contest_id = prob.get("contest_id")
    index = prob.get("index")
    
    # Construct the unique ID and URL
    unique_id = f"cf_{contest_id}_{index}"
    problem_url = f"https://codeforces.com/contest/{contest_id}/problem/{index}"
    
    unified_problems.append({
        "problem_id": unique_id,
        "platform": "Codeforces",
        "title": prob.get("name"),
        "difficulty": get_cf_difficulty(prob.get("rating")),
        "tags": normalize_tags(prob.get("tags", [])),
        "url": problem_url
    })

# ==========================================
# 5. Build the Inverted Index (DSA Layer)
# ==========================================
inverted_index = {}

for prob in unified_problems:
    prob_id = prob["problem_id"]
    for tag in prob["tags"]:
        # If the tag doesn't exist in our dictionary yet, initialize it with an empty list
        if tag not in inverted_index:
            inverted_index[tag] = []
        
        # Append the problem ID to the tag's list
        inverted_index[tag].append(prob_id)

# ==========================================
# 6. Export the Final Cleaned Data
# ==========================================
with open('unified_problems.json', 'w', encoding='utf-8') as f:
    json.dump(unified_problems, f, indent=4)

with open('inverted_index.json', 'w', encoding='utf-8') as f:
    json.dump(inverted_index, f, indent=4)

print(f"✅ Success! Processed {len(unified_problems)} total problems.")
print(f"✅ Generated inverted index with {len(inverted_index)} unique tags.")