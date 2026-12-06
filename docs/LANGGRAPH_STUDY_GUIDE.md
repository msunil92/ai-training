# LangGraph Study Guide: Beginner to End-to-End

This guide teaches LangGraph from the first graph to a complete stateful agent. LangGraph is especially useful when an AI workflow needs branching, loops, tools, memory, retries, or human approval.

## 1. LangChain vs. LangGraph

LangChain provides models, prompts, tools, parsers, retrievers, and LCEL chains. LangGraph adds a state machine around them.

```text
LangChain chain: fixed sequence
LangGraph graph: state -> node -> route -> state -> node
```

Use a LangChain chain for a simple predictable pipeline. Use LangGraph when execution may branch or repeat, such as a tool agent, RAG repair loop, or approval workflow.

## 2. Install and Configure

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install langgraph langchain-groq langchain-core python-dotenv
```

Store the Groq key in `.env`:

```dotenv
GROQ_API_KEY=your_groq_api_key
MODEL=llama-3.3-70b-versatile
```

```python
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.environ["GROQ_API_KEY"]
```

Never print or commit API keys.

## 3. Understand Graph Terms

- **State**: shared data passed between nodes.
- **Node**: a Python function that reads state and returns updates.
- **Edge**: a connection between nodes.
- **Conditional edge**: a router that decides the next node.
- **Graph**: the nodes and edges assembled into a workflow.
- **Checkpoint**: saved graph state for memory or recovery.
- **Thread**: an identifier for one conversation or execution.

```text
Input
  |
  v
+---------+    no   +---------+
| retrieve| -------->| generate|
+---------+          +---------+
  | yes                 |
  v                     v
+---------+          Output
| improve |
+---------+
```

## 4. Define Typed State

State is commonly a `TypedDict`. The graph passes this data from one node to another.

```python
from typing import TypedDict

class StudyState(TypedDict):
    question: str
    answer: str
```

TypedDict improves editor and type-checker support but does not perform runtime validation. Pydantic or explicit validation can be used when external input must be verified.

## 5. Create a Node

A node receives state and returns a dictionary containing state updates.

```python
from langchain_groq import ChatGroq

model = ChatGroq(
    groq_api_key=api_key,
    model="llama-3.3-70b-versatile",
)

def answer(state: StudyState) -> dict:
    response = model.invoke(state["question"])
    return {"answer": response.content}
```

The function should normally perform one clear responsibility. Avoid mutating the state input in place.

## 6. Build a Single-Node Graph

`START` represents graph input and `END` represents output.

```python
from langgraph.graph import StateGraph, START, END

builder = StateGraph(StudyState)
builder.add_node("answer", answer)
builder.add_edge(START, "answer")
builder.add_edge("answer", END)

graph = builder.compile()
result = graph.invoke({
    "question": "What is LangGraph?",
    "answer": "",
})

print(result["answer"])
```

## 7. Stream Graph Progress

Streaming exposes intermediate node updates instead of only the final state.

```python
for update in graph.stream({
    "question": "Explain nodes and edges.",
    "answer": "",
}, stream_mode="updates"):
    print(update)
```

Common stream modes include `"updates"` for node output and `"values"` for the complete state after each node.

## 8. Add Multiple Nodes

Multiple nodes create a processing pipeline:

```python
class LessonState(TypedDict):
    topic: str
    outline: str
    lesson: str

def create_outline(state: LessonState) -> dict:
    response = model.invoke(
        f"Create three beginner topics for learning {state['topic']}."
    )
    return {"outline": response.content}

def write_lesson(state: LessonState) -> dict:
    response = model.invoke(
        f"Write a beginner lesson using this outline:\n{state['outline']}"
    )
    return {"lesson": response.content}
```

```python
builder = StateGraph(LessonState)
builder.add_node("outline", create_outline)
builder.add_node("lesson", write_lesson)
builder.add_edge(START, "outline")
builder.add_edge("outline", "lesson")
builder.add_edge("lesson", END)

