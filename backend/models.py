from typing import List, Optional, Dict
from pydantic import BaseModel


class Email(BaseModel):
    id: int
    sender: str
    subject: str
    body: str
    timestamp: str
    category: Optional[str] = None
    action_items: Optional[List[Dict[str, str]]] = None
    draft_reply: Optional[str] = None


class PromptConfig(BaseModel):
    categorization_prompt: str
    action_item_prompt: str
    auto_reply_prompt: str


class Draft(BaseModel):
    id: int
    email_id: Optional[int] = None  # None for brand new emails
    subject: str
    body: str
    metadata: Dict[str, str] = {}
