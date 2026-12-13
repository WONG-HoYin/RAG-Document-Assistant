from fastapi import FastAPI, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import shutil
import os
import json
from llama_index.core.output_parsers import PydanticOutputParser
from backend.rag_engine import initialize_rag_pipeline, get_session_data_dir, process_document_background
from backend.schemas import RAGStructuredResponse

app = FastAPI(title="RAG Document Assistant API", version="1.0.0")

MAX_UPLOAD_SIZE = 20 * 1024 * 1024  # 20MB

class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, description="使用者查詢問題")
    session_id: str = Field(default="default", description="對話工作階段 ID")
    lang: str = Field(default="zh", description="語系設定 (zh/en)")

@app.post("/api/query")
def query_knowledge_base(request: QueryRequest):
    try:
        print(f"[{request.session_id}] 收到使用者問題 (語系: {request.lang}): {request.question}")
        # 帶入 lang 參數初始化對應語系的 RAG Pipeline
        query_engine = initialize_rag_pipeline(request.session_id, lang=request.lang)
        
        if query_engine is None:
            def empty_response():
                yield "⚠️ 目前此對話知識庫中尚無可用索引，請確認檔案是否仍在背景處理中，或請先上傳檔案！"
            return StreamingResponse(empty_response(), media_type="text/event-stream")
        
        parser = PydanticOutputParser(RAGStructuredResponse)
        fmt_query = parser.format(
            f"請根據知識庫內容回答以下問題，並務必嚴格按照指定 JSON 格式輸出：\n{request.question}"
        )
        
        response = query_engine.query(fmt_query)
        
        def generate():
            for text in response.response_gen:
                yield text
            
            sources = []
            if hasattr(response, "source_nodes"):
                for node in response.source_nodes:
                    file_name = node.metadata.get("file_name", "未知檔案")
                    snippet = node.node.get_content()[:200].replace("\n", " ")
                    score = getattr(node, "score", 0.0)
                    sources.append({
                        "file_name": file_name,
                        "snippet": snippet,
                        "score": round(score, 3) if score else 0.0
                    })
            
            if sources:
                yield "\n\n__SOURCE_REF__:" + json.dumps(sources, ensure_ascii=False)
                
        return StreamingResponse(generate(), media_type="text/event-stream")
    except Exception as e:
        print(f"查詢時發生錯誤: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
        
@app.post("/api/upload")
async def upload_document(
    background_tasks: BackgroundTasks, 
    file: UploadFile = File(...), 
    session_id: str = Form(default="default")
):
    filename = os.path.basename(file.filename or "")
    if not filename or not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    try:
        session_data_dir = get_session_data_dir(session_id)
        file_path = os.path.join(session_data_dir, filename)

        written = 0
        too_large = False
        with open(file_path, "wb") as buffer:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > MAX_UPLOAD_SIZE:
                    too_large = True
                    break
                buffer.write(chunk)

        if too_large:
            os.remove(file_path)
            raise HTTPException(status_code=413, detail="File is too large (max 20MB)")
            
        print(f"[{session_id}] 成功接收並儲存檔案: {filename}")
        background_tasks.add_task(process_document_background, session_id, session_data_dir)
        
        return {
            "filename": filename, 
            "status": "Upload accepted. Processing PDF/OCR and indexing in background."
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"上傳檔案時發生錯誤: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
