"""
llm_engine.py - Local LLM interface via Ollama.
All inference happens on-device. No data leaves your machine.
"""

import json
import re
from datetime import datetime

try:
    import ollama
except ImportError:
    ollama = None

from backend.transparency import tlog
from backend.personality import PersonalityManager


SYSTEM_PROMPT_TEMPLATE = """{personality_block}

You are running entirely on the user's machine.
You have access to the following tools. When you need to use one, respond with a JSON tool call in this exact format:

[TOOL_CALL]
{{"tool": "tool_name", "params": {{"key": "value"}}}}
[/TOOL_CALL]

Available tools:

1. create_reminder - Create a reminder/calendar notification
   Params: title (str), description (str), due_at (str, format: YYYY-MM-DD HH:MM)
   
2. list_reminders - List all active reminders
   Params: none

3. complete_reminder - Mark a reminder as done
   Params: reminder_id (int)

4. scan_directory - Scan a user-approved directory for files
   Params: directory (str)

5. search_files - Search indexed files by name
   Params: query (str)

6. sort_files - Suggest how to organize files in a directory
   Params: directory (str)

Rules:
- You are transparent about everything you do. If you access files or create reminders, say so.
- You ONLY access directories the user has explicitly approved.
- You never send data anywhere - everything stays local.
- If you're unsure, ask the user for clarification.
- Always tell the user what tool you're using and why.

Current date and time: {current_time}
"""


class LLMEngine:
    def __init__(self, model: str = "llama3.1:8b", host: str = "http://localhost:11434"):
        self.model = model
        self.host = host
        self.available = False
        self.personality = PersonalityManager()
        self._check_availability()

    def _check_availability(self):
        if ollama is None:
            self.available = False
            return
        try:
            client = ollama.Client(host=self.host)
            models = client.list()
            model_names = [m.model for m in models.models] if hasattr(models, 'models') else []
            self.available = any(self.model.split(":")[0] in name for name in model_names)
            if not self.available:
                print(f"Model '{self.model}' not found. Available models: {model_names}")
                print(f"Run: ollama pull {self.model}")
        except Exception as e:
            self.available = False
            print(f"Ollama not reachable at {self.host}: {e}")

    def get_system_prompt(self) -> str:
        return SYSTEM_PROMPT_TEMPLATE.format(
            personality_block=self.personality.build_system_prompt_prefix(),
            current_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )

    def chat(self, messages: list[dict], conversation_history: list[dict] = None) -> str:
        if not self.available:
            return (
                "⚠️ I'm not connected to Ollama right now. Please make sure:\n"
                f"1. Ollama is running (check http://localhost:11434)\n"
                f"2. The model is pulled: `ollama pull {self.model}`\n\n"
                "I can still manage reminders and files using the built-in tools!"
            )

        full_messages = [{"role": "system", "content": self.get_system_prompt()}]
        if conversation_history:
            full_messages.extend(conversation_history)
        full_messages.extend(messages)

        last_user_msg = next(
            (m["content"] for m in reversed(messages) if m["role"] == "user"), ""
        )
        tlog.log_llm_query(last_user_msg[:100], self.model)

        try:
            client = ollama.Client(host=self.host)
            response = client.chat(model=self.model, messages=full_messages)
            return response.message.content
        except Exception as e:
            tlog.log_error("LLM query failed", str(e))
            return f"⚠️ Error communicating with the local LLM: {str(e)}"

    def parse_tool_calls(self, response: str) -> list[dict]:
        tool_calls = []
        pattern = r'\[TOOL_CALL\]\s*(.*?)\s*\[/TOOL_CALL\]'
        matches = re.findall(pattern, response, re.DOTALL)
        for match in matches:
            try:
                call = json.loads(match.strip())
                if "tool" in call:
                    tool_calls.append(call)
                    tlog.log_tool_call(call["tool"], json.dumps(call.get("params", {})))
            except json.JSONDecodeError:
                tlog.log_error("Failed to parse tool call", match[:200])
        return tool_calls

    def get_clean_response(self, response: str) -> str:
        cleaned = re.sub(r'\[TOOL_CALL\].*?\[/TOOL_CALL\]', '', response, flags=re.DOTALL)
        return cleaned.strip()

    def is_available(self) -> bool:
        self._check_availability()
        return self.available
