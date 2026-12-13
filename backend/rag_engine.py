import os
from pathlib import Path
import pdfplumber
import chromadb
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.core import (
    Settings,
    VectorStoreIndex,
    StorageContext,
    Document,
)
from llama_index.llms.ollama import Ollama
from llama_index.embeddings.ollama import OllamaEmbedding

BASE_DATA_DIR = Path("/app/data")
BASE_DATA_DIR.mkdir(parents=True, exist_ok=True)

CHROMA_DB_DIR = Path("/app/chroma_db")
CHROMA_DB_DIR.mkdir(parents=True, exist_ok=True)

def get_session_data_dir(session_id: str) -> Path:
    safe_session_id = "".join(c if c.isalnum() or c in ('_', '.', '-') else '_' for c in session_id).lstrip('.') or "default"
    session_dir = BASE_DATA_DIR / safe_session_id
    session_dir.mkdir(parents=True, exist_ok=True)
    return session_dir

def load_pdfs_directly(session_dir: Path):
    """使用 pdfplumber 直接讀取 PDF 檔案，不轉成 Markdown，完美避免字型亂碼"""
    documents = []
    pdf_files = list(session_dir.glob("*.pdf"))
    
    for pdf_path in pdf_files:
        print(f"正在直接解析 PDF 內容: {pdf_path.name}")
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    text = page.extract_text() or ""
                    if text.strip():
                        doc = Document(
                            text=text,
                            metadata={
                                "file_name": pdf_path.name,
                                "page_label": str(page_num + 1)
                            }
                        )
                        documents.append(doc)
            print(f"成功直接讀取 PDF 並建立 {len(documents)} 頁文件節點: {pdf_path.name}")
        except Exception as e:
            print(f"直接讀取 PDF 失敗 {pdf_path.name}: {e}")
            
    return documents

def process_document_background(session_id: str, session_dir: Path):
    """背景非同步執行的直接載入與向量化任務"""
    try:
        print(f"[{session_id}] 開始背景執行：直接載入 PDF 並更新 ChromaDB 索引...")
        documents = load_pdfs_directly(session_dir)
        
        if not documents:
            print(f"[{session_id}] 警告: 未能從 PDF 中萃取出任何文字。")
            return

        ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
        Settings.llm = Ollama(model="llama3", base_url=ollama_base_url, request_timeout=300.0)
        Settings.embed_model = OllamaEmbedding(model_name="nomic-embed-text", base_url=ollama_base_url)

        db = chromadb.PersistentClient(path=str(CHROMA_DB_DIR))
        safe_session_id = "".join(c if c.isalnum() or c in ('_', '.', '-') else '_' for c in session_id)
        collection_name = f"rag_session_{safe_session_id}"
        
        try:
            db.delete_collection(collection_name)
        except Exception:
            pass
            
        chroma_collection = db.get_or_create_collection(collection_name)
        vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
        storage_context = StorageContext.from_defaults(vector_store=vector_store)

        VectorStoreIndex.from_documents(documents, storage_context=storage_context)
        print(f"[{session_id}] 背景任務完成：成功直接索引並持久化 {len(documents)} 頁文件！")
    except Exception as e:
        print(f"[{session_id}] 背景處理檔案時發生錯誤: {e}")

def initialize_rag_pipeline(session_id: str = "default", lang: str = "zh"):
    ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
    
    Settings.llm = Ollama(model="llama3", base_url=ollama_base_url, request_timeout=300.0)
    Settings.embed_model = OllamaEmbedding(model_name="nomic-embed-text", base_url=ollama_base_url)

    session_dir = get_session_data_dir(session_id)
    
    db = chromadb.PersistentClient(path=str(CHROMA_DB_DIR))
    safe_session_id = "".join(c if c.isalnum() or c in ('_', '.', '-') else '_' for c in session_id)
    collection_name = f"rag_session_{safe_session_id}"
    
    try:
        chroma_collection = db.get_collection(collection_name)
    except Exception:
        return None
        
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    try:
        index = VectorStoreIndex.from_vector_store(vector_store, storage_context=storage_context)
        query_engine = index.as_query_engine(streaming=True)
        
        # 根據傳入的 lang 參數，動態決定後端強制輸出的語言規範與關鍵字限制
        if lang == "zh":
            system_instruction = (
                "【絕對強制規範】:\n"
                "1. 你的最終輸出（包含摘要與詳細解答）**必須 100% 使用繁體中文**撰寫！絕對不可以使用英文回答。\n"
                "2. 若涉及專有名詞（例如學位名稱、學校、技術棧、人名），請在括號內保留英文原名以便對照。\n"
                "3. 關於關鍵字列表（`key_terms`），**必須維持為極簡短的短詞標籤**（例如：'Computer Science', 'GPA 3.46', 'Dean's List', 'HKMU'），**絕對不可包含完整學校全名、學位全名或長句子**！"
            )
        else:
            system_instruction = (
                "【Strict Rule】:\n"
                "1. Your final output (including summary and detailed answer) **must be 100% in English**!\n"
                "2. Ensure all explanations, summaries, and details are written in professional English.\n"
                "3. For key terms (`key_terms`), **keep each term strictly short** (e.g., 'Computer Science', 'GPA 3.46', 'Dean's List', 'HKMU'). **NEVER include long phrases, full university names, or complete sentences**."
            )

        from llama_index.core import PromptTemplate
        qa_prompt_tmpl_str = (
            f"你是一個專業的文件問答助手。請根據以下提供的上下文資訊，詳細且精準地回答使用者的問題。\n"
            f"{system_instruction}\n"
            "---------------------\n"
            "上下文資訊:\n"
            "{context_str}\n"
            "---------------------\n"
            "使用者問題: {query_str}\n"
            "請回答: "
        )
        qa_prompt_tmpl = PromptTemplate(qa_prompt_tmpl_str)
        query_engine.update_prompts({"response_synthesizer:text_qa_template": qa_prompt_tmpl})
        
        return query_engine
    except Exception:
        return None
