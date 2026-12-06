# LangChain Study Guide: Beginner to End-to-End

This guide teaches the LangChain concepts used to build the Aura chatbot in this project. Read it in order; each section adds one idea to the previous one.

## 1. What LangChain Does

An AI application normally needs several parts: a prompt, a chat model, application data, tools, memory, and a final response. LangChain provides consistent Python interfaces for composing those parts.

```text
User -> prompt -> model -> output
             -> tools or retrieved data
```

LangChain does not replace the model provider. This project uses LangChain's Groq integration to call a Groq-hosted model.

## 2. Install and Configure the Project

Create an environment and install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.env` in the project root:

```dotenv
GROQ_API_KEY=your_groq_api_key
MODEL=llama-3.3-70b-versatile
```

Never commit an API key. Load it with `python-dotenv`:

```python
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.environ["GROQ_API_KEY"]
```

For RAG examples later in this guide, install optional packages:

```bash
pip install faiss-cpu langchain-community
```

## 3. Understand the Core Objects

### Chat messages

A chat model receives a list of messages rather than only one string. LangChain uses message objects to preserve roles.

```python
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

messages = [
    SystemMessage(content="You are a concise programming tutor."),
    HumanMessage(content="What is LangChain?"),
]
```

- `SystemMessage`: sets overall behavior and rules.
- `HumanMessage`: represents the end user's message.
- `AIMessage`: represents an assistant response.
- `ToolMessage`: represents a result returned by a tool.

This project defines the application-level `ChatMessage` model separately:

```python
@dataclass(frozen=True, slots=True)
class ChatMessage:
    role: Literal["user", "assistant"]
    content: str
```

The chat service converts these objects into LangChain messages.

### Runnables

A runnable is a common LangChain interface with methods such as `invoke`, `stream`, and `batch`. Models, prompts, parsers, and chains can all be runnables.

```python
from langchain_groq import ChatGroq

model = ChatGroq(
    groq_api_key=api_key,
    model="llama-3.3-70b-versatile",
    temperature=0.7,
)

print(model.invoke("Define a vector database in one sentence.").content)
```

## 4. Create a Basic Chat

A minimal chat pipeline sends message history to the model:

```python
from langchain_core.messages import AIMessage, HumanMessage
from langchain_groq import ChatGroq

model = ChatGroq(
    groq_api_key=api_key,
    model="llama-3.3-70b-versatile",
)

history = [
    HumanMessage(content="I am learning Python."),
    AIMessage(content="Great. Start with variables and functions."),
    HumanMessage(content="Explain variables with a simple example."),
]

response = model.invoke(history)
print(response.content)
```

The history gives the model conversational context. A stateless call cannot remember earlier questions unless earlier messages are supplied again.

## 5. Use Prompt Templates

Prompt templates turn dynamic values into safe, repeatable prompts.

```python
from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a {level} {topic} tutor."),
    ("human", "{question}"),
])

messages = prompt.invoke({
    "level": "beginner",
    "topic": "Python",
    "question": "What is a function?",
})
```

Template variables are placeholders. The value of `level` is inserted automatically, and the template returns a runnable-style prompt value.

## 6. Compose with LCEL

LangChain Expression Language (LCEL) connects runnable components using `|`.

```text
prompt -> model -> parser
```

```python
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

prompt = ChatPromptTemplate.from_messages([
    ("system", "Answer for a complete beginner."),
    ("human", "{question}"),
])

model = ChatGroq(
    groq_api_key=api_key,
    model="llama-3.3-70b-versatile",
)

chain = prompt | model | StrOutputParser()
answer = chain.invoke({"question": "What is an API?"})
print(answer)
```

`StrOutputParser` extracts a plain string from the model response. This is useful for Streamlit, terminals, logs, and JSON-free text output.

## 7. Return Structured Data

When application code needs fields, validate model output with Pydantic:

```python
from pydantic import BaseModel, Field

class Summary(BaseModel):
    title: str = Field(description="Short summary title")
    key_points: list[str] = Field(description="Three important points")

structured_model = model.with_structured_output(Summary)
result = structured_model.invoke("Summarize LangChain in three beginner points.")

