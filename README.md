# Banking Customer Support AI Agent

Multi-agent GenAI capstone project for banking customer support workflows.

## Setup

```bash
cd /Users/davidhookom/Documents/cursor_projects/CapStone1
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Copy the example environment file and add your API key:

```bash
cp .env.example .env
# Edit .env and set OPENAI_API_KEY
```

## Run the App

**Important:** Use the project virtual environment. Running Streamlit from Anaconda or system Python will cause `ModuleNotFoundError: No module named 'openai'`.

```bash
source .venv/bin/activate
streamlit run app.py
```

Or without activating the venv:

```bash
.venv/bin/streamlit run app.py
```

## Verify Environment

```bash
which python    # should end with CapStone1/.venv/bin/python
which streamlit # should end with CapStone1/.venv/bin/streamlit
python -c "import openai; print(openai.__version__)"
```

## Run Tests

```bash
source .venv/bin/activate
pytest
```
