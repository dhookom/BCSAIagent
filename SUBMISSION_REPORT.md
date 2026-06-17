# Banking Customer Support AI Agent — Capstone Submission Report

**Course:** Applied Generative AI Specialisation  
**Project:** Banking Customer Support AI Agent using Multi-Agent Architecture  
**Author:** David Hookom
**Date:** 16June26

---

## 1. Executive Summary

[2–3 sentences summarizing the project goal and outcome.]

Example:

> This capstone implements a multi-agent GenAI customer support system for a banking use case. The application classifies incoming customer messages, routes them to specialized agents, creates support tickets for negative feedback, retrieves ticket status for queries, and exposes evaluation and logging through a Streamlit dashboard.

---

## 2. Problem Statement

[Briefly restate the business problem from the capstone PDF.]

- Digital banking platforms handle high volumes of customer service interactions.
- Support systems must personalize responses and provide timely ticket status updates.
- The solution reduces manual effort and improves response quality through AI-driven agent coordination.

---

## 3. Solution Overview

### 3.1 Architecture

[Include or reference an architecture diagram. Suggested flow:]

```text
Customer Message
      |
      v
 Classifier Agent
      |
      +-- Positive Feedback --> Feedback Handler (thank-you response)
      +-- Negative Feedback --> Feedback Handler (create ticket)
      +-- Query              --> Query Handler (lookup status)
      +-- General/Other      --> Scope fallback response
      |
      v
 Interaction Log + OrchestratorResult --> Streamlit UI
```

### 3.2 Technology Stack

| Component | Technology |
| --- | --- |
| Language | Python 3.13 |
| UI | Streamlit |
| Database | SQLite + SQLAlchemy |
| LLM | OpenAI API (`gpt-4o-mini`) |
| Validation | Pydantic structured outputs |
| Testing | Pytest |
| Visualization | Pandas, Plotly |

### 3.3 Project Structure

```text
CapStone1/
|-- app.py
|-- requirements.txt
|-- banking_support/
|   |-- agents/          # Classifier, feedback, query handlers
|   |-- evaluation/      # Labeled test cases and evaluator
|   |-- orchestrator.py  # Multi-agent routing workflow
|   |-- models.py        # SQLAlchemy ORM models
|   `-- database.py      # DB helpers and seed data
`-- tests/               # Automated unit/integration tests
```

---

## 4. Part 1 — Multi-Agent Design and Execution Logic

### 4.1 Classifier Agent

**Requirement:** Categorize messages into Positive Feedback, Negative Feedback, or Query.

**Implementation:** `banking_support/agents/classifier.py`

- Uses OpenAI Structured Outputs with Pydantic `ClassificationResponse`
- Regex fallback for obvious ticket-status queries
- Extended category: `General/Other` for out-of-scope messages

**Evidence to include:** Screenshot of Simulator tab showing classification and agent path.

### 4.2 Feedback Handler Agent

**Requirement:** Handle positive and negative feedback with personalized or empathetic responses.

**Implementation:** `banking_support/agents/feedback_handler.py`

- Positive: LLM-generated thank-you message personalized with customer name
- Negative: unique 6-digit ticket number, insert into `support_tickets`, empathetic response

**Evidence to include:** Screenshot of Support Tickets tab showing a newly created `Unresolved` ticket.

### 4.3 Query Handler Agent

**Requirement:** Extract ticket number and return status from database.

**Implementation:** `banking_support/agents/query_handler.py`

- Regex extraction of 6-digit ticket numbers
- Database lookup via `support_tickets` table

**Evidence to include:** Screenshot of query response in required format.

### 4.4 Agent Coordination (Orchestrator)

**Requirement:** Route classified messages to the correct downstream agent.

**Implementation:** `banking_support/orchestrator.py`

- Calls classifier, routes to handler, logs interaction, returns `OrchestratorResult`
- Lightweight session context for follow-up ticket references

---

## 5. Part 2 — LLMOps, Evaluation, and Interface Design

### 5.1 Streamlit UI

**Requirement:** Interactive dashboard for simulation, tickets, logs, and test scenarios.

**Implementation:** `app.py`

| Tab | Purpose |
| --- | --- |
| Simulator | Submit customer messages and view routing results |
| Support Tickets | View and filter tickets; demo status updates |
| Interaction Logs | Audit trail of all processed messages |
| Test Scenarios | Preset capstone demo inputs |
| Evaluation | Classifier accuracy and confusion matrix |

**Evidence to include:** Screenshots of all five tabs.

### 5.2 Logging and Debugging

**Requirement:** Show classification output, ticket actions, and success/failure.

**Implementation:**

- `interaction_logs` table stores session ID, classification, agent path, ticket number, response, success flag
- Classifier reasoning displayed in Simulator tab

**Evidence to include:** Screenshot of Interaction Logs tab with multiple entries.

### 5.3 Model Evaluation

**Requirement:** Assess classification accuracy and routing success.

**Implementation:** `banking_support/evaluation/evaluator.py`

- 8 labeled test cases in `test_cases.py`
- Accuracy percentage and confusion matrix displayed in Evaluation tab

**Evidence to include:**

