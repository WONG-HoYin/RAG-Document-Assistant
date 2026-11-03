# 1. 使用輕量級且穩定的 Python 3.11 基礎映像檔
FROM python:3.11-slim

# 2. 設定工作目錄
WORKDIR /app

# 3. 安裝系統級相依套件（加入 tesseract-ocr 與 poppler-utils 供 pdf2image 使用）
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    tesseract-ocr \
    tesseract-ocr-chi-tra \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

# 4. 先複製 requirements.txt 並安裝，利用 Docker 快取機制加快後續建置速度
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. 複製專案所有程式碼到容器內
COPY . .

# 6. 暴露後端與前端的 Port
EXPOSE 8000
EXPOSE 8501

# 7. 預設執行指令（可由 docker-compose 覆寫）
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]