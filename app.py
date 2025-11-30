import streamlit as st
from typing import List
import pandas as pd

from backend.storage import (
    load_emails,
    save_emails,
    load_prompts,
    save_prompts,
    load_drafts,
)
from backend.models import Email, PromptConfig
from backend.agent import EmailAgent


# --------------------------
# Helpers for Streamlit state
# --------------------------
def init_state():
    if "emails" not in st.session_state:
        st.session_state.emails: List[Email] = load_emails()
    if "prompts" not in st.session_state:
        st.session_state.prompts: PromptConfig = load_prompts()
    if "agent" not in st.session_state:
        st.session_state.agent = EmailAgent(st.session_state.prompts)
    if "selected_email_index" not in st.session_state:
        st.session_state.selected_email_index = 0
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []


def emails_to_dataframe(emails: List[Email]) -> pd.DataFrame:
    data = []
    for e in emails:
        data.append({
            "ID": e.id,
            "Sender": e.sender,
            "Subject": e.subject,
            "Timestamp": e.timestamp,
            "Category": e.category or "",
        })
    return pd.DataFrame(data)


# --------------------------
# Sidebar: Prompt brain config
# --------------------------
def sidebar_prompt_config():
    st.sidebar.header("Prompt Brain Configuration")

    prompts: PromptConfig = st.session_state.prompts

    cat_prompt = st.sidebar.text_area(
        "Categorization Prompt",
        value=prompts.categorization_prompt,
        height=120
    )
    action_prompt = st.sidebar.text_area(
        "Action Item Prompt",
        value=prompts.action_item_prompt,
        height=120
    )
    auto_reply_prompt = st.sidebar.text_area(
        "Auto-Reply Draft Prompt",
        value=prompts.auto_reply_prompt,
        height=120
    )

    if st.sidebar.button("Save Prompts"):
        new_prompts = PromptConfig(
            categorization_prompt=cat_prompt,
            action_item_prompt=action_prompt,
            auto_reply_prompt=auto_reply_prompt
        )
        st.session_state.prompts = new_prompts
        st.session_state.agent = EmailAgent(new_prompts)
        save_prompts(new_prompts)
        st.sidebar.success("Prompts saved & agent updated.")


# --------------------------
# Inbox tab
# --------------------------
def inbox_view():
    st.subheader("Inbox")

    if st.button("Reload Mock Inbox"):
        st.session_state.emails = load_emails()
        st.success("Inbox reloaded from mock_inbox.json")

    if st.button("Run Ingestion Pipeline (Categorize + Extract Actions + Draft)"):
        agent: EmailAgent = st.session_state.agent
        emails: List[Email] = st.session_state.emails

        for e in emails:
            agent.categorize_email(e)
            agent.extract_action_items(e)
            agent.draft_auto_reply(e)

        save_emails(emails)
        st.success("Emails processed and updated.")

    emails_df = emails_to_dataframe(st.session_state.emails)
    st.dataframe(emails_df, use_container_width=True)

    ids = [e.id for e in st.session_state.emails]
    selected_id = st.selectbox("Select an email by ID", ids)
    for idx, e in enumerate(st.session_state.emails):
        if e.id == selected_id:
            st.session_state.selected_email_index = idx
            break

    email = st.session_state.emails[st.session_state.selected_email_index]
    st.markdown("---")
    st.markdown(f"**From:** {email.sender}")
    st.markdown(f"**Subject:** {email.subject}")
    st.markdown(f"**Timestamp:** {email.timestamp}")
    st.markdown(f"**Category:** {email.category or 'Not processed yet'}")

    with st.expander("Email body"):
        st.write(email.body)

    with st.expander("Action items"):
        if email.action_items:
            for i, item in enumerate(email.action_items, start=1):
                st.write(f"{i}. Task: {item.get('task')} | Deadline: {item.get('deadline')}")
        else:
            st.write("No action items extracted yet.")

    with st.expander("Auto-draft reply"):
        if email.draft_reply:
            st.text_area("Draft reply", value=email.draft_reply, height=200)
        else:
            st.write("No draft reply generated yet.")


