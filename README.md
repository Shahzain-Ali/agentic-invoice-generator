# AutoInvoice AI – Agentic Invoice Generator & Sender

[![tests](https://github.com/Shahzain-Ali/agentic-invoice-generator/actions/workflows/tests.yml/badge.svg)](https://github.com/Shahzain-Ali/agentic-invoice-generator/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![OpenAI Agents SDK](https://img.shields.io/badge/OpenAI-Agents_SDK-412991?logo=openai&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

**AutoInvoice AI** is an **agentic automation tool** built with AI to **generate, customize, and send invoices automatically** in about **35 seconds per client** in demo runs.
It pulls data from **forms**, **Google Sheets**, or **Excel files**, creates **PDF invoices**, and emails them directly to clients.

Ideal for **marketing agencies**, **e-commerce**, **SaaS**, and **software houses** looking to save hours on manual billing.

---

## ✨ Features

- 🧠 **AI-Powered Automation:** Uses **OpenAI Agents SDK** with **GPT-4o-mini** and **3 specialized agents** (Validation → Template → Delivery) for end-to-end invoice processing
- 📊 **Multiple Data Sources:** Input via **web form**, **Google Sheets**, or **Excel upload**
- 🧾 **PDF Generation:** Creates styled invoices using **Jinja2 templates** and **pdfkit**
- 📧 **Email Delivery:** Sends invoices via **Gmail SMTP** with attachments
- ⚙️ **Batch runs:** Processes clients one after another; tested with 2–5 clients per run
- 🖥️ **Real-Time Progress:** **Streamlit UI** shows live status — *Fetching → Generating → Sending*
- 📦 **Download Options:** Download individual PDFs or all invoices as a **ZIP**
- 🛡️ **Validation first:** Bad rows (missing fields, wrong dates, non-numeric hours) are rejected before any agent runs, and template, JSON and email errors return a clear status instead of crashing

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Input
        F[Web form]
        G[Google Sheets]
        X[Excel upload]
    end
    F & G & X --> UI[Streamlit UI]
    UI -->|POST /generate_invoices| API[FastAPI]
    API --> FMT[Row formatter]
    FMT --> VAL{Validation<br/>fields · dates · numbers}
    VAL -->|invalid| ERR[Row skipped with reason,<br/>no model call]
    VAL -->|valid, totals added| A1[Validation Agent]
    A1 -->|handoff| A2[Template Agent<br/>Jinja2 HTML]
    A2 -->|handoff| A3[Delivery Agent]
    A3 --> PDF[PDF<br/>pdfkit + wkhtmltopdf]
    A3 --> MAIL[Gmail SMTP<br/>PDF attached]
    PDF --> UI
```

Each client row goes through the same path, one after another. A row that fails validation is skipped with the reason before any model call, and the rest of the batch carries on. A bad row costs nothing and never produces a wrong invoice.

The [`n8n-workflow/`](n8n-workflow) folder holds a second, no-code version of the same pipeline built in n8n with Gemini.

---

## 🧰 Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | FastAPI, OpenAI Agents SDK, Python 3.12+ |
| **Frontend** | Streamlit |
| **AI Model** | OpenAI GPT-4o-mini via OpenAI Agents SDK |
| **Templates** | Jinja2 |
| **PDF Generation** | pdfkit + wkhtmltopdf |
| **Email** | smtplib (Gmail SMTP + MIME) |
| **Data Processing** | Pandas, Requests |
| **Automation Workflow** | n8n |

---

## ⚙️ Installation

### Prerequisites

- Python **3.12+**
- Git
- Gmail account with **App Password** (for email sending)

---

### 1. Clone the Repository

```bash
git clone https://github.com/Shahzain-Ali/agentic-invoice-generator.git
cd agentic-invoice-generator
```

### 2. Install Dependencies

```bash
uv sync
```

---

### 3. Setup wkhtmltopdf (for PDF Generation)

> wkhtmltopdf converts HTML to PDF. Required by pdfkit.

#### Windows

1. Download from [wkhtmltopdf.org/downloads.html](https://wkhtmltopdf.org/downloads.html)
   - Select: **Windows (MSVC 2015)** → `wkhtmltox-0.12.6-1.msvc2015-win64.exe`
2. Run the `.exe` as **Administrator**
3. Tick **"Modify PATH"** → Install
4. Verify installation:
   ```bash
   wkhtmltopdf --version
   ```

#### macOS

1. Install via Homebrew:
   ```bash
   brew install wkhtmltopdf
   ```
2. Verify installation:
   ```bash
   wkhtmltopdf --version
   ```

> Don't have Homebrew? Install it first:
> ```bash
> /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
> ```

---

### 4. Environment Setup

1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```

2. Open `.env` and fill in your actual values:
   ```
   OPENAI_API_KEY=your_openai_api_key
   GMAIL_EMAIL=your_email@gmail.com
   GMAIL_APP_PASSWORD=your_16_digit_app_password
   GOOGLE_SHEET_ID=your_google_sheet_id
   GOOGLE_CREDENTIALS_PATH=credentials.json
   WKHTMLTOPDF_PATH=C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe
   API_URL=http://localhost:8000
   ```

> **How to get Gmail App Password:**
> Google Account → Security → 2-Step Verification → App Passwords → Generate

---

## 🚦 Usage

### Run Backend (FastAPI)

```bash
uvicorn backend.api.main:app --reload --port 8000
```

### Run Frontend (Streamlit)

```bash
streamlit run frontend/userInterface.py
```

### In the Streamlit UI

1. Fill the form **or** connect to Google Sheets **or** upload an Excel file
2. Click **"Process & Deliver Invoices"**
3. Watch live progress (Fetching → Generating → Sending)
4. Download PDFs individually or all invoices as a ZIP

---

## 🧪 Tests

```bash
pip install pytest
pytest -q
```

Unit tests cover the input validation and the Sheet/Excel row formatter. They need no API keys and run on every push in GitHub Actions.

---

## 📜 License

This project is licensed under the **MIT License**.
© 2025 Shahzain Ali, Founder, Agentive Solutions

---

## 💬 Connect

- 🌐 Portfolio: [shahzainaliportfolio-website-vert.vercel.app](https://shahzainaliportfolio-website-vert.vercel.app/)
- 🔗 LinkedIn: [linkedin.com/in/shahzain-ali1](https://www.linkedin.com/in/shahzain-ali1)
- 💻 GitHub: [Shahzain Ali](https://github.com/Shahzain-Ali)
- 📧 Email: enshahzainali110@gmail.com
