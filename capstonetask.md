# Banking Customer Support AI Agent: Actionable Capstone Plan

## 1. Project Goal

Build a Streamlit application that demonstrates a multi-agent GenAI customer support workflow for a banking use case. The app should classify incoming customer messages, route them to the correct agent, create support tickets for negative feedback, retrieve ticket status for query messages, and display logs/evaluation results.

The finished project should show:

- A working classifier agent that identifies `Positive Feedback`, `Negative Feedback`, or `Query`.
- A feedback handler agent that thanks customers for positive feedback or creates tickets for negative feedback.
- A query handler agent that extracts a ticket number and returns its current status.
- A local support ticket database.
- A Streamlit UI for entering messages, viewing agent routing, inspecting logs, and testing examples.
- Basic LLMOps features, including prompt traces, interaction logs, routing accuracy checks, and response quality evaluation.

## 2. Recommended Tech Stack

- **Python:** Core programming language.
- **Streamlit:** Web UI and dashboard.
- **SQLite:** Local database for support tickets and logs.
- **SQLAlchemy:** Database access layer.
- **OpenAI Python SDK:** LLM calls for classification and response generation.
- **Pydantic:** Structured validation for agent outputs.
- **Pandas:** Displaying tickets, logs, and evaluation results in the UI.
- **Plotly:** Optional charts for evaluation and logging dashboards.
- **Pytest:** Automated tests for routing, ticket handling, and query behavior.

## 3. Environment Setup

Create and activate a virtual environment first:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install all required libraries with this single copy/paste command:

```bash
pip install streamlit openai python-dotenv sqlalchemy pandas pydantic plotly pytest
```

Create a `.env` file in the project root:

```bash
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
DATABASE_URL=sqlite:///support_tickets.db
```

## 4. Target Project Structure

Create the project files using this structure:

```text
CapStone1/
|-- app.py
|-- .env
|-- capstonetask.md
|-- requirements.txt
|-- support_tickets.db
|-- banking_support/
|   |-- __init__.py
|   |-- config.py
|   |-- database.py
|   |-- models.py
|   |-- orchestrator.py
|   |-- agents/
|   |   |-- __init__.py
|   |   |-- classifier.py
|   |   |-- feedback_handler.py
|   |   `-- query_handler.py
|   `-- evaluation/
|       |-- __init__.py
|       |-- test_cases.py
|       `-- evaluator.py
`-- tests/
    |-- test_classifier.py
    |-- test_feedback_handler.py
    `-- test_query_handler.py
```

Every Python function should include a clear docstring that explains the function's purpose, parameters, return value, and any database or LLM side effects.

## 5. Database Plan

Use SQLite for the local support database.

### `support_tickets` Table

| Column | Type | Purpose |
| --- | --- | --- |
| `id` | Integer | Internal primary key |
| `ticket_number` | String, Unique Index | Unique 6-digit customer-facing ticket number enforced at the database level |
| `customer_name` | String | Customer name if provided, otherwise `Guest` |
| `message` | Text | Original negative feedback message |
| `status` | String | Ticket status, initially `Unresolved` |
| `created_at` | DateTime | Ticket creation timestamp |
| `updated_at` | DateTime | Last update timestamp |

### `interaction_logs` Table

| Column | Type | Purpose |
| --- | --- | --- |
| `id` | Integer | Internal primary key |
| `session_id` | String | Streamlit session identifier used to connect related messages |
| `customer_message` | Text | Original customer input |
| `classification` | String | Agent classification |
| `agent_path` | String | Route taken through the multi-agent workflow |
| `ticket_number` | String | Ticket number if one was created or queried |
| `response` | Text | Final response shown to customer |
| `success` | Boolean | Whether the workflow completed successfully |
| `created_at` | DateTime | Log timestamp |

## 6. Agent Design

### Classifier Agent

Purpose: Determine whether a customer message is positive feedback, negative feedback, a ticket status query, or an unsupported/general inquiry.

Inputs:

- Raw customer message.

Outputs:

- `Positive Feedback`
- `Negative Feedback`
- `Query`
- `General/Other`

Implementation tasks:

- Create `banking_support/agents/classifier.py`.
- Define a Pydantic schema for structured classification output:

```python
class ClassificationResponse(BaseModel):
    """Structured classifier output returned by the LLM."""

    category: Literal["Positive Feedback", "Negative Feedback", "Query", "General/Other"]
    reasoning: str
