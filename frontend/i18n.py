TRANSLATIONS = {
    "zh": {
        "title": "🤖 企業級 RAG 知識庫助手",
        "sidebar_header": "⚙️ 系統設定",
        "select_lang": "🌐 選擇語言 / Language",
        "select_session": "📂 選擇對話主題 (Session)",
        "new_session": "➕ 新增主題",
        "enter_session_name": "請輸入新主題名稱...",
        "create_session_btn": "建立主題",
        "upload_header": "📄 上傳文件 (PDF / TXT)",
        "upload_btn": "上傳並建立向量索引",
        "chat_placeholder": "請輸入你的問題...",
        "source_title": "🔍 參考來源與相似度分數",
        "summary": "摘要",
        "detail": "詳細解答",
        "confidence": "信賴度評估",
        "upload_success": "檔案已接受，正在背景處理與建立向量索引...",
        "upload_error": "上傳失敗：",
        "query_prompt_prefix": "請使用繁體中文回答以下問題："
    },
    "en": {
        "title": "🤖 Enterprise RAG Assistant",
        "sidebar_header": "⚙️ System Settings",
        "select_lang": "🌐 Select Language / 選擇語言",
        "select_session": "📂 Select Chat Session",
        "new_session": "➕ New Session",
        "enter_session_name": "Enter new session name...",
        "create_session_btn": "Create Session",
        "upload_header": "📄 Upload Documents (PDF / TXT)",
        "upload_btn": "Upload & Index Vector Store",
        "chat_placeholder": "Ask a question about your documents...",
        "source_title": "🔍 Source References & Similarity Scores",
        "summary": "Summary",
        "detail": "Detailed Answer",
        "confidence": "Confidence Rating",
        "upload_success": "Upload accepted. Processing and indexing in background...",
        "upload_error": "Upload failed: ",
        "query_prompt_prefix": "Please answer the following question strictly in English:"
    }
}

def get_text(lang: str, key: str) -> str:
    return TRANSLATIONS.get(lang, TRANSLATIONS["zh"]).get(key, key)