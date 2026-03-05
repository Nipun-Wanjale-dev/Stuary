import os
import cv2
import numpy as np
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r"C:\\Program Files\\Tesseract-OCR\\tesseract.exe"
from PIL import Image
from pdf2image import convert_from_path
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.llms import Ollama

# DB Directory
DB_DIR = "./faiss_db"

# Poppler path — hardcoded to avoid PATH issues on Windows
POPPLER_PATH = r"C:\poppler\Library\bin"

def preprocess_image_for_ocr(pil_image):
    """Enhance handwritten image quality before OCR."""
    # Convert PIL -> OpenCV
    img = np.array(pil_image)
    
    # Convert to grayscale
    if len(img.shape) == 3:
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    else:
        gray = img

    # Scale up (helps with small or low-DPI scans)
    scale = 2
    gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    # Denoise
    gray = cv2.fastNlMeansDenoising(gray, h=30)

    # Increase contrast with CLAHE (Contrast Limited Adaptive Histogram Equalization)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    gray = clahe.apply(gray)

    # Adaptive thresholding — best for uneven lighting in handwritten notes
    binary = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31, 15
    )

    # Back to PIL
    return Image.fromarray(binary)


def extract_text_from_pdf(pdf_path: str) -> list:
    """Read the PDF, use OCR to read handwriting, and return pages with text."""
    try:
        pages = convert_from_path(pdf_path, poppler_path=POPPLER_PATH)
    except Exception as e:
        raise RuntimeError(f"Failed to read PDF. Ensure Poppler is installed.\nError: {e}")

    extracted_pages = []
    for i, page_image in enumerate(pages):
        page_num = i + 1
        # Preprocess to improve handwriting recognition
        processed = preprocess_image_for_ocr(page_image)
        # Use Tesseract with legacy engine (oem 1) which handles handwriting better
        config = r'--oem 1 --psm 6'
        text = pytesseract.image_to_string(processed, config=config)
        # Clean up whitespace
        text = " ".join(text.split())
        if text.strip():
            extracted_pages.append({"page": page_num, "content": text})

    return extracted_pages

def chunk_text(extracted_pages: list) -> list:
    """Break it into small, meaningful sections."""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        length_function=len
    )

    chunks = []
    for page in extracted_pages:
        page_chunks = text_splitter.split_text(page["content"])
        for chunk in page_chunks:
            chunks.append({
                "page": page["page"],
                "content": chunk
            })

    return chunks

def store_in_db(chunks: list):
    """Convert to Numbers and Store It using the new PersistentClient API."""
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    texts = [chunk["content"] for chunk in chunks]
    metadatas = [{"page": str(chunk["page"])} for chunk in chunks]

    # Use FAISS
    vector_db = FAISS.from_texts(
        texts=texts,
        embedding=embeddings,
        metadatas=metadatas
    )
    vector_db.save_local(DB_DIR)

def search_database(query: str, top_k: int = 3):
    """Search — find the most relevant sections from the notes."""
    if not os.path.exists(DB_DIR):
        return []

    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    
    try:
        vector_db = FAISS.load_local(DB_DIR, embeddings, allow_dangerous_deserialization=True)
        results = vector_db.similarity_search_with_score(query, k=top_k)
        return results
    except Exception as e:
        print(f"Failed to load FAISS DB: {e}")
        return []

def generate_answer(query: str, retrieved_chunks: list) -> dict:
    """Generate an Answer using a local AI model based ONLY on the found sections."""

    if not retrieved_chunks:
        return {
            "answer": "I don't know.",
            "sources": []
        }

    context_parts = []
    sources = set()

    for doc, score in retrieved_chunks:
        page_num = doc.metadata.get("page", "Unknown")
        context_parts.append(f"--- PAGE {page_num} ---\n{doc.page_content}")
        sources.add(page_num)

    combined_context = "\n\n".join(context_parts)

    prompt = f"""
    You are an intelligent offline study assistant.
    Your job is to answer the user's question explicitly and ONLY using the context provided below.
    If the provided context does not contain the answer, you must honestly say EXACTLY: "I don't know."
    Do not make things up. Do not bring in outside information.

    CONTEXT:
    {combined_context}

    QUESTION: {query}

    ANSWER:
    """

    try:
        llm = Ollama(model="llama3", temperature=0.0)
        answer = llm.invoke(prompt)

        lower_ans = answer.lower()
        if "i don't know" in lower_ans or "i do not know" in lower_ans or "not mentioned" in lower_ans:
            answer = "I don't know."
            sources = set()

    except Exception as e:
        answer = f"Error communicating with local LLM. Ensure Ollama is running (`ollama run llama3`).\nDetails: {e}"
        sources = set()

    return {
        "answer": answer.strip(),
        "sources": list(sources),
        "context_used": combined_context
    }