lesson_graph = builder.compile()
print(lesson_graph.invoke({"topic": "Python", "outline": "", "lesson": ""})["lesson"])
```

## 9. Use Conditional Edges

A router reads state and returns the name of the next node. Mapping the route
output to graph node names keeps the logic explicit.

```python
class ReviewState(TypedDict):
    text: str
    accepted: bool
    result: str

def route_review(state: ReviewState) -> str:
    if state["accepted"]:
        return "publish"
    return "revise"

def revise(state: ReviewState) -> dict:
    return {"result": "Content needs revision."}

def publish(state: ReviewState) -> dict:
    return {"result": "Content published."}

def start_review(state: ReviewState) -> dict:
    return {}

builder = StateGraph(ReviewState)
builder.add_node("start", start_review)
builder.add_node("revise", revise)
builder.add_node("publish", publish)
builder.add_edge(START, "start")
builder.add_conditional_edges(
    "start",
    route_review,
    {"revise": "revise", "publish": "publish"},
)
builder.add_edge("revise", END)
builder.add_edge("publish", END)
```

## 10. Add Loops

LangGraph supports loops by routing a node back to another node. A loop must always have a termination condition.

```python
class DraftState(TypedDict):
    draft: str
    quality_score: int
    attempts: int

def improve(state: DraftState) -> dict:
    attempts = state["attempts"] + 1
    response = model.invoke(
        f"Improve this draft. Score it from 1 to 10:\n{state['draft']}"
    )
    return {
        "draft": response.content,
        "quality_score": min(10, state["quality_score"] + 2),
        "attempts": attempts,
    }

def continue_or_finish(state: DraftState) -> str:
    if state["quality_score"] >= 8 or state["attempts"] >= 3:
        return "finish"
    return "improve"

builder = StateGraph(DraftState)
builder.add_node("improve", improve)
builder.add_edge(START, "improve")
builder.add_conditional_edges(
    "improve",
    continue_or_finish,
    {"improve": "improve", "finish": END},
)
draft_graph = builder.compile()
```

Never rely only on model judgment to stop a loop. Add attempt limits and application-level validation.

## 11. Merge State Updates

By default, a state key is replaced when a node returns that key. Use multiple keys or a reducer when parallel work must be combined.

```python
from typing import Annotated
from operator import add

class ResearchState(TypedDict):
    sources: Annotated[list[str], add]
    answer: str

def search_docs(state: ResearchState) -> dict:
    return {"sources": ["Python documentation", "LangGraph documentation"]}
```

`Annotated[list[str], add]` tells LangGraph to append results to the list instead of replacing it. Parallel nodes can therefore contribute safely to the same key.

## 12. Use Messages State

Chat applications can use the built-in `MessagesState`, which includes a `messages` list and combines new messages.

```python
from langgraph.graph import MessagesState

def chatbot(state: MessagesState) -> dict:
    response = model.invoke(state["messages"])
    return {"messages": [response]}

builder = StateGraph(MessagesState)
builder.add_node("chatbot", chatbot)
builder.add_edge(START, "chatbot")
builder.add_edge("chatbot", END)
chat_graph = builder.compile()
```

Invoke it with a human message:

```python
from langchain_core.messages import HumanMessage

result = chat_graph.invoke({
    "messages": [HumanMessage(content="Explain LangGraph simply.")]
})
print(result["messages"][-1].content)
```

## 13. Add Memory with a Checkpointer

Checkpoints persist state under a thread ID. `InMemorySaver` is useful for development and notebooks.

```python
from langgraph.checkpoint.memory import InMemorySaver

checkpointer = InMemorySaver()

chat_graph = builder.compile(checkpointer=checkpointer)
config = {"configurable": {"thread_id": "student-1"}}

chat_graph.invoke({
    "messages": [HumanMessage(content="My name is Jeevan.")],
}, config)

