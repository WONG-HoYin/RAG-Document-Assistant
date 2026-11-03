from pydantic import BaseModel, Field
from typing import List, Optional

class RAGStructuredResponse(BaseModel):
    summary: str = Field(
        ..., 
        description="一句話精簡摘要（50字以內）"
    )
    detailed_answer: str = Field(
        ..., 
        description="詳細解答內容，條列清晰"
    )
    key_terms: List[str] = Field(
        default_factory=list, 
        description="解答中提及的關鍵技術或專案關鍵字列表"
    )
    confidence_level: str = Field(
        ..., 
        description="解答信賴度評估：High, Medium, 或 Low"
    )