import streamlit as st
import requests
import json
import os
from i18n import get_text

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

st.set_page_config(page_title="Enterprise RAG Assistant", layout="wide")

# 1. 初始化語言設定 (預設繁體中文 zh)
if "lang" not in st.session_state:
    st.session_state.lang = "zh"

# 2. 初始化多對話狀態管理
if "sessions" not in st.session_state:
    st.session_state.sessions = {"預設主題": []}
if "current_session" not in st.session_state:
    st.session_state.current_session = "預設主題"

# 輔助函式：快速獲取當前語言文字
t = lambda key: get_text(st.session_state.lang, key)

# 3. 側邊欄控制項
with st.sidebar:
    # 🌐 語言切換選單
    selected_lang = st.radio(
        t("select_lang"),
        options=["繁體中文", "English"],
        index=0 if st.session_state.lang == "zh" else 1,
        horizontal=True
    )
    new_lang = "zh" if selected_lang == "繁體中文" else "en"
    if new_lang != st.session_state.lang:
        st.session_state.lang = new_lang
        st.rerun()

    st.divider()
    st.header(t("sidebar_header"))
    
    # 新增主題
    session_name_input = st.text_input(t("new_session"), placeholder=t("enter_session_name"))
    if st.button(t("create_session_btn")):
        if session_name_input and session_name_input not in st.session_state.sessions:
            st.session_state.sessions[session_name_input] = []
            st.session_state.current_session = session_name_input
            st.rerun()

    # 切換主題
    st.session_state.current_session = st.selectbox(
        t("select_session"), 
        list(st.session_state.sessions.keys())
    )
    
    current_session_id = st.session_state.current_session
    
    st.divider()
    st.header(t("upload_header"))
    uploaded_file = st.file_uploader(f"{t('upload_header')} [{current_session_id}]", type=["pdf", "md", "txt"])
    if uploaded_file is not None:
        if st.button(t("upload_btn")):
            files = {"file": (uploaded_file.name, uploaded_file.getvalue())}
            data = {"session_id": current_session_id}
            try:
                res = requests.post(f"{BACKEND_URL}/api/upload", files=files, data=data)
                if res.status_code == 200:
                    st.success(f"{t('upload_success')} ({uploaded_file.name})")
                else:
                    st.error(f"{t('upload_error')} (Status: {res.status_code})")
            except Exception as e:
                st.error(f"{t('upload_error')} {e}")

# 4. 主畫面標題
st.title(t("title"))
st.markdown("結合 **LlamaIndex + ChromaDB + Ollama (Llama 3)** 與 **Pydantic Guardrails** 的結構化 RAG 助手。")

messages = st.session_state.sessions[current_session_id]

# 5. 解析 Pydantic Guardrails 結構化 JSON 輸出
def render_parsed_response(raw_text):
    try:
        start = raw_text.find('{')
        end = raw_text.rfind('}') + 1
        if start != -1 and end != -1:
            json_str = raw_text[start:end]
            data = json.loads(json_str)
            
            st.info(f"**{t('summary')}**: {data.get('summary', 'N/A')}")
            st.markdown(f"**{t('detail')}**:\n{data.get('detailed_answer', 'N/A')}")
            
            col1, col2 = st.columns(2)
            with col1:
                terms = data.get('key_terms', [])
                if terms:
                    st.caption("**Key Terms**: " + " | ".join([f"`{t_item}`" for t_item in terms]))
            with col2:
                conf = data.get('confidence_level', 'Medium')
                st.caption(f"**{t('confidence')}**: `{conf}`")
            return
    except Exception:
        pass
    st.markdown(raw_text)

# 6. 渲染歷史對話紀錄
for message in messages:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant":
            render_parsed_response(message["content"])
        else:
            st.markdown(message["content"])
            
        if "sources" in message and message["sources"]:
            with st.expander(t("source_title")):
                for idx, src in enumerate(message["sources"], 1):
                    st.markdown(f"**{idx}. 檔案:** `{src['file_name']}` (相關度分數: `{src['score']}`)")
                    st.caption(f"內容摘要: {src['snippet']}...")

# 7. 提問與串流處理（帶入 lang 參數與介面語言前綴）
if prompt := st.chat_input(f"{t('chat_placeholder')} [{current_session_id}]"):
    messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""
        sources_data = []
        
        # 結合介面語言前綴與 lang 參數，讓後端雙管齊下強制對應語系
        prompt_prefix = t("query_prompt_prefix")
        query_payload = {
            "question": f"{prompt_prefix}\n{prompt}", 
            "session_id": current_session_id,
            "lang": st.session_state.lang  # 傳遞語言代碼給後端 rag_engine
        }
        
        try:
            response = requests.post(
                f"{BACKEND_URL}/api/query",
                json=query_payload,
                stream=True
            )
            
            for chunk in response.iter_content(chunk_size=1024, decode_unicode=True):
                if chunk:
                    full_response += chunk
                    if "__SOURCE_REF__:" in full_response:
                        text_part, json_part = full_response.split("__SOURCE_REF__:")
                        try:
                            sources_data = json.loads(json_part)
                        except:
                            sources_data = []
                        message_placeholder.markdown(text_part + "▌")
                    else:
                        message_placeholder.markdown(full_response + "▌")
            
            if "__SOURCE_REF__:" in full_response:
                text_part, _ = full_response.split("__SOURCE_REF__:")
                full_response = text_part
            
            message_placeholder.empty()
            with message_placeholder.container():
                render_parsed_response(full_response)
                
            if sources_data:
                with st.expander(t("source_title")):
                    for idx, src in enumerate(sources_data, 1):
                        st.markdown(f"**{idx}. 檔案:** `{src['file_name']}` (相關度分數: `{src['score']}`)")
                        st.caption(f"內容摘要: {src['snippet']}...")
                        
        except Exception as e:
            full_response = f"Connection error: {str(e)}"
            message_placeholder.markdown(full_response)
            sources_data = []
            
        messages.append({
            "role": "assistant", 
            "content": full_response,
            "sources": sources_data
        })