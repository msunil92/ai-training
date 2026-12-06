# Aura AI Chatbot

Aura is a Groq-powered chatbot with a polished browser interface, suggested prompts, and conversation history for the current browser session. The Streamlit UI, chat service, message model, and optional terminal client are organized by responsibility.

## Requirements

- Python 3.10 or newer
- A Groq API key

## Setup

1. Create and activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   On Windows, activate it with `.venv\Scripts\activate`.

2. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file in the project root:

   ```dotenv
   GROQ_API_KEY=your_groq_api_key
   MODEL=llama-3.3-70b-versatile
   ```

   `MODEL` is optional; the app uses `llama-3.3-70b-versatile` if it is not set.

## Run the web app

From the project root, run:

```bash
streamlit run app.py
```

Streamlit opens the app in your browser, usually at [http://localhost:8501/](http://localhost:8501/). Enter a message or choose one of the suggested prompts to start chatting.

## Run the terminal chatbot

```bash
python cli.py
```

Type `exit` to end the terminal chat. Both modes use the same Groq API key and model configuration.

## Project structure

- `app.py` — Streamlit UI and request orchestration
- `cli.py` — optional terminal interface
- `services/chat_service.py` — Groq chat integration
- `models/chat_message.py` — typed chat-message data model

## Learning guide

For a beginner-to-end-to-end LangChain explanation with concise concepts and runnable code examples, see [the LangChain Study Guide](docs/LANGCHAIN_STUDY_GUIDE.md).

For graph-based workflows, state, loops, tools, checkpoints, and human approval, see [the LangGraph Study Guide](docs/LANGGRAPH_STUDY_GUIDE.md).

For one notebook per LangGraph topic, see the [LangGraph tutorials](langgraph_tutorials/).