# --------------------------
# Email Agent tab
# --------------------------
def email_agent_view():
    st.subheader("Email Agent (Chat & Tasks)")

    emails: List[Email] = st.session_state.emails
    email = emails[st.session_state.selected_email_index]
    agent: EmailAgent = st.session_state.agent

    st.markdown(f"**Current email:** {email.subject} (From: {email.sender})")

    col1, col2, col3, col4 = st.columns(4)
    if col1.button("Summarize this email"):
        question = "Summarize this email briefly."
        answer = agent.chat_about_email(email, question)
        st.session_state.chat_history.append(("User", question))
        st.session_state.chat_history.append(("Agent", answer))

    if col2.button("What tasks do I need to do?"):
        question = "List the tasks I need to do from this email."
        answer = agent.chat_about_email(email, question)
        st.session_state.chat_history.append(("User", question))
        st.session_state.chat_history.append(("Agent", answer))

    if col3.button("Draft a reply based on my tone"):
        question = "Draft a friendly but professional reply."
        answer = agent.chat_about_email(email, question)
        st.session_state.chat_history.append(("User", question))
        st.session_state.chat_history.append(("Agent", answer))

    if col4.button("Show all urgent emails (demo)"):
        urgent = [e for e in emails if e.category in ("Important", "To-Do")]
        urgent_subjects = "\n".join(f"- {e.subject} (Category: {e.category})" for e in urgent)
        answer = f"Urgent emails (Important/To-Do):\n{urgent_subjects or 'None'}"
        st.session_state.chat_history.append(("User", "Show me all urgent emails."))
        st.session_state.chat_history.append(("Agent", answer))

    st.markdown("---")
    user_free_query = st.text_input("Ask the Email Agent something about this email or your inbox:")
    if st.button("Send query"):
        if user_free_query.strip():
            answer = agent.chat_about_email(email, user_free_query.strip())
            st.session_state.chat_history.append(("User", user_free_query.strip()))
            st.session_state.chat_history.append(("Agent", answer))

    st.markdown("### Chat History")
    for role, msg in st.session_state.chat_history[-20:]:
        st.markdown(f"**{role}:** {msg}")


# --------------------------
# Drafts tab
# --------------------------
def drafts_view():
    st.subheader("Draft Generation & Management")

    emails: List[Email] = st.session_state.emails
    agent: EmailAgent = st.session_state.agent

    st.markdown("#### Create draft reply for selected email")
    email = emails[st.session_state.selected_email_index]

    default_subject = "Re: " + email.subject
    subject = st.text_input("Draft subject", value=default_subject)
    body = st.text_area(
        "Draft body",
        value=email.draft_reply or "Type your reply here...",
        height=200
    )

    if st.button("Save Draft (does NOT send email)"):
        draft = agent.create_draft(
            subject=subject,
            body=body,
            email_id=email.id,
            metadata={
                "category": email.category or "",
                "from": email.sender
            }
        )
        st.success(f"Draft saved with ID {draft.id} (only stored, not sent).")

    st.markdown("---")
    st.markdown("#### All Saved Drafts")
    drafts = load_drafts()
    if not drafts:
        st.write("No drafts saved yet.")
    else:
        for d in drafts:
            st.markdown(f"**Draft ID:** {d.id} | **Email ID:** {d.email_id}")
            st.markdown(f"**Subject:** {d.subject}")
            with st.expander("Body"):
                st.text(d.body)
            st.markdown(f"Metadata: {d.metadata}")
            st.markdown("---")


# --------------------------
# Main
# --------------------------
def main():
    st.set_page_config(page_title="Prompt-Driven Email Productivity Agent", layout="wide")
    init_state()

    st.title("Prompt-Driven Email Productivity Agent")

    sidebar_prompt_config()

    tab1, tab2, tab3 = st.tabs(["📥 Inbox", "🤖 Email Agent", "✉️ Drafts"])
    with tab1:
        inbox_view()
    with tab2:
        email_agent_view()
    with tab3:
        drafts_view()


if __name__ == "__main__":
    main()