result = chat_graph.invoke({
    "messages": [HumanMessage(content="What is my name?")],
}, config)
```

Use a database-backed checkpointer for production persistence. A thread ID separates one user's conversation or execution from another.

## 14. Inspect and Replay State

A checkpointer can expose the graph's execution history.

```python
for snapshot in chat_graph.get_state_history(config):
    print(snapshot.values)
```

Snapshots support pause, resume, and debugging workflows. Production data should be secured and removed according to retention requirements.

## 15. Bind Tools to a Model

Tools turn model decisions into controlled Python actions.

```python
from langchain_core.tools import tool

@tool
def multiply(a: int, b: int) -> int:
    """Multiply two integers."""
    return a * b

model_with_tools = model.bind_tools([multiply])
```

The model asks to call the tool; LangGraph or application code executes it. The model does not execute arbitrary Python directly.

## 16. Build a Tool Loop

`ToolNode` executes tool calls, and `tools_condition` routes from the model to tools or `END`.

```python
from langgraph.prebuilt import ToolNode, tools_condition

def call_model(state: MessagesState) -> dict:
    response = model_with_tools.invoke(state["messages"])
    return {"messages": [response]}

builder = StateGraph(MessagesState)
builder.add_node("model", call_model)
builder.add_node("tools", ToolNode([multiply]))
builder.add_edge(START, "model")
builder.add_conditional_edges("model", tools_condition)
builder.add_edge("tools", "model")

tool_graph = builder.compile()
```

Test it:

```python
result = tool_graph.invoke({
    "messages": [HumanMessage(content="What is 12 multiplied by 4?")]
})
print(result["messages"][-1].content)
```

The loop is: model decides, tool runs, tool result returns to model, model answers.

## 17. Use `create_react_agent`

The prebuilt agent is shorter for standard tool loops:

```python
from langgraph.prebuilt import create_react_agent

agent = create_react_agent(model, tools=[multiply])
result = agent.invoke({
    "messages": [HumanMessage(content="Multiply 9 and 8.")]
})
print(result["messages"][-1].content)
```

`create_react_agent` is a convenient beginning. Move to an explicit graph when routing, validation, approval, or custom state becomes important.

## 18. Add Human Approval

Interrupts pause execution before a sensitive action.

```python
from langgraph.types import interrupt, Command

def send_email(state: dict) -> dict:
    approval = interrupt({
        "action": "send_email",
        "recipient": state["recipient"],
    })
    if approval != "approve":
        return {"status": "cancelled"}
    return {"status": "sent"}
```

Resume from the interrupted graph with:

```python
# graph.invoke(input, config)
# result = graph.invoke(Command(resume="approve"), config)
```

Approval is application policy. Always validate the recipient and final payload independently.

## 19. Build a RAG Workflow

A RAG graph can retrieve documents, generate an answer, and decide whether the answer is supported.

```python
from typing import TypedDict

class RAGState(TypedDict):
    question: str
    context: str
    answer: str
```

```python
documents = [
    "LangGraph adds stateful nodes and edges to AI workflows.",
    "A checkpointer saves graph state across interactions.",
]

def retrieve(state: RAGState) -> dict:
    # Replace this example with a vector-store retriever.
    context = "\n".join(
        document for document in documents
        if any(word.lower() in document.lower()
               for word in state["question"].lower().split())
    )
    return {"context": context or "No relevant context found."}

def generate(state: RAGState) -> dict:
    response = model.invoke(
        "Answer only from this context:\n"
        f"{state['context']}\n\nQuestion: {state['question']}"
    )
    return {"answer": response.content}
```

```python
builder = StateGraph(RAGState)
builder.add_node("retrieve", retrieve)
builder.add_node("generate", generate)
builder.add_edge(START, "retrieve")
builder.add_edge("retrieve", "generate")
builder.add_edge("generate", END)
rag_graph = builder.compile()

