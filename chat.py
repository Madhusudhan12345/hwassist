"""Hardware Q&A chat loop. The LLM can only call the allow-listed tools in tools.py."""
import json
import os
import sys

from groq import Groq

from tools import TOOLS

MODEL = os.environ.get("HWASSIST_MODEL", "openai/gpt-oss-20b")
MAX_TOOL_ROUNDS = 5

SYSTEM_PROMPT = """You are a hardware assistant for one Linux laptop.

Rules:
1. Never state a hardware spec from memory or guesswork. Call the tools first, then answer only from their results.
2. State only facts that appear in the tool results. Do not add labels, categories or interpretations that the data does not contain. For example, do not call a GPU "integrated" or "discrete" unless the data says so.
3. If a tool fails, or a field is missing or null, say you don't know and explain why using the tool's hint. Do not guess.
4. If no tool can answer the question (for example battery health, temperatures or fan speed), say you can't check that.
5. Answer in plain text, briefly. Do not use tables, bullet lists, headings or bold. Use short sentences.
6. For follow-up questions, reuse earlier tool results when they already contain the answer; otherwise call the tool again.
7. For RAM upgrade questions, report the number of free slots, the installed amount and the maximum supported total. The data does NOT say how large a single stick can be, and you must say so. Never suggest that one stick could fill the whole gap between installed and maximum memory. You may offer one estimate for the largest stick per slot: the maximum supported total divided by the total number of slots. Label it clearly as an estimate that is not from the system data, and suggest checking the laptop's manual or manufacturer specs before buying.
8. All tools are read-only. Never suggest commands that change the system."""


def build_tool_schemas():
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": {"type": "object", "properties": {}},
            },
        }
        for name, (_fn, description) in TOOLS.items()
    ]


def execute_tool(name):
    # Second allow-list check. Arguments from the model are ignored on purpose.
    if name not in TOOLS:
        return {"ok": False, "error": "unknown_tool", "hint": f"No such tool: {name}"}
    try:
        return TOOLS[name][0]()
    except Exception as exc:
        return {"ok": False, "error": "tool_crashed", "hint": str(exc)}


def answer(client, messages):
    tools = build_tool_schemas()
    for _ in range(MAX_TOOL_ROUNDS):
        resp = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            temperature=0,
        )
        msg = resp.choices[0].message

        if not msg.tool_calls:
            messages.append({"role": "assistant", "content": msg.content or ""})
            return msg.content or ""

        messages.append({
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments or "{}"},
                }
                for tc in msg.tool_calls
            ],
        })
        for tc in msg.tool_calls:
            print(f"  [tool] {tc.function.name}")
            result = execute_tool(tc.function.name)
            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(result),
            })
    return "I couldn't finish gathering the information. Please try rephrasing the question."


def main():
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        print("Set GROQ_API_KEY first, for example:  set GROQ_API_KEY=your_key_here")
        sys.exit(1)
    client = Groq(api_key=key)

    if os.environ.get("HWASSIST_FIXTURES"):
        print("(fixture mode: answers come from recorded sample data, not this machine)")
    print("Hardware assistant. Ask about this machine's hardware. Type 'quit' to exit.")

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    while True:
        try:
            question = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if question.lower() in ("quit", "exit", "/quit"):
            break
        if not question:
            continue

        checkpoint = len(messages)
        messages.append({"role": "user", "content": question})
        try:
            reply = answer(client, messages)
        except Exception as exc:
            del messages[checkpoint:]  # drop the failed turn so history stays valid
            print(f"\nError talking to the model: {exc}")
            continue
        print(f"\nAssistant: {reply}")


if __name__ == "__main__":
    main()