```

- Add `classify_message(message: str) -> ClassificationResponse`.
- Use OpenAI SDK Structured Outputs with `response_format=ClassificationResponse` so the model response must match the schema.
- Add a fast regex or substring fallback before calling the LLM for obvious ticket queries, such as messages containing `ticket`, `status`, or a 6-digit number.
- Validate that all downstream routing uses only the `category` field from the structured response.
- Route unsupported banking questions, gibberish, or messages outside the app's scope to `General/Other`.

### Feedback Handler Agent

Purpose: Generate customer responses for positive and negative feedback.

Inputs:

- Customer message.
- Customer name, defaulting to `Guest`.
- Classification result from the classifier agent.

Positive feedback behavior:

- Generate a warm thank-you response.
- Use this response style:

> Thank you for your kind words, [CustomerName]! We're delighted to assist you.

Negative feedback behavior:

- Generate a unique 6-digit ticket number.
- Insert a new unresolved row into `support_tickets`.
- Enforce uniqueness with a database-level unique constraint on `ticket_number`.
- Wrap ticket insertion in a retry loop that catches SQLAlchemy `IntegrityError`, generates a new ticket number, and retries.
- Return an empathetic response with the ticket number.
- Use this response style:

> We apologize for the inconvenience. A new ticket #[TicketNumber] has been generated, and our team will follow up shortly.

Implementation tasks:

- Create `banking_support/agents/feedback_handler.py`.
- Add `handle_positive_feedback(message: str, customer_name: str) -> str`.
- Add `handle_negative_feedback(message: str, customer_name: str) -> dict`.
- Add a reusable `generate_ticket_number() -> str` helper.
- Add `create_ticket_with_retry(message: str, customer_name: str, max_attempts: int = 5) -> dict`.
- Treat failure after `max_attempts` as an operational error and return a safe customer-facing message.

### Query Handler Agent

Purpose: Extract a ticket number from a message, query the database, and return the ticket status.

Inputs:

- Raw customer message.

Outputs:

- Ticket status response.
- Error response if no ticket number is found.
- Not-found response if the ticket number does not exist.

Implementation tasks:

- Create `banking_support/agents/query_handler.py`.
- Add `extract_ticket_number(message: str) -> str | None`.
- Add `handle_ticket_query(message: str) -> dict`.
- Use a regex to extract a 6-digit ticket number.
- Query `support_tickets` by `ticket_number`.
- Return:

> Your ticket #[TicketNumber] is currently marked as: [Status].

## 7. Orchestration Workflow

Create `banking_support/orchestrator.py` to coordinate the agents.

Main workflow:

1. Accept `customer_message`, optional `customer_name`, optional `session_id`, and optional recent session context.
2. Send the message to the classifier agent.
3. Route based on classification:
   - `Positive Feedback` -> positive feedback handler.
   - `Negative Feedback` -> negative feedback handler with collision-safe ticket creation.
   - `Query` -> query handler.
   - `General/Other` -> fallback response explaining the app handles customer feedback and existing ticket status tracking.
4. Save an interaction log.
5. Return a validated Pydantic result model to the Streamlit app.

Define the orchestrator result as a Pydantic model instead of passing raw dictionaries around:

```python
class OrchestratorResult(BaseModel):
    """Validated response object returned from the multi-agent workflow."""

    classification: Literal["Positive Feedback", "Negative Feedback", "Query", "General/Other"]
    agent_path: str
    response: str
    success: bool
    ticket_number: str | None = None
    reasoning: str | None = None
```

Use session context conservatively. Track enough context to support follow-up references such as "what about that ticket?" by storing `session_id`, recent messages, and `last_ticket_number` in Streamlit session state. Do not expand the capstone into full ticket-editing workflows unless explicitly added as a future enhancement.

## 8. Streamlit UI Plan

Create `app.py` with four dashboard sections.

### Section 1: Customer Support Simulator

Required UI elements:

- Text input for customer name.
- Text area for the customer message.
- Submit button.
- Streamlit session state for `session_id`, recent messages, and `last_ticket_number`.
- Output card showing:
  - Classification
  - Agent path
  - Ticket number, when applicable
  - Final customer response

### Section 2: Support Tickets

Required UI elements:

- Table of all tickets from `support_tickets`.
- Filter by ticket status.
- Optional control to update ticket status for demo purposes.

### Section 3: Interaction Logs

Required UI elements:

- Table of previous customer interactions.
- Display classification, agent path, ticket number, success status, and response.
- Optional chart showing count by classification.

### Section 4: Test Scenarios

Add buttons or sample cards for:

- Positive feedback:

> Thanks for sorting out my net banking login issue.

- Negative feedback:

> My debit card replacement still hasn't arrived.

- Query:

> Could you check the status of ticket 650932?

- General/other:

> What is your current mortgage interest rate?

## 9. Evaluation Plan

Create `banking_support/evaluation/test_cases.py` with a list of labeled examples.

Minimum test cases:

| Message | Expected Classification |
| --- | --- |
| `Thanks for resolving my credit card issue.` | `Positive Feedback` |
| `The service was excellent and quick.` | `Positive Feedback` |
| `My debit card replacement still hasn't arrived.` | `Negative Feedback` |
| `I am unhappy with the delay in my loan application.` | `Negative Feedback` |
| `Could you check the status of ticket 650932?` | `Query` |
| `What is happening with ticket #784521?` | `Query` |
| `What is your current mortgage interest rate?` | `General/Other` |
| `asdf123 this makes no sense` | `General/Other` |

