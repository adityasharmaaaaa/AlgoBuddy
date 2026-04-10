import requests
import json
import time

# LeetCode's single GraphQL endpoint
API_URL = "https://leetcode.com/graphql"

GRAPHQL_QUERY = """
query problemsetQuestionList($categorySlug: String, $limit: Int, $skip: Int, $filters: QuestionListFilterInput) {
  problemsetQuestionList: questionList(
    categorySlug: $categorySlug
    limit: $limit
    skip: $skip
    filters: $filters
  ) {
    total: totalNum
    questions: data {
      frontendQuestionId: questionFrontendId
      title
      titleSlug
      difficulty
      paidOnly: isPaidOnly
      topicTags {
        name
      }
    }
  }
}
"""

headers = {
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36" 
}

all_problems = []
skip = 0
limit = 100
total_expected = None

print("Starting LeetCode problem extraction...")

while True:
    variables = {
        "categorySlug": "algorithms",
        "skip": skip,
        "limit": limit, 
        "filters": {}
    }

    payload = {
        "query": GRAPHQL_QUERY,
        "variables": variables
    }

    print(f"Fetching problems {skip} to {skip + limit}...")
    response = requests.post(API_URL, json=payload, headers=headers)

    if response.status_code == 200:
        data = response.json()
        
        # Get the total number of problems on the first request just for our info
        if total_expected is None:
            total_expected = data.get("data", {}).get("problemsetQuestionList", {}).get("total", 0)
            print(f"Total algorithms problems found on LeetCode: {total_expected}")

        questions = data.get("data", {}).get("problemsetQuestionList", {}).get("questions", [])
        
        # If the API returns an empty list, we've reached the end!
        if not questions:
            print("No more problems returned. Scraping complete.")
            break
        
        for q in questions:
            # Skip premium problems
            if q.get("paidOnly"):
                continue
                
            tags = [tag["name"] for tag in q.get("topicTags", [])]
            
            all_problems.append({
                "problem_id": f"lc_{q.get('frontendQuestionId')}",
                "platform": "LeetCode",
                "title": q.get("title"),
                "difficulty_score": q.get("difficulty"),
                "tags": tags,
                "url": f"https://leetcode.com/problems/{q.get('titleSlug')}/"
            })
        
        # Increment our skip counter for the next loop iteration
        skip += limit
        
        # BE POLITE TO SERVERS: Sleep for a second so LeetCode doesn't ban us
        time.sleep(1)
        
    else:
        print(f"Failed to connect. Status code: {response.status_code}")
        print(response.text)
        break

# Save to JSON after the while loop finishes
print(f"Saving {len(all_problems)} free problems to JSON...")
with open("leetcode_problems_api.json", "w", encoding="utf-8") as f:
    json.dump(all_problems, f, indent=4, ensure_ascii=False)
    
print("Success! Data pipeline Phase 1 (LeetCode) complete.")