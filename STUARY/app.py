import streamlit as st
import os
import tempfile
import rag_engine

# Must be the first Streamlit command
st.set_page_config(page_title="STUARY", page_icon="📝", layout="wide")
# Add a blue‑to‑white gradient background
st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(to bottom, #0000ff, #ffffff);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📚 STUARY")
st.markdown("Upload your handwritten PDF notes, and I will strictly use them to answer your questions offline.")

# Sidebar for Setup / Document Upload
with st.sidebar:
    st.header("1. Upload Notes")
    st.markdown("Read the PDF, extract handwriting via OCR, and build the local AI database.")
    
    uploaded_file = st.file_uploader("Upload PDF", type=["pdf"])
    
    if st.button("Process PDF") and uploaded_file:
        with st.spinner("Step 1 & 2: Running OCR and Chunking text..."):
            # Save uploaded file temporarily for convert_from_path to read
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                    tmp.write(uploaded_file.getvalue())
                    tmp_path = tmp.name
                
                # Extract and chunk
                pages = rag_engine.extract_text_from_pdf(tmp_path)
                chunks = rag_engine.chunk_text(pages)
                
                st.success(f"Extracted {len(pages)} pages into {len(chunks)} searchable chunks.")
                
            except Exception as e:
                st.error(f"Failed to process PDF: {e}")
                st.stop()
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
                    
        with st.spinner("Step 3 & 4: Converting to Embeddings and Storing locally..."):
            try:
                rag_engine.store_in_db(chunks)
                st.success("Database updated successfully! Ready for questions.")
            except Exception as e:
                st.error(f"Failed to build vector database: {e}")

# Main Chat Interface
st.header("2. Ask Questions")
st.markdown("I will find relevant sections, use a local LLM to generate the answer, and cite the source.")

if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Ask a question based on your uploaded notes..."):
    # Add user message to state
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Search and Generate Answer
    with st.chat_message("assistant"):
        with st.spinner("Step 5: Searching Vector DB..."):
            retrieved_chunks = rag_engine.search_database(prompt, top_k=3)
            
        with st.spinner("Step 6: Generating answer using local LLM..."):
            result = rag_engine.generate_answer(prompt, retrieved_chunks)

        answer = result["answer"]
        sources = result["sources"]
        
        # Step 7: Show It
        display_text = f"**Answer:** {answer}"
        if sources:
            source_str = ", ".join([f"Page {s}" for s in sources])
            display_text += f"\n\n*Sources: {source_str}*"
        
        st.markdown(display_text)
        
        # Add to history
        st.session_state.messages.append({"role": "assistant", "content": display_text})
        
        # Extro info expander for debugging / transparency
        with st.expander("Show Retrieved Context Used by LLM"):
            if result.get("context_used"):
                st.text(result["context_used"])
            else:
                st.text("No context retrieved.")