Create `banking_support/evaluation/evaluator.py`.

Evaluation tasks:

- Run all test messages through the classifier.
- Compare predicted classification with expected classification.
- Calculate routing accuracy across all four categories.
- Calculate a confusion matrix so misclassified categories are easy to inspect.
- Save or display:
  - Total test cases
  - Correct classifications
  - Incorrect classifications
  - Accuracy percentage

Response quality checks:

- Positive feedback responses should be warm and personalized.
- Negative feedback responses should be empathetic and include a ticket number.
- Query responses should clearly state the ticket status.
- General/other responses should clearly state the supported scope without pretending to answer unsupported banking questions.

Optional production-grade enhancement:

- Add an LLM-as-a-judge evaluation pass that scores final responses from 1 to 5 for empathy, personalization, and factual precision.
- Keep deterministic classification tests as the primary grading mechanism.

## 10. Testing Plan

Create focused Pytest tests.

### Classifier Tests

- Positive feedback messages classify as `Positive Feedback`.
- Negative feedback messages classify as `Negative Feedback`.
- Ticket status messages classify as `Query`.
- Unsupported or ambiguous messages classify as `General/Other`.
- Classifier never returns values outside the allowed labels.

### Feedback Handler Tests

- Positive feedback returns a thank-you response.
- Negative feedback creates a ticket.
- Ticket numbers are 6 digits.
- New tickets are created with `Unresolved` status.
- Duplicate ticket number collisions are handled by retrying after `IntegrityError`.

### Query Handler Tests

- Query handler extracts a 6-digit ticket number.
- Query handler returns status for an existing ticket.
- Query handler returns a helpful message when no ticket number is found.
- Query handler returns a helpful message when a ticket does not exist.

Run tests with:

```bash
pytest
```

## 11. Build Sequence

Follow this implementation order:

1. Set up the virtual environment and install dependencies.
2. Create the project folder structure.
3. Add `.env`, `config.py`, and model configuration loading.
4. Implement SQLAlchemy database models in `models.py`.
5. Implement database setup and helper functions in `database.py`.
6. Implement shared Pydantic response models.
7. Implement the classifier agent with structured outputs and fallback rules.
8. Implement the feedback handler agent with collision-safe ticket creation.
9. Implement the query handler agent.
10. Implement the orchestrator workflow.
11. Build the Streamlit simulator UI.
12. Add ticket and interaction log views.
13. Add test scenarios to the UI.
14. Add evaluation test cases and scoring.
15. Add Pytest tests.
16. Run the app and verify the end-to-end demo.

## 12. Demo Checklist

Before submitting, confirm each scenario works.

### Positive Feedback Demo

Input:

> Thanks for sorting out my net banking login issue.

Expected result:

- Classification is `Positive Feedback`.
- Agent path is `Classifier -> Positive Feedback Handler`.
- Response thanks the customer warmly.
- Interaction is saved to logs.

### Negative Feedback Demo

Input:

> My debit card replacement still hasn't arrived.

Expected result:

- Classification is `Negative Feedback`.
- Agent path is `Classifier -> Negative Feedback Handler`.
- A unique 6-digit ticket number is generated.
- A new `Unresolved` ticket is saved in the database.
- Customer receives an empathetic response with the ticket number.

### Query Demo

Input:

> Could you check the status of ticket 650932?

Expected result:

- Classification is `Query`.
- Agent path is `Classifier -> Query Handler`.
- Ticket number is extracted.
- Ticket status is retrieved from the database.
- Customer receives a response in this format:

> Your ticket #650932 is currently marked as: Resolved.

### General/Other Demo

Input:

> What is your current mortgage interest rate?

Expected result:

- Classification is `General/Other`.
- Agent path is `Classifier -> Scope Fallback`.
- Response politely explains that the demo handles feedback and existing support ticket status checks.
- No support ticket is created.
- Interaction is saved to logs.

## 13. Final Acceptance Criteria

The capstone is complete when:

- The Streamlit app runs with `streamlit run app.py`.
- The system classifies customer messages into the required categories: `Positive Feedback`, `Negative Feedback`, `Query`, and `General/Other`.
- The orchestrator routes each message to the correct downstream agent.
- The classifier uses structured outputs and validates responses with Pydantic.
- The orchestrator returns a validated `OrchestratorResult` model.
- Positive feedback receives a personalized thank-you message.
- Negative feedback creates a unique ticket and stores it in the database with a database-level uniqueness constraint.
- Query messages return the correct ticket status.
- General/other messages receive a polite scope-bounding response.
- The app displays classification, response, database interaction, tickets, logs, and test scenarios.
- Evaluation results show routing accuracy across labeled test cases.
- Pytest tests pass.
- Functions are documented with clear docstrings.
