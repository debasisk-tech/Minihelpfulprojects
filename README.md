# MiniHelloagent 🤖📊

A web application and agent tool that parses company CSV datasets (policies, FAQs, terms, SaaS docs) and answers user questions with strict grounding and zero hallucinations.

Built according to the project requirements in [Projectrequirements.docx](Projectrequirements.docx).

> 📖 **Comprehensive Project Architecture & Deep Dive:**  
> For an in-depth breakdown of business objectives, dataflow diagrams, engineering challenges solved, and technical specifications, see [summaryoftheproject.md](summaryoftheproject.md).

---

## 🔒 Security & Secrets Management
- **Never commit `.env` or credential files** to Git.
- The `.gitignore` strictly ignores `.env`, `.env.*`, `secrets.json`, and private keys.
- Use `.env.example` as the template for required environment variables.
- The web UI never renders or passes `.env` secret keys into browser DOM values.

---

## 📁 Project Structure

```
MiniHelloagent/
├── .env                          # Local secret keys (ignored by git)
├── .env.example                  # Public template for environment variables
├── .gitignore                    # Git exclusion rules
├── README.md                     # Project documentation & guide
├── summaryoftheproject.md        # Comprehensive project summary & architecture report
├── requirements.txt              # Project dependencies (pinned for Smart App Control)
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

### 1. Set Up Environment & Dependencies

```powershell
# Create virtual environment (if not already created)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Credentials in `.env`

Edit `.env`:
```ini
GEMINI_API_KEY=your_gemini_api_key_here
# Optional alternative provider:
# OPENAI_API_KEY=your_openai_api_key_here
```

### 3. Launch the Streamlit Web Application

To run Streamlit using the Python interpreter in your activated environment:
```powershell
python -m streamlit run src/app.py
```
*(Alternatively, simply run `python src/main.py` which will launch the Streamlit server for you.)*

### 4. Run in Interactive Terminal CLI Mode

```powershell
python src/main.py --cli
```

### 5. Run Automated Tests

```powershell
python -m pytest
```

---

## 💡 Key Features
- **Strict Grounding:** The agent answers strictly using the uploaded/pre-packaged CSV data. If an answer is not present, it responds: *"I could not find this information in the uploaded files."*
- **Multi-Dataset Support:** Queries can span multiple tabular files simultaneously.
- **Dual Provider Support:** Seamless support for **Google Gemini** (`gemini-3.1-flash-lite`, default) and **OpenAI** (`gpt-4o-mini`).
- **Interactive Web UI:** File uploader for custom CSVs, data preview tabs, one-click sample question buttons, and clean copyable answers.