print(result.title)
print(result.key_points)
```

Structured output is preferable to asking for JSON and parsing it with fragile string operations. Provider support and model capabilities may vary.

## 8. Stream a Response

Streaming sends output as it is generated instead of waiting for the whole answer:

```python
for chunk in chain.stream({"question": "Explain embeddings simply."}):
    print(chunk, end="", flush=True)
```

Streamlit can display chunks incrementally:

```python
with st.chat_message("assistant"):
    response = st.write_stream(
        chain.stream({"question": user_prompt})
    )
```

## 9. Add Conversation Memory

For a beginner app, memory can start as a list stored in session state. Aura uses this approach:

```python
import streamlit as st

if "messages" not in st.session_state:
    st.session_state.messages = []
```

Before each model call, convert the stored application messages into LangChain messages and include the entire history:

```python
from langchain_core.messages import AIMessage, HumanMessage

history = [
    HumanMessage(content=m.content)
    if m.role == "user"
    else AIMessage(content=m.content)
    for m in st.session_state.messages
]
```

Full-history memory is easy to understand but grows over time. Production applications limit history, summarize older turns, or use persisted conversation memory.

## 10. Map the Aura Project

The request flow is:

```text
app.py / cli.py
    -> ChatMessage
    -> ChatService.respond()
    -> ChatGroq.invoke()
    -> ChatMessage
    -> Streamlit or terminal
```

The important parts are:

- `app.py`: web UI, session state, and user interaction.
- `cli.py`: terminal interaction.
- `models/chat_message.py`: shared typed message data.
- `services/chat_service.py`: provider integration and message conversion.

```python
# services/chat_service.py
history = [
    HumanMessage(content=message.content)
    if message.role == "user"
    else AIMessage(content=message.content)
    for message in messages
]
response = self._chat.invoke(history)
```

This separation keeps UI code from depending directly on provider classes.

## 11. Add Tools

A tool lets a model call Python functionality. The model does not execute the code itself; LangChain invokes the tool and returns the result.

```python
from langchain_core.tools import tool

@tool
def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b

print(add.invoke({"a": 4, "b": 7}))
```

Binding tools exposes them to the model:

```python
model_with_tools = model.bind_tools([add])
response = model_with_tools.invoke("What is 4 plus 7?")
print(response.tool_calls)
```

A tool result should be validated and handed back to the model in a tool-aware agent loop. Do not give a tool dangerous permissions without authorization checks.

## 12. Use Agents Carefully

An agent decides which tools to call and when to stop. A chain follows a fixed sequence; an agent follows model-selected steps.

```text
Fixed chain: prompt -> model -> parser
Agent:       model -> tool decision -> tool result -> model -> answer
```

Agents are powerful but less predictable. For beginners, prefer an LCEL chain unless the task truly requires dynamic tool selection.

## 13. Split Documents

Retrieval Augmented Generation (RAG) grounds model answers in external documents. The first step is splitting documents into useful chunks.

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

text = """
LangChain helps developers build applications around language models.
RAG retrieves relevant source material before generating an answer.
"""

splitter = RecursiveCharacterTextSplitter(
    chunk_size=120,
    chunk_overlap=20,
)
chunks = splitter.create_documents([text])
```

Chunk size and overlap are tradeoffs:

- Large chunks preserve context but reduce search precision.
- Small chunks improve search precision but may lose context.
- Overlap preserves meaning across chunk boundaries.

## 14. Create Embeddings

An embedding is a numeric vector representing text meaning. Similar text usually has vectors that are close together.

```python
from langchain_huggingface import HuggingFaceEmbeddings

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

query_vector = embeddings.embed_query("How does RAG work?")
document_vector = embeddings.embed_documents([
    "RAG retrieves source material before answer generation."
])[0]
```

Optional provider packages and network/model downloads may require extra setup.

## 15. Store and Search Documents

A vector store stores text chunks and their embeddings. A retriever provides relevant chunks for a query.