| Metric | Value |
| --- | --- |
| Total test cases | 8 |
| Correct classifications | [fill after run] |
| Incorrect classifications | [fill after run] |
| Accuracy | [fill after run]% |


2026-06-17T01-16_export.csv
	pair	count
0	Positive Feedback -> Positive Feedback	2
1	Negative Feedback -> Negative Feedback	2
2	Query -> Query	2
3	General/Other -> General/Other	2

---

## 6. Demo Walkthrough (Capstone Required Scenarios)

### Demo 1: Positive Feedback

**Input:**

> Thanks for sorting out my net banking login issue.

**Expected:**

- Classification: `Positive Feedback`
- Agent path: `Classifier -> Positive Feedback Handler`
- Response: warm thank-you message

**Result:** [Pass / Fail — paste actual response]

---

### Demo 2: Negative Feedback

**Input:**

> My debit card replacement still hasn't arrived.

**Expected:**

- Classification: `Negative Feedback`
- Agent path: `Classifier -> Negative Feedback Handler`
- New 6-digit ticket created with `Unresolved` status

**Result:** [Pass / Fail — paste ticket number and response]

---

### Demo 3: Ticket Status Query

**Input:**

> Could you check the status of ticket 650932?

**Expected:**

- Classification: `Query`
- Agent path: `Classifier -> Query Handler`
- Response: `Your ticket #650932 is currently marked as: Resolved.`

**Result:** [Pass / Fail — paste actual response]

---

### Demo 4: General/Other (Enhanced)

**Input:**

> What is your current mortgage interest rate?

**Expected:**

- Classification: `General/Other`
- Agent path: `Classifier -> Scope Fallback`
- Polite scope message; no ticket created

**Result:** [Pass / Fail — paste actual response]

---

## 7. Database Design

### `support_tickets`

| Column | Purpose |
| --- | --- |
| `ticket_number` | Unique 6-digit customer-facing ID (DB-enforced unique constraint) |
| `customer_name` | Customer name or `Guest` |
| `message` | Original negative feedback text |
| `status` | `Unresolved`, `In Progress`, or `Resolved` |

### `interaction_logs`

| Column | Purpose |
| --- | --- |
| `session_id` | Streamlit session identifier |
| `classification` | Classifier output category |
| `agent_path` | Route taken through workflow |
| `ticket_number` | Created or queried ticket |
| `success` | Whether workflow completed successfully |

---

## 8. Production-Grade Enhancements

[Optional section — highlight enhancements beyond the base PDF requirements.]

- OpenAI Structured Outputs via Pydantic schemas
- `OrchestratorResult` typed response model
- Database-level unique constraint on ticket numbers with retry on collision
- `General/Other` fallback for unsupported queries
- Session context for follow-up ticket references

---

## 9. Testing and Quality Assurance

### Automated Tests

```bash
source .venv/bin/activate
pytest
```

**Result:** [e.g., 17 passed, 0 failed]

### Test Coverage Summary

| Area | Tests |
| --- | --- |
| Classifier | Rule-based routing, structured LLM output (mocked) |
| Feedback handler | Ticket creation, 6-digit format, collision retry |
| Query handler | Extraction, found/not-found paths |
| Orchestrator | Routing for all categories, interaction logging |

---

## 10. Setup and Reproduction Instructions

### Prerequisites

- Python 3.13+
- OpenAI API key

### Install and Run

```bash
cd CapStone1
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
streamlit run app.py
```

**Important:** Run Streamlit from the project `.venv`, not system Anaconda Python.

---

## 11. Limitations and Future Work

- Session context is limited to `last_ticket_number` follow-ups; full conversational banking support is out of scope.
- Ticket editing (e.g., "change the name on that ticket") is not implemented.
- LLM-as-a-judge response scoring is optional and not included.
- Evaluation test cases run offline and do not write to interaction logs.

---

## 12. Conclusion

[2–3 sentences summarizing successful completion of capstone requirements.]

Example:

> The project successfully implements a multi-agent banking customer support workflow with classification, feedback handling, ticket tracking, evaluation, and a Streamlit dashboard. All required demo scenarios pass, automated tests pass, and the system demonstrates production-minded patterns including structured outputs, typed orchestration results, and database-enforced ticket uniqueness.

---

## Appendix A: Submission Artifacts Checklist

- [ ] Source code (zip or Git repo)
- [ ] `.env.example` (no secrets)
- [ ] `README.md` with setup instructions
- [ ] This report (PDF or Markdown)
- [ ] Screenshots or screen recording of all demo scenarios
- [ ] Evaluation tab screenshot with accuracy metrics
- [ ] `pytest` output pasted in Section 9

## Appendix B: Files to Exclude from Submission

- `.env` (contains API key)
- `.venv/`
- `__pycache__/`, `.pytest_cache/`
- `support_tickets.db` (optional — regenerates on first run)

## Appendix C: Screenshot Placeholder List

1. Simulator — positive feedback demo
2. Simulator — negative feedback demo
3. Simulator — query demo
4. Simulator — general/other demo
5. Support Tickets tab
6. Interaction Logs tab
7. Test Scenarios tab
8. Evaluation tab with accuracy metrics
