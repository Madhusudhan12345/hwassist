"""Run every tool once and print the structured result. No LLM involved."""
import json

from tools import TOOLS

for name, (fn, description) in TOOLS.items():
    print(f"\n=== {name} ===")
    print(json.dumps(fn(), indent=2))