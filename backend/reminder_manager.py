"""
reminder_manager.py - Local reminder and notification system.
Uses system notifications + chime sounds. All data stored locally.
"""

import threading
from datetime import datetime, timedelta

from backend.database import (
    add_reminder,
    get_reminders,
    complete_reminder,
    delete_reminder,
)
from backend.transparency import tlog
from backend.notifier import notify_reminder


class ReminderManager:
    def __init__(self):
        self._check_timer = None
        self._running = False

    def create(self, title: str, description: str = "", due_at: str = "") -> dict:
        if not due_at:
            due_at = (datetime.now() + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M")

        try:
            parsed = datetime.strptime(due_at, "%Y-%m-%d %H:%M")
            due_at_str = parsed.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            return {"error": f"Invalid date format: {due_at}. Use YYYY-MM-DD HH:MM"}

        rid = add_reminder(title, description, due_at_str)
        tlog.log_reminder(
            tlog.REMINDER_CREATE, title,
            f"Due: {due_at_str} | Description: {description}",
        )
        return {
            "id": rid, "title": title,
            "description": description, "due_at": due_at_str, "status": "created",
        }

    def list_active(self) -> list[dict]:
        return get_reminders(include_completed=False)

    def list_all(self) -> list[dict]:
        return get_reminders(include_completed=True)

    def mark_complete(self, reminder_id: int) -> dict:
        complete_reminder(reminder_id)
        tlog.log_reminder(tlog.REMINDER_COMPLETE, f"Reminder #{reminder_id}", "Marked as complete")
        return {"id": reminder_id, "status": "completed"}

    def remove(self, reminder_id: int) -> dict:
        delete_reminder(reminder_id)
        tlog.log_reminder(tlog.REMINDER_DELETE, f"Reminder #{reminder_id}", "Deleted")
        return {"id": reminder_id, "status": "deleted"}

    def check_due_reminders(self) -> list[dict]:
        now = datetime.now()
        reminders = self.list_active()
        due = []
        for r in reminders:
            try:
                due_time = datetime.strptime(r["due_at"], "%Y-%m-%d %H:%M")
                if due_time <= now:
                    due.append(r)
                    notify_reminder(r["title"], r.get("description", ""))
            except (ValueError, KeyError):
                continue
        return due

    def start_checking(self, interval_seconds: int = 60):
        self._running = True
        self._schedule_check(interval_seconds)

    def stop_checking(self):
        self._running = False
        if self._check_timer:
            self._check_timer.cancel()

    def _schedule_check(self, interval: int):
        if not self._running:
            return
        self.check_due_reminders()
        self._check_timer = threading.Timer(interval, self._schedule_check, [interval])
        self._check_timer.daemon = True
        self._check_timer.start()
