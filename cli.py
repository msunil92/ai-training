import os

from dotenv import load_dotenv

from models.chat_message import ChatMessage
from services.chat_service import ChatService


def main() -> None:
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise SystemExit("GROQ_API_KEY is missing. Add it to your .env file to start chatting.")

    chat = ChatService(
        api_key=api_key,
        model_name=os.getenv("MODEL", "llama-3.3-70b-versatile"),
    )
    messages: list[ChatMessage] = []
    print("Greetings, I am Assistant. How can I help you?")

    while True:
        user_input = input("> ").strip()
        if user_input.lower() == "exit":
            break
        if not user_input:
            continue

        messages.append(ChatMessage(role="user", content=user_input))
        response = chat.respond(messages)
        messages.append(response)
        print(f"Assistant: {response.content}")


if __name__ == "__main__":
    main()
