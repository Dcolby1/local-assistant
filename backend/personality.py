"""
personality.py - Manage the assistant's personality and behavior.
Users can customize the name, tone, and personality traits.
"""

import os
import json
from pathlib import Path

PERSONALITY_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "personality.json"
)

DEFAULT_PERSONALITY = {
    "name": "Local Assistant",
    "greeting": "Hi! I'm your local assistant. Everything runs on your machine — no data leaves.",
    "tone": "Friendly and helpful",
    "traits": "Concise, transparent about actions, privacy-focused",
    "custom_instructions": "",
}


class PersonalityManager:
    def __init__(self):
        self.personality = self._load()

    def _load(self) -> dict:
        """Load personality from disk, or return defaults."""
        try:
            if os.path.exists(PERSONALITY_PATH):
                with open(PERSONALITY_PATH, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                # Merge with defaults in case new fields were added
                merged = {**DEFAULT_PERSONALITY, **saved}
                return merged
        except Exception:
            pass
        return dict(DEFAULT_PERSONALITY)

    def save(self):
        """Persist current personality to disk."""
        os.makedirs(os.path.dirname(PERSONALITY_PATH), exist_ok=True)
        with open(PERSONALITY_PATH, "w", encoding="utf-8") as f:
            json.dump(self.personality, f, indent=2)

    def get(self, key: str) -> str:
        return self.personality.get(key, DEFAULT_PERSONALITY.get(key, ""))

    def set(self, key: str, value: str):
        self.personality[key] = value

    def update(self, **kwargs):
        for k, v in kwargs.items():
            self.personality[k] = v
        self.save()

    def reset(self):
        self.personality = dict(DEFAULT_PERSONALITY)
        self.save()

    def build_system_prompt_prefix(self) -> str:
        """Build the personality section of the system prompt."""
        p = self.personality
        lines = []
        lines.append(f"Your name is {p['name']}.")
        if p.get("tone"):
            lines.append(f"Your tone is: {p['tone']}.")
        if p.get("traits"):
            lines.append(f"Your personality traits: {p['traits']}.")
        if p.get("custom_instructions"):
            lines.append(f"Additional instructions from the user: {p['custom_instructions']}")
        return "\n".join(lines)
