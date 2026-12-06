from collections.abc import Sequence

from langchain_core.messages import AIMessage, HumanMessage
from langchain_groq import ChatGroq

from models.chat_message import ChatMessage


class ChatService:
    def __init__(
        self,
        api_key: str,
        model_name: str,
        temperature: float = 0.7,
        max_tokens: int = 512,
    ) -> None:
        self._chat = ChatGroq(
            groq_api_key=api_key,
            model=model_name,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def respond(self, messages: Sequence[ChatMessage]) -> ChatMessage:
        history = [
            HumanMessage(content=message.content)
            if message.role == "user"
            else AIMessage(content=message.content)
            for message in messages
        ]
        response = self._chat.invoke(history)
        if not isinstance(response.content, str):
            raise TypeError("Chat model returned non-text content; expected a string.")
        return ChatMessage(role="assistant", content=response.content)
