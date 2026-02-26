"""
tool_router.py - Routes LLM tool calls to the appropriate backend module.
Acts as the bridge between the LLM's intent and actual system actions.
"""

import json
from backend.reminder_manager import ReminderManager
from backend.file_assistant import FileAssistant
from backend.transparency import tlog


class ToolRouter:
    def __init__(self, reminder_manager: ReminderManager, file_assistant: FileAssistant):
        self.reminders = reminder_manager
        self.files = file_assistant

    def execute(self, tool_call: dict) -> str:
        """
        Execute a tool call from the LLM and return a result string.
        
        Args:
            tool_call: {"tool": "tool_name", "params": {...}}
            
        Returns:
            A human-readable result string to feed back to the LLM or display.
        """
        tool_name = tool_call.get("tool", "")
        params = tool_call.get("params", {})

        tlog.log_tool_call(tool_name, json.dumps(params))

        try:
            if tool_name == "create_reminder":
                result = self.reminders.create(
                    title=params.get("title", "Untitled"),
                    description=params.get("description", ""),
                    due_at=params.get("due_at", ""),
                )
                if "error" in result:
                    return f"❌ Failed to create reminder: {result['error']}"
                return (
                    f"✅ Reminder created: '{result['title']}'\n"
                    f"   Due: {result['due_at']}\n"
                    f"   ID: #{result['id']}"
                )

            elif tool_name == "list_reminders":
                reminders = self.reminders.list_active()
                if not reminders:
                    return "📋 No active reminders."
                lines = ["📋 Active reminders:"]
                for r in reminders:
                    status = "✅" if r.get("is_completed") else "⏰"
                    lines.append(f"  {status} #{r['id']}: {r['title']} (due: {r['due_at']})")
                return "\n".join(lines)

            elif tool_name == "complete_reminder":
                rid = params.get("reminder_id")
                if rid is None:
                    return "❌ Missing reminder_id"
                result = self.reminders.mark_complete(int(rid))
                return f"✅ Reminder #{rid} marked as complete."

            elif tool_name == "scan_directory":
                directory = params.get("directory", "")
                if not directory:
                    return "❌ No directory specified."
                result = self.files.scan_directory(directory)
                if "error" in result:
                    return f"❌ {result['error']}"
                lines = [
                    f"📂 Scanned: {result['directory']}",
                    f"   Total files: {result['total_files']}",
                    f"   Total size: {result['total_size_mb']} MB",
                    "   Breakdown by type:",
                ]
                for ftype, count in result["by_type"].items():
                    lines.append(f"     • {ftype}: {count}")
                return "\n".join(lines)

            elif tool_name == "search_files":
                query = params.get("query", "")
                if not query:
                    return "❌ No search query provided."
                results = self.files.search(query)
                if not results:
                    return f"🔍 No files found matching '{query}'."
                lines = [f"🔍 Found {len(results)} file(s) matching '{query}':"]
                for f in results[:20]:  # Limit display
                    size_kb = f.get("file_size", 0) / 1024
                    lines.append(f"  📄 {f['file_name']} ({size_kb:.1f} KB) - {f['file_path']}")
                return "\n".join(lines)

            elif tool_name == "sort_files":
                directory = params.get("directory", "")
                if not directory:
                    return "❌ No directory specified."
                result = self.files.suggest_organization(directory)
                if "error" in result:
                    return f"❌ {result['error']}"
                if not result["suggestions"]:
                    return f"📂 {directory} looks fairly organized already!"
                lines = [f"📂 Organization suggestions for {directory}:"]
                for s in result["suggestions"]:
                    lines.append(f"\n  📁 {s['action']}")
                    lines.append(f"     {s['reason']}")
                    for fname in s["files"][:5]:
                        lines.append(f"       → {fname}")
                    if len(s["files"]) > 5:
                        lines.append(f"       ... and {len(s['files']) - 5} more")
                return "\n".join(lines)

            else:
                return f"⚠️ Unknown tool: {tool_name}"

        except Exception as e:
            tlog.log_error(f"Tool execution failed: {tool_name}", str(e))
            return f"❌ Error executing {tool_name}: {str(e)}"

    def execute_all(self, tool_calls: list[dict]) -> list[str]:
        """Execute multiple tool calls and return all results."""
        return [self.execute(call) for call in tool_calls]
