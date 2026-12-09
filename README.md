# AI-Assisted QA Co-Pilot (Requirements Analyzer & Defect Triage Predictor)

A lightweight QA productivity utility built with **Python**, **Gherkin (BDD)**, **Jira REST API**, and **CSV/JSON Analytics** (with optional **LLM API** enrichment) to accelerate sprint requirement reviews, test case design, and defect triage calls.

## Key Capabilities Covered
- **Requirements Analyzer:** Ingests Agile user stories (`JSON`), flags missing acceptance criteria, detects non-testable/ambiguous phrasing (`fast`, `user-friendly`, etc.), and auto-generates structured **Gherkin (`.feature`)** scenarios plus a **Requirement Traceability Matrix (`rtm_matrix.csv`)**.
- **Defect Triage Predictor & RCA Briefs:** Analyzes historical Jira defect exports (`CSV` or live Jira REST API v3), clusters recurring failure categories, scores regression-prone components (`HIGH / MEDIUM / LOW`), and outputs a Markdown **Pre-Triage RCA Brief (`pre_triage_rca_brief.md`)**.
- **Zero-Key Offline Mode + Optional LLM Enrichment:** Runs 100% deterministically out-of-the-box with zero API keys required (`QA_COPILOT_MODE=offline`), or enriches recommendations via any OpenAI-compatible LLM endpoint when `QA_COPILOT_MODE=llm` is set in `.env`.

## Project Structure
```text
ai-qa-copilot/
├── .github/workflows/       # GitHub Actions CI verification pipeline
├── data/                    # Sample D365 CRM user stories & Jira defect CSV
├── src/
│   ├── cli.py               # CLI entry point (analyze-reqs, predict-defects, run-all)
│   ├── requirements_analyzer.py
│   ├── defect_predictor.py
│   ├── jira_client.py       # Jira REST API v3 + local CSV loader
│   └── llm_enhancer.py      # Optional LLM API integration with offline fallback
├── tests/                   # Unit & end-to-end verification tests
└── requirements.txt
```

## Quick Start
```bash
python3 -m unittest discover -s tests -v
python3 -m src.cli run-all
```
