\# hwassist: a hardware Q\&A assistant for a Linux laptop



A local CLI chatbot. You ask a question in plain language ("Can I add more RAM?"),

the LLM picks read-only inspection tools, and answers only from what those tools return.



\## Quick start



Linux (real hardware):



&#x20;   pip install groq

&#x20;   export GROQ\_API\_KEY=your\_key

&#x20;   sudo -E python3 chat.py



Windows or any machine without the Linux tools (uses recorded sample output):



&#x20;   py -m pip install groq

&#x20;   set GROQ\_API\_KEY=your\_key

&#x20;   set HWASSIST\_FIXTURES=fixtures

&#x20;   py chat.py



Tests (no API key needed): `python -m unittest test\_tools -v`



\## How it works



&#x20;   user question -> LLM -> chooses a tool by name -> runner.py (allow-list)

&#x20;       -> command output -> tools.py parses to structured data -> LLM answers



\- `runner.py`: the allow-list. Each tool name maps to one fixed command. No shell, no arguments from the model.

\- `tools.py`: parses output (lscpu, free, lsblk, lspci, dmidecode) into structured data.

\- `chat.py`: the chat loop and tool-calling with the Groq API. Conversation history gives follow-up support.

\- `fixtures/`: recorded sample outputs, so everything can be developed and tested off-Linux.



\## Safety



\- Only read-only commands exist in the allow-list. The model can pick a tool name and nothing else; arguments from the model are ignored.

\- Commands run with `shell=False`, a 10 second timeout and `LC\_ALL=C` for stable output.

\- A test asserts that every allowed command uses a known read-only binary.



\## Permissions



`dmidecode` (RAM slots, motherboard, BIOS) needs root. The runner tries passwordless

`sudo -n` and otherwise reports `needs\_root`. The assistant then says it can't read that

data and tells the user to re-run with sudo. It never prompts for a password itself.



\## Accuracy



\- The system prompt forbids stating specs from memory or adding labels the data lacks.

\- Failures return an error and a hint, so the assistant says "I don't know" and why.

\- If no tool covers a question (battery health, temperatures), it says it can't check that.

\- Estimates are computed in code and labeled. Example: the data does not give the largest

&#x20; single RAM stick, so the tool provides a labeled per-slot estimate. We found a small model

&#x20; would otherwise subtract installed RAM from the maximum and overstate the upgrade, so

&#x20; that figure is now precomputed and covered by a test.



\## Portability



Tools that are missing (for example `dmidecode` or `lspci`) produce a clear "not installed"

result instead of a crash. Parsers handle both `lsblk` boolean and string `rota` values.

Not yet covered: ARM boards, non-systemd distros, virtual machines.



\## Privacy



Parsing happens locally, but the parsed tool results and your questions are sent to the

Groq API so the model can answer. Serial numbers and UUIDs are never returned by the tools.

A fully offline setup is possible by pointing the client at a local model server such as

Ollama; this is not implemented here. Keep your API key in an environment variable, never in the code.



\## Limitations and next steps



\- Only 5 tools: CPU, memory, disks, GPU, system/BIOS. Next: battery, network adapters, USB.

\- Tested against recorded fixtures. Real-hardware run: <- Tested against recorded fixtures on Windows. Not yet run on real Linux hardware, so root-only data (RAM slots, BIOS) is verified only against sample dmidecode output.>.

\- A small model sometimes needs prompt or data fixes; an evaluation set of questions would catch regressions.

