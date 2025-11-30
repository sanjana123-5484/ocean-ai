from typing import List, Dict, Optional
import os
import json

from .models import Email, PromptConfig, Draft
from .storage import load_drafts, save_drafts

import google.generativeai as genai
from dotenv import load_dotenv

# Load .env and configure Gemini
load_dotenv()
GEMINI_KEY = os.getenv("GEMINI_API_KEY")

if GEMINI_KEY:
    genai.configure(api_key=GEMINI_KEY)


# Optionally override with GEMINI_MODEL in .env. If not provided, we'll
# try to pick a suitable model from genai.list_models() at runtime.
def _select_model_name_from_api() -> Optional[str]:
    """Return a short model name (e.g. 'gemini-2.5-flash') or None.

    Strategy: prefer recent 'flash' or 'pro' Gemini-family models and skip
    image/embedding-only models. This is defensive: the app will try the
    chosen model and fall back to other candidates if it fails.
    """
    try:
        for m in genai.list_models():
            # model object may be a string or have a 'name' attribute
            full = getattr(m, "name", None) or str(m)
            if not full:
                continue
            # full often looks like 'models/gemini-2.5-flash' -> get short name
            short = full.split("/", 1)[1] if full.startswith("models/") else full

            # skip non-text models
            low = short.lower()
            if any(x in low for x in ("embedding", "imagen", "veo", "image", "embed")):
                continue

            # prefer explicit flash/pro families
            if "flash" in low or "pro" in low or "gemma" in low:
                return short

        # fallback: return first gemini-like model if present
        for m in genai.list_models():
            full = getattr(m, "name", None) or str(m)
            short = full.split("/", 1)[1] if full.startswith("models/") else full
            if "gemini" in short.lower():
                return short
    except Exception:
        return None
    return None


class EmailAgent:
    def __init__(self, prompts: PromptConfig):
        self.prompts = prompts

    # ------------------------
    # Gemini LLM helper
    # ------------------------
    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        """
        Send formatted prompt to Gemini and return the response text.
        """
        if not GEMINI_KEY:
            return (
                "Gemini API key not configured. "
                "Set GEMINI_API_KEY in a .env file in the project root."
            )

        # Determine model: allow override via GEMINI_MODEL, else pick from API
        env_model = os.getenv("GEMINI_MODEL")
        model_name = env_model or _select_model_name_from_api()
        if not model_name:
            # final safe default (was used previously in examples)
            model_name = "gemini-2.5-flash"

        combined = f"""
SYSTEM INSTRUCTIONS:
{system_prompt}

USER INPUT:
{user_prompt}
"""

        # Try the chosen model; if it fails (not found / unsupported),
        # iterate other candidate models from the API and try those.
        last_exc: Optional[Exception] = None
        tried = set()
        candidates = [model_name]
        try:
            for m in genai.list_models():
                full = getattr(m, "name", None) or str(m)
                short = full.split("/", 1)[1] if full.startswith("models/") else full
                if short not in candidates:
                    candidates.append(short)
        except Exception:
            # If list_models fails, we'll just try the single candidate
            pass

        response = None
        for cand in candidates:
            if not cand or cand in tried:
                continue
            tried.add(cand)
            try:
                model = genai.GenerativeModel(cand)
                response = model.generate_content(combined)
                break
            except Exception as e:
                last_exc = e
                # try next candidate
                continue

        if response is None:
            # Nothing worked; re-raise the last exception so caller sees the error
            if last_exc:
                raise last_exc
            else:
                raise RuntimeError("No model available to generate content")

        # Sometimes response.text may not exist; handle safely
        try:
            return (response.text or "").strip()
        except Exception:
            return str(response)

    # ------------------------
    # Categorization (rule-based)
    # ------------------------
    def categorize_email(self, email: Email) -> str:
        """
        Simple heuristic categorization to keep it deterministic.
        You could also send this to Gemini if you want pure LLM behavior.
        """
        text = f"{email.subject}\n{email.body}".lower()

        if "unsubscribe" in text or "newsletter" in text:
            category = "Newsletter"
        elif "win a free" in text or "prize" in text or "congratulations" in text:
            category = "Spam"
        elif any(word in text for word in ["deadline", "prepare", "complete", "assigned", "please", "must"]):
            category = "To-Do"
        elif any(word in text for word in ["urgent", "incident", "production"]):
            category = "Important"
        else:
            category = "Important"

        email.category = category
        return category

    # ------------------------
    # Action items (Gemini)
    # ------------------------
    def extract_action_items(self, email: Email) -> List[Dict[str, str]]:
        """
        Use Gemini to extract structured action items from the email.
        Tries to parse JSON; falls back to free text.
        """
        system_prompt = "You are an assistant that extracts clear, structured tasks from emails."

        user_prompt = f"""{self.prompts.action_item_prompt}

EMAIL:
Subject: {email.subject}
Body:
{email.body}
"""

        answer = self._call_llm(system_prompt, user_prompt)
        actions: List[Dict[str, str]] = []

        # Try to parse as JSON list
        try:
            parsed = json.loads(answer)
            if isinstance(parsed, list):
                # Ensure each item is a dict with task & deadline keys if possible
                normalized = []
                for item in parsed:
                    if isinstance(item, dict):
                        task = str(item.get("task", "")).strip()
                        deadline = str(item.get("deadline", "Unknown")).strip()
                        normalized.append({"task": task, "deadline": deadline})
                    else:
                        normalized.append({"task": str(item), "deadline": "Unknown"})
                actions = normalized
            else:
                actions = [{"task": str(parsed), "deadline": "Unknown"}]
        except Exception:
            # If not valid JSON, store the raw text as one "task"
            if answer:
                actions = [{"task": answer, "deadline": "Unknown"}]
            else:
                actions = []

        email.action_items = actions
        return actions

    # ------------------------
    # Auto-reply drafting (Gemini)
    # ------------------------
    def draft_auto_reply(self, email: Email) -> str:
        system_prompt = "You are an assistant that drafts polite, professional email replies."

        user_prompt = f"""{self.prompts.auto_reply_prompt}

Original email:
Subject: {email.subject}
Body:
{email.body}
"""

        reply = self._call_llm(system_prompt, user_prompt)
        email.draft_reply = reply
        return reply

    # ------------------------
    # Chat about a specific email (Gemini)
    # ------------------------
    def chat_about_email(self, email: Email, user_query: str) -> str:
        system_prompt = f"""
You are an email productivity assistant.

Categorization Prompt:
{self.prompts.categorization_prompt}

Action Item Prompt:
{self.prompts.action_item_prompt}

Auto Reply Prompt:
{self.prompts.auto_reply_prompt}
"""

        content = f"""
EMAIL:
FROM: {email.sender}
SUBJECT: {email.subject}
BODY:
{email.body}

USER QUESTION:
{user_query}
"""

        return self._call_llm(system_prompt, content)

    # ------------------------
    # Draft storage
    # ------------------------
    def create_draft(
        self,
        subject: str,
        body: str,
        email_id: Optional[int] = None,
        metadata: Optional[Dict[str, str]] = None
    ) -> Draft:
        drafts = load_drafts()
        new_id = (max((d.id for d in drafts), default=0) + 1) if drafts else 1

        draft = Draft(
            id=new_id,
            email_id=email_id,
            subject=subject,
            body=body,
            metadata=metadata or {}
        )
        drafts.append(draft)
        save_drafts(drafts)
        return draft
