# MiniHelloagent 🤖📊

A web application and agent tool that parses company CSV datasets (policies, FAQs, terms, SaaS docs) and answers user questions with strict grounding and zero hallucinations.

Built according to the project requirements in [Projectrequirements.docx](file:///C:/Users/khunt/Desktop/PYTHON_IK/IK_projects_self/MiniHelloagent/Projectrequirements.docx).

---

## 🔒 Security & Secrets Management
- **Never commit `.env` or credential files** to Git.
- The [.gitignore](file:///C:/Users/khunt/Desktop/PYTHON_IK/IK_projects_self/MiniHelloagent/.gitignore) strictly ignores `.env`, `.env.*`, `secrets.json`, and private keys.
- Use [.env.example](file:///C:/Users/khunt/Desktop/PYTHON_IK/IK_projects_self/MiniHelloagent/.env.example) as the template for required environment variables.

---

## 📁 Project Structure

```
MiniHelloagent/
├── .env                          # Local secret keys (ignored by git)
├── .env.example                  # Public template for environment variables
├── .gitignore                    # Git exclusion rules
├── README.md                     # Project documentation & guide
├── requirements.txt              # Project dependencies
├── data/                         # Pre-packaged business datasets
│   ├── ecommerce_faqs.csv        # Store policies, warranties, returns
│   ├── credit_card_terms.csv     # APRs, fees, terms & conditions
│   ├── hospital_policy.csv       # Visiting hours, compliance, patient policies
│   └── saas_docs.csv             # Plan tiers, API rate limits, feature quotas
├── src/
│   ├── __init__.py
│   ├── app.py                    # Streamlit web application
│   ├── main.py                   # Entry point for Web UI or CLI mode
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── faq_agent.py          # LangChain DataFrame agent (OpenAI & Gemini)
│   │   └── prompts.py            # Strict data-only grounding prompts
│   ├── tools/
│   │   ├── __init__.py
│   │   └── data_loader.py        # CSV reading and dataset inspection
│   └── utils/
│       ├── __init__.py
│       └── config.py             # Environment configuration & model settings
└── tests/
    ├── __init__.py
    ├── test_agent.py             # Agent initialization and prompt tests
    └── test_data_loader.py       # CSV loading and dataset summary tests
```

---

## 🚀 Quick Start

### 1. Set Up Environment & Install Dependencies

```powershell
# Create virtual environment (if not already created)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install requirements
pip install -r requirements.txt
```

### 2. Configure Credentials in `.env`

Edit [.env](file:///C:/Users/khunt/Desktop/PYTHON_IK/IK_projects_self/MiniHelloagent/.env):
```ini
OPENAI_API_KEY=your_openai_api_key_here
# Optional alternative provider:
# GEMINI_API_KEY=your_gemini_api_key_here
```

### 3. Launch the Streamlit Web Application

```powershell
.\.venv\Scripts\streamlit.exe run src/app.py
```
Or simply:
```powershell
.\.venv\Scripts\python.exe src/main.py
```

### 4. Or Run in Interactive Terminal CLI Mode

```powershell
.\.venv\Scripts\python.exe src/main.py --cli
```

### 5. Run Automated Tests

```powershell
.\.venv\Scripts\pytest.exe
```

---

## 💡 Key Features
- **Strict Grounding:** The agent answers strictly using the uploaded/pre-packaged CSV data. If an answer is not present, it responds: *"I could not find this information in the uploaded files."*
- **Multi-Dataset Support:** Queries can span multiple tabular files simultaneously.
- **Dual Provider Support:** Primary support for **OpenAI** (`gpt-4o-mini`) as required by project specifications, with alternative support for **Google Gemini** (`gemini-1.5-flash`).
- **Interactive Web UI:** File uploader for custom CSVs, data preview tabs, one-click sample question buttons, and clean copyable answers.
