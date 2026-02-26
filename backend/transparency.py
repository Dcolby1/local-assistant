"""
transparency.py - Audit and transparency layer.
Every action the assistant takes is logged here so the user
can see exactly what happened, when, and why.
"""

from datetime import datetime
from backend.database import log_action, get_audit_log, clear_audit_log


class TransparencyLogger:
    """Wraps audit logging with structured action types."""

    # Action type constants
    LLM_QUERY = "llm_query"
    FILE_SCAN = "file_scan"
    FILE_READ = "file_read"
    FILE_MOVE = "file_move"
    REMINDER_CREATE = "reminder_create"
    REMINDER_COMPLETE = "reminder_complete"
    REMINDER_DELETE = "reminder_delete"
    DIRECTORY_ACCESS = "directory_access"
    TOOL_CALL = "tool_call"
    ERROR = "error"
    USER_ACTION = "user_action"

    @staticmethod
    def log(action_type: str, description: str, details: str = ""):
        """Log an action to the audit trail."""
        log_action(action_type, description, details)

    @staticmethod
    def log_llm_query(prompt_summary: str, model: str):
        """Log that a query was sent to the local LLM."""
        log_action(
            TransparencyLogger.LLM_QUERY,
            f"Sent query to local LLM ({model})",
            f"Prompt summary: {prompt_summary[:200]}..."
            if len(prompt_summary) > 200
            else f"Prompt summary: {prompt_summary}",
        )

    @staticmethod
    def log_file_scan(directory: str, file_count: int):
        """Log that a directory was scanned."""
        log_action(
            TransparencyLogger.FILE_SCAN,
            f"Scanned directory: {directory}",
            f"Found {file_count} files",
        )

    @staticmethod
    def log_file_read(file_path: str, reason: str):
        """Log that a file's metadata was read."""
        log_action(
            TransparencyLogger.FILE_READ,
            f"Read file metadata: {file_path}",
            f"Reason: {reason}",
        )

    @staticmethod
    def log_file_move(source: str, destination: str):
        """Log a file move/rename operation."""
        log_action(
            TransparencyLogger.FILE_MOVE,
            f"Moved file: {source} -> {destination}",
            "",
        )

    @staticmethod
    def log_reminder(action: str, title: str, details: str = ""):
        """Log a reminder action."""
        log_action(action, f"Reminder: {title}", details)

    @staticmethod
    def log_tool_call(tool_name: str, params: str):
        """Log that the LLM invoked a tool."""
        log_action(
            TransparencyLogger.TOOL_CALL,
            f"Tool called: {tool_name}",
            f"Parameters: {params}",
        )

    @staticmethod
    def log_error(description: str, details: str = ""):
        """Log an error."""
        log_action(TransparencyLogger.ERROR, description, details)

    @staticmethod
    def get_recent(limit: int = 100) -> list[dict]:
        """Get recent audit log entries."""
        return get_audit_log(limit)

    @staticmethod
    def clear():
        """Clear the entire audit log (user-initiated only)."""
        clear_audit_log()


# Convenience alias
tlog = TransparencyLogger()
