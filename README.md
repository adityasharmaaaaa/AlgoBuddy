# 🧠 DSA Smart Coach

An AI-powered Data Structures and Algorithms tutor. This API and UI stack uses classical $O(1)$ lookups combined with semantic search (MiniLM) and a Retrieval-Augmented Generation (RAG) pipeline powered by Google Gemini to help students master DSA concepts.

## Features
* **Semantic Search:** Finds problems based on natural language descriptions.
* **Graph-Based Learning Paths:** Dynamically generates Easy -> Medium -> Hard progressive curriculums.
* **AI RAG Coach:** Explains algorithmic concepts without giving away the direct code solution.

## Tech Stack
* Backend: FastAPI, Python
* AI/ML: SentenceTransformers, Google GenAI SDK (Gemini 2.5 Flash)
* Frontend: Streamlit