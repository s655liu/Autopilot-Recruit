# 🤖 Autopilot Recruit — Multi-Agent Resume Screener & Interview Scheduler

Built for the **Qwen Hackathon (Track 4: Autopilot Agent)**, **Autopilot Recruit** is a production-ready recruitment funnel that automates the screening process: from raw resume intake and PII redaction to scoring against dynamic job descriptions, fairness auditing, custom question generation, and scheduling candidate interviews.

---

## 🚀 Key Features

*   **Multi-Role Funnel Management**: Create and configure custom job openings. The **Job Extractor Agent** dynamically parses pasted descriptions or uploaded `.txt` files into structured qualifications.
*   **Double-Blind Merit Screening**: 
    1.  **PII Redaction**: The **Anonymizer Agent** strips names, contact details, dates, companies, and school names.
    2.  **Unbiased Scoring**: The **Scorer Agent** evaluates the candidate's skills and experience against the job criteria.
    3.  **Fairness Audit**: The **Bias & Fairness Auditor Agent** double-checks the Scorer's rationale for systemic prejudices.
*   **Deterministic Router**: Implements transparent threshold logic in plain Python (e.g. Reject / Advance / Human Review) while low-confidence extractions are automatically routed to human operators.
*   **Autonomous Shared Scheduling**: Proposes free calendar slots, drafts outreach emails, and synchronizes bookings from multiple roles into a shared interview calendar.
*   **Interactive QA Support Portal**: Candidate support inquiries regarding company benefits or job requirements are answered dynamically using the **Q&A Agent**.
*   **Detailed Decision Auditing**: Every agent prompt, raw completion, token count, and reasoning trace is logged to a local SQLite database for visibility.

---

## 🛠️ Tech Stack

*   **Backend**: Python, FastAPI, SQLite (state store), `pypdf` (resume parsing), `pydantic` (validation)
*   **Frontend**: React (Vite), TypeScript, Custom CSS (glassmorphic dark UI)
*   **Core LLM Model**: Qwen Cloud API (compatible client calls)

---

## 📁 Repository Structure

```
├── agents/                  # Multi-agent package
│   ├── base.py              # Qwen API integration & connection loop
│   ├── extractor.py         # Candidate resume data parser
│   ├── anonymizer.py        # PII redaction agent
│   ├── scorer.py            # Qualifications evaluation agent
│   ├── auditor.py           # Bias and fairness auditor agent
│   ├── question_generator.py# Tailored interview question designer
│   ├── scheduler.py         # Proposes interview slots and email draft
│   ├── qa.py                # Candidate QA assistant
│   └── job_extractor.py     # Job Description parameters extractor
├── data/                    # Database storage folder (gitignored)
│   └── screener.db          # SQLite persistent database file
├── frontend/                # Vite React App (UI)
│   ├── src/
│   │   ├── components/      # Modular dashboards, queues, schedulers
│   │   ├── services/        # Type-safe API fetch bindings (api.ts)
│   │   └── App.tsx          # Main client interface manager
├── sample_files/            # Ingestion testing files (gitignored)
│   ├── resumes/             # Candidate test resumes
│   └── job_descriptions/    # Recruiter test job description files
├── main.py                  # FastAPI server routes and pipeline entry
├── db.py                    # DB schema declaration, migrations, and CRUD helpers
├── router.py                # Deterministic scoring threshold routing logic
├── calendar_mock.py         # In-memory shared slot broker and booking manager
├── test_pdf_pipeline.py     # CLI pipeline runner script
└── OUTLINE.md               # Architecture design document
```

---

## ⚡ Setup & Execution

### 1. Prerequisites
Ensure you have Python 3.10+ and Node.js 18+ installed on your system.

### 2. Environment Configuration
Create a `.env` file in the root folder and configure your Qwen DashScope credentials:
```env
DASHSCOPE_API_KEY=your_dashscope_api_key_here
```

### 3. Backend Setup
Install Python dependencies and initialize the FastAPI server:
```bash
# Install dependencies
pip install fastapi uvicorn pydantic pypdf python-dotenv httpx

# Start the development server
uvicorn main:app --reload
```
The API server will run at `http://localhost:8000`.

### 4. Frontend Setup
Install npm packages and start the Vite client:
```bash
# Navigate to frontend folder
cd frontend

# Install Node modules
npm install

# Start the Vite client
npm run dev
```
Open `http://localhost:5173/` in your browser.

---

## 🧪 Testing the Pipeline

To run the multi-agent screening pipeline on the sample candidates via CLI, execute:
```bash
python test_pdf_pipeline.py
```
This script will clear/reseed the database, process all resumes inside `sample_files/resumes/` (including obv-accept, obv-reject, ambiguous, and custom resumes), and run them through all 8 agents, print the routing decisions, and save the decision audit trails.
