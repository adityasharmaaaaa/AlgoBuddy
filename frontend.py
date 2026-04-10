import streamlit as st
import requests

# Point to your FastAPI backend
API_URL = "http://localhost:8000"

st.set_page_config(page_title="DSA Smart Coach", page_icon="🧠", layout="wide")
st.title("🧠 DSA Smart Coach")

# Fetch available tags from the backend
@st.cache_data
def get_tags():
    try:
        response = requests.get(f"{API_URL}/tags")
        if response.status_code == 200:
            return response.json().get("available_tags", [])
    except Exception as e:
        st.sidebar.error("Backend not running!")
    return ["array", "dp", "trees"] # Fallback

tags = get_tags()

# Create two main tabs in the UI
tab1, tab2 = st.tabs(["🛣️ Learning Path Generator", "💬 AI Coach Explanation"])

# --- TAB 1: Learning Path ---
with tab1:
    st.header("Generate a Progressive Learning Path")
    selected_tag = st.selectbox("Choose a DSA topic to master:", tags)
    
    if st.button("Generate Path"):
        with st.spinner("Mapping semantic relationships..."):
            res = requests.get(f"{API_URL}/learning-path", params={"tag": selected_tag})
            
            if res.status_code == 200:
                path_data = res.json()["path"]
                
                # Display as nice visual cards
                cols = st.columns(3)
                for i, step in enumerate(path_data):
                    with cols[i]:
                        prob = step["problem"]
                        st.subheader(f"Step {step['step']}: {step['logic']}")
                        st.markdown(f"**{prob['title']}**")
                        st.caption(f"Difficulty: {prob.get('difficulty', 'Unknown').capitalize()}")
                        st.caption(f"Problem ID: `{prob['problem_id']}`")
                        st.write("Topics: ", ", ".join(prob.get('tags', [])))
            else:
                st.error(f"Error: {res.json().get('detail', 'Could not generate path.')}")

# --- TAB 2: RAG Explanation ---
with tab2:
    st.header("Ask the Coach")
    st.markdown("Stuck on a problem? Enter its ID and ask for a conceptual hint.")
    
    col1, col2 = st.columns([1, 3])
    with col1:
        prob_id = st.text_input("Problem ID (e.g., '1'):")
    with col2:
        user_query = st.text_input("What are you confused about?")
        
    if st.button("Ask Gemini Coach"):
        if not prob_id or not user_query:
            st.warning("Please enter both a Problem ID and a question.")
        else:
            with st.spinner("Analyzing your query and searching database..."):
                res = requests.get(f"{API_URL}/explain", params={"problem_id": prob_id, "user_query": user_query})
                
                if res.status_code == 200:
                    data = res.json()
                    st.success("Coach Response:")
                    st.write(data["coach_explanation"])
                    
                    # Show the RAG context in a dropdown!
                    with st.expander("🔍 View Context Retrieved by RAG"):
                        st.write("The AI referenced these similar problems to answer you:")
                        for item in data.get("retrieved_context", []):
                            st.markdown(item)
                else:
                    st.error(f"Error: {res.text}")