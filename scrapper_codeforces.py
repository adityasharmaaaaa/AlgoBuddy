import requests
import json

# The official Codeforces API endpoint for all problems
API_URL = "https://codeforces.com/api/problemset.problems"

print("Fetching problems from Codeforces API...")
response = requests.get(API_URL)

if response.status_code == 200:
    data = response.json()
    
    if data["status"] == "OK":
        # The API returns a 'problems' list and a 'problemStatistics' list
        raw_problems = data["result"]["problems"]
        all_problems = []
        
        for p in raw_problems:
            # We filter and format to match your desired schema!
            all_problems.append({
                "contest_id": str(p.get("contestId", "")),
                "index": p.get("index", ""),
                "name": p.get("name", ""),
                "rating": p.get("rating", None),
                "tags": p.get("tags", [])
            })
            
        # Save to JSON
        with open("codeforces_problems_api.json", "w", encoding="utf-8") as f:
            json.dump(all_problems, f, indent=4, ensure_ascii=False)
            
        print(f"Success! Saved {len(all_problems)} problems to JSON.")
    else:
        print("API returned an error state.")
else:
    print(f"Failed to connect. Status code: {response.status_code}")