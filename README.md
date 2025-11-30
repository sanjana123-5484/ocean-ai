
# Prompt-Driven Email Productivity Agent

A Streamlit-based intelligent agent that processes inbox emails, categorizes them, extracts actionable tasks, and drafts professional replies using Google Gemini 1.5 models. The system also supports interactive chat for summarizing emails, asking questions, or generating personalized responses.

## Features

- **Inbox Processing**
  - Load inbox from a mock dataset
  - Automatic email categorization (Important, To-Do, Newsletter, Spam)
  - Structured action item extraction (as JSON)
  - Draft reply generation using LLM

- **Interactive Email Agent Chat**
  - Summarize individual emails or the entire inbox
  - Extract tasks with natural language queries
  - Generate tone-aware, professional replies
  - Perform inbox-level reasoning (e.g., “Show urgent emails”)

- **Prompt Customization & Management**
  - Edit or create custom reasoning prompts via the UI
  - Prompts are saved to `data/prompts.json` and reloaded instantly

- **Draft Management**
  - View, edit, and save reply drafts locally
  - Drafts stored in `data/drafts.json`
  - No automatic sending—full user control

## Project Structure

```
email_agent_app/
├─ app.py                   # Streamlit application entry point
├─ requirements.txt         # Python dependencies
├─ .env                     # Environment file for API key (not committed)
├─ backend/
│  ├─ agent.py              # Core logic interfacing with Gemini
│  ├─ models.py             # Pydantic data models
│  ├─ storage.py            # JSON data loading/saving utilities
│  └─ __init__.py
└─ data/
   ├─ mock_inbox.json       # Sample inbox dataset
   ├─ prompts.json          # Configurable LLM prompts
   └─ drafts.json           # Saved user drafts
```

## Setup Instructions

### 1. Install Python

Use Python version **3.9 – 3.12** (recommended).  
Download: [https://www.python.org/downloads/](https://www.python.org/downloads/)

> **Note**: During installation, ensure **“Add Python to PATH”** is enabled.

### 2. Create and Activate a Virtual Environment

```bash
python -m venv .venv
```

**Activate on Windows**:
```powershell
.venv\Scripts\Activate.ps1
```

**Activate on macOS/Linux**:
```bash
source .venv/bin/activate
```

You should see `(.venv)` in your terminal prompt.

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Gemini API Key

Create a `.env` file in the project root:

```ini
GEMINI_API_KEY=your_api_key_here
```

> 🔒 **Important**: Never commit `.env` to version control.

Get your API key from: [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)

## Running the Application

Start the Streamlit UI:

```bash
streamlit run app.py
```

The app will launch at:  
`http://localhost:8501`

## Using the App

### Loading the Inbox
- Navigate to the **Inbox** tab
- Click **“Reload Mock Inbox”** to load sample emails from `data/mock_inbox.json`
  - This clears in-memory state and re-imports the dataset

### Customizing Prompts
- Go to the **sidebar** → **Prompt Configuration**
- Edit any prompt (e.g., for categorization, task extraction, or reply drafting)
- Click **“Save Prompts”** — changes are written to `data/prompts.json` and applied immediately

### Running the Ingestion Pipeline
In the **Inbox** tab:
1. Click **“Run Ingestion Pipeline”**
2. The system will:
   - Categorize each email
   - Extract structured action items (e.g., `{ "task": "...", "deadline": "..." }`)
   - Generate a draft reply using Gemini
3. Results are displayed per email

### Chat with the Email Agent
- Go to the **Email Agent** tab
- Use quick actions like:
  - “Summarize this email”
  - “What tasks do I need to do?”
  - “Draft a polite reply”
- Or ask free-form questions:
  - *“Explain what the client wants here.”*
  - *“Draft a friendly meeting confirmation.”*

### Managing Drafts
- Visit the **Drafts** tab
- Edit existing drafts or create new ones
- Click **“Save Drafts”** to persist changes to `data/drafts.json`

## Tech Stack

| Component      | Technology               |
|----------------|--------------------------|
| LLM            | Google Gemini 1.5        |
| UI Framework   | Streamlit                |
| Data Storage   | Local JSON files         |
| Data Validation| Pydantic                 |
| Language       | Python 3.9 – 3.12        |

### Supported Gemini Models

- `gemini-1.5-flash` – Fast and cost-efficient (recommended for most tasks)
- `gemini-1.5-pro` – More capable, slower, and higher cost

Model selection can be configured in `backend/agent.py`.

---

> **Note**: This application is designed for local use with mock data. It does **not** connect to real email providers.