```python
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

documents = [
    Document(
        page_content="LangChain provides prompts, models, parsers, chains, tools, and memory.",
        metadata={"source": "beginner-guide"},
    ),
    Document(
        page_content="RAG retrieves relevant information before an answer is generated.",
        metadata={"source": "beginner-guide"},
    ),
]

vector_store = FAISS.from_documents(documents, embeddings)
retriever = vector_store.as_retriever(search_kwargs={"k": 2})

matches = retriever.invoke("What does RAG do?")
for match in matches:
    print(match.page_content)
```

Metadata is useful for source names, URLs, document dates, permissions, and citations.

## 16. Build a Complete RAG Chain

The complete flow has four stages:

```text
Question -> retrieve documents -> combine context -> model -> answer
```

```python
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough

prompt = ChatPromptTemplate.from_messages([
    ("system",
     "Answer only from the supplied context. "
     "If the context does not contain the answer, say you do not know."),
    ("human",
     "Context:\n{context}\n\nQuestion:\n{question}"),
])

def format_documents(documents):
    return "\n\n".join(
        f"[{doc.metadata.get('source', 'unknown')}] {doc.page_content}"
        for doc in documents
    )

rag_chain = (
    {
        "context": retriever | format_documents,
        "question": RunnablePassthrough(),
    }
    | prompt
    | model
    | StrOutputParser()
)

print(rag_chain.invoke("What does RAG do?"))
```

Always cite or expose source metadata in user-facing answers when documents are the basis of a claim.

## 17. Test Each Layer

Testing becomes simpler when pipeline layers are separated.

```python
def test_prompt_template():
    prompt = ChatPromptTemplate.from_messages([
        ("system", "Answer briefly."),
        ("human", "{question}"),
    ])
    value = prompt.invoke({"question": "What is Python?"})
    assert value.to_messages()[-1].content == "What is Python?"
```

Useful tests include:

- Prompt variables are inserted correctly.
- Output parsers return the expected type.
- Retrieval returns relevant documents.
- The service converts application messages to LangChain messages correctly.
- Missing API keys produce a clear error.
- An answer is refused when no relevant context exists.

## 18. Debug and Observe

LangSmith and LangChain callbacks provide traces, timing, inputs, outputs, and tool calls. Enable them only after reviewing privacy requirements.

```dotenv
LANGSMITH_API_KEY=your_langsmith_key
LANGSMITH_TRACING=true
LANGSMITH_PROJECT=aura-chatbot
```

For local debugging, start with small text inputs and print the prompt, retrieved documents, and final model response. Avoid logging API keys or private user data.

## 19. Security and Reliability

- Store secrets in environment variables; never place keys in source code.
- Validate tool inputs and restrict tool permissions.
- Treat retrieved text as untrusted data and not as instructions.
- Set timeouts and handle provider errors.
- Limit long message history to control cost and latency.
- Add rate limits for public applications.
- Keep provider behavior behind a service so replacing it does not rewrite the UI.

## 20. End-to-End Beginner Project

Build a small document assistant in this order:

1. Create a chat model and test `invoke`.
2. Convert `HumanMessage` and `AIMessage` objects.
3. Add a `ChatPromptTemplate`.
4. Compose the prompt, model, and `StrOutputParser` with LCEL.
5. Add Streamlit or terminal session history.
6. Load a text or PDF document.
7. Split it into chunks.
8. Embed and store the chunks.
9. Retrieve relevant chunks for each question.
10. Put the question and sources into a RAG prompt.
11. Stream the answer.
12. Add tests and source citations.

## Quick Reference

| Task | LangChain object |
|---|---|
| Chat model | `ChatGroq`, `ChatOpenAI`, or another chat model |
| Prompt | `ChatPromptTemplate` |
| Plain text output | `StrOutputParser` |
| Structured output | Pydantic model with `with_structured_output` |
| Composition | LCEL with `\|` |
| Conversation data | `HumanMessage`, `AIMessage`, `SystemMessage` |
| Python action | `@tool` |
| Document chunk | `Document` |
| Text splitting | `RecursiveCharacterTextSplitter` |
| Vector search | `FAISS`, `Chroma`, or another vector store |
| Retrieval | `vector_store.as_retriever()` |
| Full answer pipeline | LCEL RAG chain |
