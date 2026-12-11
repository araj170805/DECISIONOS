from datetime import datetime
from pydantic import BaseModel, Field


class AnalystQueryRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    conversation_id: str | None = None


class SaveQueryRequest(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    question: str
    sql_query: str = ""


class MemoryCreateRequest(BaseModel):
    memory_type: str = Field(pattern="^(short_term|long_term|episodic|feedback)$")
    title: str = Field(min_length=2, max_length=200)
    content: str = Field(min_length=2, max_length=4000)
    metadata_json: dict = Field(default_factory=dict)
    importance_score: float = Field(default=0.8, ge=0.0, le=1.0)


class PreferenceCreateRequest(BaseModel):
    category: str = "inventory"
    pref_key: str = Field(min_length=2, max_length=100)
    pref_value: str = Field(min_length=1, max_length=255)
    description: str = ""


class FeedbackCreateRequest(BaseModel):
    recommendation_id: str | None = None
    feedback_type: str = Field(default="CORRECTION", pattern="^(ACCEPTED|REJECTED|CORRECTION)$")
    comment: str = Field(min_length=2, max_length=2000)


class MemoryDemoRequest(BaseModel):
    safety_stock_days_override: int | None = Field(default=None, ge=1, le=60)
    feedback_text: str = "Maintain 10 days of safety stock instead of the default 5 days."


class RestockDraftRequest(BaseModel):
    supplier_id: str | None = None
    warehouse_id: str | None = None
    include_risk_levels: list[str] = Field(default_factory=lambda: ["Critical", "High"])


class MemoryOut(BaseModel):
    id: str
    memory_type: str
    title: str
    content: str
    metadata_json: dict
    importance_score: float
    relevance_score: float | None = None
    created_at: datetime


class PreferenceOut(BaseModel):
    id: str
    category: str
    pref_key: str
    pref_value: str
    description: str
    is_active: bool
    updated_at: datetime
