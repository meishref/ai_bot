import sys
from typing import Dict, List

from server import ask_model


def print_help() -> None:
    print("\nCommands:")
    print("  /model openai   -> switch to OpenAI model")
    print("  /model hf       -> switch to HuggingFace model")
    print("  /tools on       -> enable OpenAI tools")
    print("  /tools off      -> disable OpenAI tools")
    print("  /history        -> show full chat history")
    print("  /exit           -> end chat\n")


def run_console_chat() -> None:
    history: List[Dict[str, str]] = []
    current_model = "openai"
    use_tools = False
    conversation_id = None

    print("=== Console Chat Started ===")
    print("Type /help for commands. Type /exit to quit.\n")

    while True:
        user_text = input("You> ").strip()
        if not user_text:
            continue

        if user_text == "/exit":
            print("Bye.")
            break
        if user_text == "/help":
            print_help()
            continue
        if user_text.startswith("/model "):
            value = user_text.split(" ", 1)[1].strip().lower()
            if value in {"openai", "hf"}:
                current_model = value
                conversation_id = None
                print(f"Model switched to: {current_model}")
            else:
                print("Invalid model. Use: openai or hf")
            continue
        if user_text.startswith("/tools "):
            value = user_text.split(" ", 1)[1].strip().lower()
            if value in {"on", "off"}:
                use_tools = value == "on"
                print(f"Tools enabled: {use_tools}")
            else:
                print("Invalid value. Use /tools on or /tools off")
            continue
        if user_text == "/history":
            if not history:
                print("History is empty.")
            else:
                for item in history:
                    prefix = "You" if item["role"] == "user" else "Bot"
                    print(f"{prefix}> {item['content']}")
            continue

        result = ask_model(
            model_provider=current_model,
            message=user_text,
            history=history,
            conversation_id=conversation_id,
            use_tools=use_tools,
        )

        if "error" in result:
            print(f"Error> {result['error']}")
            continue

        reply = result.get("reply", "No response")
        conversation_id = result.get("conversation_id")

        history.append({"role": "user", "content": user_text})
        history.append({"role": "assistant", "content": reply})

        print(f"Bot> {reply}\n")


if __name__ == "__main__":
    try:
        run_console_chat()
    except KeyboardInterrupt:
        print("\nStopped by user.")
        sys.exit(0)
