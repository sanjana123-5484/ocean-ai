import json
from pathlib import Path
from typing import List

from .models import Email, PromptConfig, Draft

DATA_DIR = Path("data")
INBOX_PATH = DATA_DIR / "mock_inbox.json"
PROMPTS_PATH = DATA_DIR / "prompts.json"
DRAFTS_PATH = DATA_DIR / "drafts.json"


def load_emails() -> List[Email]:
    with INBOX_PATH.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return [Email(**e) for e in raw]


def save_emails(emails: List[Email]) -> None:
    # Saves back processed fields (category, action_items, draft_reply) into mock_inbox.json
    with INBOX_PATH.open("w", encoding="utf-8") as f:
        json.dump([e.dict() for e in emails], f, indent=2, ensure_ascii=False)


def load_prompts() -> PromptConfig:
    with PROMPTS_PATH.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return PromptConfig(**raw)


def save_prompts(prompts: PromptConfig) -> None:
    with PROMPTS_PATH.open("w", encoding="utf-8") as f:
        json.dump(prompts.dict(), f, indent=2, ensure_ascii=False)


def load_drafts() -> List[Draft]:
    if not DRAFTS_PATH.exists():
        return []
    with DRAFTS_PATH.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return [Draft(**d) for d in raw]


def save_drafts(drafts: List[Draft]) -> None:
    with DRAFTS_PATH.open("w", encoding="utf-8") as f:
        json.dump([d.dict() for d in drafts], f, indent=2, ensure_ascii=False)