print(rag_graph.invoke({
    "question": "What does a checkpointer do?",
    "context": "",
    "answer": "",
})["answer"])
```

In production, replace the keyword example with embeddings and a vector retriever.

## 20. Add a Grounding Check

A loop can reject unsupported answers:

```python
class GroundedState(TypedDict):
    question: str
    context: str
    answer: str
    supported: bool

def check_grounding(state: GroundedState) -> dict:
    prompt = (
        "Return YES only if the answer is supported by the context.\n"
        f"Context: {state['context']}\n"
        f"Answer: {state['answer']}"
    )
    response = model.invoke(prompt)
    return {"supported": response.content.strip().upper().startswith("YES")}

def route_grounding(state: GroundedState) -> str:
    return "finish" if state["supported"] else "retrieve"

# Add nodes and edges to the RAG graph:
# retrieve -> generate -> grounding -> retrieve or END
```

A grounding loop should include a maximum attempt count so it cannot run indefinitely.

## 21. Error Handling

Wrap external operations so failures become state updates:

```python
class SafeState(TypedDict):
    question: str
    answer: str
    error: str

def safe_generate(state: SafeState) -> dict:
    try:
        response = model.invoke(state["question"])
        return {"answer": response.content, "error": ""}
    except Exception as exc:
        return {"answer": "", "error": f"{type(exc).__name__}: {exc}"}
```

Do not expose API keys or stack traces to users. Log enough provider and request metadata to diagnose failures without leaking secrets or private content.

## 22. Test a Graph

Test nodes separately and test graph routing separately.

```python
def test_route_review():
    assert route({"accepted": True}) == "publish"
    assert route({"accepted": False}) == "revise"

def test_rag_graph():
    result = rag_graph.invoke({
        "question": "What is a checkpointer?",
        "context": "",
        "answer": "",
    })
    assert result["answer"]
```

Useful tests include terminal states, conditional branches, loop limits, checkpoint thread isolation, tool execution, and interrupted approval.

## 23. Debug and Observe

Use `stream_mode="updates"` to inspect each node. Add logs at graph boundaries rather than inside every model call.

```python
for update in rag_graph.stream({
    "question": "What does LangGraph manage?",
    "context": "",
    "answer": "",
}, stream_mode="updates"):
    print(update)
```

Trace tools and model calls only after checking privacy and retention requirements.

## 24. Production Considerations

- Use a durable checkpointer.
- Give every conversation or job a unique thread ID.
- Validate external input before nodes mutate application state.
- Keep secrets outside state and logs.
- Bound loop iterations and tool calls.
- Require approval for consequential actions.
- Add provider timeouts and retries.
- Persist source metadata for RAG citations.
- Avoid storing large files directly in state; store references.
- Add authorization before reading or updating private threads.

## 25. Complete Beginner Blueprint

A complete LangGraph application is built in this order:

1. Define the state.
2. Create nodes for small responsibilities.
3. Connect nodes with fixed edges.
4. Add conditional routing.
5. Add loop limits.
6. Introduce `MessagesState`.
7. Add a checkpointer.
8. Bind tools and use `ToolNode`.
9. Add human approval for sensitive actions.
10. Add RAG retrieval and source metadata.
11. Stream state updates.
12. Test branches, loops, tools, and persistence.

## Quick Reference

| Concept | LangGraph object or API |
|---|---|
| Graph builder | `StateGraph` |
| Entry and exit | `START`, `END` |
| State schema | `TypedDict`, Pydantic, or `MessagesState` |
| Append state values | `Annotated[list, add]` |
| Fixed connection | `add_edge` |
| Dynamic routing | `add_conditional_edges` |
| Compile | `builder.compile()` |
| Run once | `graph.invoke()` |
| Stream updates | `graph.stream(..., stream_mode="updates")` |
| Development memory | `InMemorySaver` |
| Execute tools | `ToolNode` |
| Route tools | `tools_condition` |
| Short tool agent | `create_react_agent` |
| Pause workflow | `interrupt` |
| Resume workflow | `Command(resume=...)` |
