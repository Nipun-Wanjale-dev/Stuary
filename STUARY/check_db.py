import os
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

DB_DIR = "./faiss_db"

def check_db():
    if not os.path.exists(DB_DIR):
        print("FAISS DB does not exist.")
        return
    
    try:
        embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        vector_db = FAISS.load_local(DB_DIR, embeddings, allow_dangerous_deserialization=True)
        
        # Get all docs
        docstore = vector_db.docstore._dict
        
        print(f"Total chunks in DB: {len(docstore)}")
        
        # Print first 3 chunks to see OCR quality
        for i, (k, doc) in enumerate(docstore.items()):
            if i >= 3:
                break
            print(f"\n--- Chunk {i+1} (Page {doc.metadata.get('page')}) ---")
            print(doc.page_content)
            
    except Exception as e:
        print(f"Error checking DB: {e}")

if __name__ == "__main__":
    check_db()
