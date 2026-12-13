# Experimental evaluation script. Install requirements-eval.txt first.
# Note: only 2 sample questions and no ground-truth answers, so results are indicative only.

import os
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevance
from llama_index.llms.ollama import Ollama
from llama_index.embeddings.ollama import OllamaEmbedding
from backend.rag_engine import initialize_rag_pipeline

def run_rag_evaluation(session_id: str = "default"):
    print(f"開始針對工作階段 [{session_id}] 執行 RAGAs 評估管線...")
    
    # 1. 取得該 session 的查詢引擎
    query_engine = initialize_rag_pipeline(session_id)
    if query_engine is None:
        print("⚠️ 錯誤: 該知識庫中沒有索引，無法進行評估。")
        return

    # 2. 定義測試資料集（包含問題、模型實際生成的回答、檢索出來的 Contexts）
    # 在實際專案中，你可以從真實業務文檔中挑選 10-20 個標準問答對
    eval_questions = [
        "請總結這份文件的核心目標與專案架構。",
        "系統中關於資料持久化是怎麼設計的？"
    ]
    
    questions = []
    answers = []
    contexts = []
    
    for q in eval_questions:
        print(f"正在測試問題: {q}")
        response = query_engine.query(q)
        
        # 收集生成的回答
        ans_text = str(response)
        answers.append(ans_text)
        questions.append(q)
        
        # 收集檢索到的 Contexts
        ctx_list = [node.node.get_content() for node in response.source_nodes] if hasattr(response, "source_nodes") else []
        contexts.append(ctx_list)

    # 3. 組合為 RAGAs 所需的 Dataset 格式
    data = {
        "question": questions,
        "answer": answers,
        "contexts": contexts,
    }
    dataset = Dataset.from_dict(data)

    # 4. 設定 RAGAs 底層使用的 LLM 與 Embedding (對齊 Ollama 確保評估環境一致)
    ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
    eval_llm = Ollama(model="llama3", base_url=ollama_base_url)
    eval_embeddings = OllamaEmbedding(model_name="nomic-embed-text", base_url=ollama_base_url)

    # 5. 執行評估
    print("正在計算 Faithfulness 與 Answer Relevance 指標...")
    result = evaluate(
        dataset=dataset,
        metrics=[faithfulness, answer_relevance],
        llm=eval_llm,
        embeddings=eval_embeddings
    )

    print("\n========== RAGAs 評估結果報告 ==========")
    print(result)
    df = result.to_pandas()
    print(df[["question", "faithfulness", "answer_relevance"]])
    print("========================================")
    
    # 可將結果儲存為 CSV 供履歷展示或數據分析
    df.to_csv(f"/app/rag_eval_result_{session_id}.csv", index=False, encoding="utf-8-sig")
    print(f"評估報告已儲存至 rag_eval_result_{session_id}.csv")

if __name__ == "__main__":
    run_rag_evaluation("default")
