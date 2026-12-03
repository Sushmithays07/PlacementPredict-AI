# PlacementPredict AI — Complete Six-Agent Build

A local-first student placement-readiness platform with six connected agents:
1. Student Profiling
2. GitHub Project Intelligence
3. Adaptive Skill Assessment
4. Placement Readiness Insight
5. InterviewMate
6. Career Roadmap

## Confirmed configuration
- Assessment: 30 questions / 25 minutes
- AI: Ollama primary
- Database: SQLite
- Frontend: HTML, CSS and JavaScript
- Backend: FastAPI

## Requirements
- Windows 10/11
- Python 3.10+
- Ollama installed
- Internet only for GitHub repository analysis and initial package/model downloads

## 1. Start Ollama
Open a terminal:
```powershell
ollama pull llama3.2:3b
ollama serve
```
If Ollama is already running in the background, just run the pull command once.

## 2. Create the Python environment
Open PowerShell in the extracted `PlacementPredictAI` folder:
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```
If PowerShell blocks activation:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 3. Start the backend
```powershell
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```
API documentation: http://127.0.0.1:8000/docs

## 4. Open the frontend
In a second terminal, from the project root:
```powershell
py -m http.server 5500 --directory frontend
```
Open http://127.0.0.1:5500

## 5. First use
1. Open My profile and create/save your student profile.
2. Save the generated student ID for the other agent screens.
3. Review multiple GitHub repositories and/or upload multiple project ZIP archives. Every review is saved against the entered Student ID.
4. Open **Project review → Project review history** to see all saved reviews for that student. The Overview **Projects reviewed** metric updates to the selected student's review count.
5. Complete the 30-question assessment.
6. Practise the six-part interview (18-minute timer). Use **Start speaking** to dictate an answer, **Stop speaking** when finished, review/edit the transcript, then submit it.
7. Calculate readiness and generate the roadmap.

## Multiple students and project-review history
- Each student has an independent project-review history keyed by their numeric Student ID.
- The GitHub and ZIP review forms each accept a Student ID, so multiple students can use the same installation.
- A student can submit as many GitHub repository reviews and ZIP archive reviews as needed; each review is stored as a separate record.
- The **Project review history** section lists saved reviews newest first, with score and expandable report details.
- The Overview **Projects reviewed** metric shows the count for the currently loaded student profile. After switching the Student ID in Project review, the history and dashboard count update for that student.
- Existing review records are retained in SQLite. Do not delete `data/placementpredict.db` if you want to keep saved student and review history.

## Interview microphone input
- InterviewMate includes browser speech recognition for voice answers (English - India locale).
- Use a current version of Google Chrome or Microsoft Edge and allow microphone permission when prompted. The app is served from `localhost`, which is treated as a secure context by supported browsers.
- Speech recognition availability and processing depend on browser support and may require an internet connection. If voice input is unavailable, students can type their answers normally.
- The transcript is placed in the answer box for review/editing; it is only sent to InterviewMate when the student clicks **Submit response**.

## AI behaviour and honest limitations
- Ollama evaluates short answers, code responses and interview responses when the configured model is available.
- If Ollama is unavailable, the assessment uses transparent provisional rubric scoring for non-MCQ responses; interview fallback is intentionally limited. The interface reports setup status. Do not present fallback scoring as an LLM evaluation.
- MCQs are deterministically scored against the answer key.
- Repository review inspects GitHub metadata and ZIP contents. It does not execute submitted code, conduct a full security audit, or prove who authored the code.
- Readiness is an explainable index, not a guaranteed placement probability. It is not a trained prediction model and should not be marketed as a guarantee.
- The starter assessment bank contains a balanced set of 30 authored questions. Expand and validate it with faculty/placement experts before high-stakes use.
- Do not upload private student data or private repositories without permission.

## Configuration
Copy `.env.example` to `.env` and edit values if needed. The backend loads `.env` automatically. `GITHUB_TOKEN` is optional and improves GitHub API rate limits. Never commit API tokens.

## Tests
```powershell
pip install pytest
pytest -q
```

## Project structure
```text
frontend/             Browser application
backend/api/          REST API routes
backend/db/           SQLite schema and connection
agents/               Six agent workflows
ai/                   Ollama client and prompt handling
knowledge_base/       Extendable career and learning resources
tests/                Smoke tests
data/                 Local SQLite database (created at runtime)
```

## Troubleshooting
- Backend not connected: confirm Uvicorn is running on port 8000.
- AI needs setup: run `ollama serve`, then `ollama pull llama3.2:3b`; check `http://localhost:11434`.
- GitHub rate limit: set a personal GitHub token in `.env`; never place it in frontend code.
- Port in use: change the port in the Uvicorn command and update `API` in `frontend/assets/js/app.js`.
