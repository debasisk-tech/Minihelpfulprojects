# MiniHelloagent 🤖📊

A lightweight agent application designed to parse CSV datasets and answer user questions naturally and accurately.

---

## 🔒 Security & Secrets Management
- **Never commit `.env` or any credential files** to Git.
- The [.gitignore](file:///C:/Users/khunt/Desktop/PYTHON_IK/IK_projects_self/MiniHelloagent/.gitignore) is pre-configured to strictly ignore `.env`, `.env.*`, `secrets.json`, and private keys.
- Use [.env.example](file:///C:/Users/khunt/Desktop/PYTHON_IK/IK_projects_self/MiniHelloagent/.env.example) as the template for required environment variables.

---

## 📁 Project Structure

```
MiniHelloagent/
├── .env                  # Local secret keys (ignored by git)
├── .env.example          # Public template for environment variables
├── .gitignore            # Git exclusion rules
├── README.md             # Project documentation
├── requirements.txt      # Project Python dependencies
├── data/                 # Sample or input CSV datasets
│   └── sample_employees.csv
├── src/
│   ├── __init__.py
│   ├── main.py           # Application entrypoint
│   ├── agent/            # Agent logic & prompt/workflow handlers
│   ├── tools/            # CSV parsing, pandas queries, data tools
│   └── utils/            # Config, logging, environment helpers
└── tests/                # Automated unit & integration tests
```

---

## 🚀 Quick Start

1. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure environment:**
   - Copy `.env.example` to `.env` (if not already done).
   - Add your API keys to `.env`.

4. **Run the application:**
   ```powershell
   python src/main.py
   ```
