"""
app.py - Main desktop application using CustomTkinter.
Features: Chat, Reminders (with dropdowns), Calendar, Files,
          Personality config, Transparency Log, chime + desktop notifications.
"""

import sys
import os
import threading
import calendar as cal_mod
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import filedialog

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import customtkinter as ctk
from backend.database import (
    init_db, create_conversation, add_message,
    get_messages, get_conversations, get_reminders,
)
from backend.llm_engine import LLMEngine
from backend.reminder_manager import ReminderManager
from backend.file_assistant import FileAssistant
from backend.tool_router import ToolRouter
from backend.transparency import tlog
from backend.personality import PersonalityManager
from backend.notifier import notify_thinking_done

# ── Theme ─────────────────────────────────────────────────────────

ACCENT = "#6C5CE7"
ACCENT_HOVER = "#5A4BD1"
BG_DARK = "#1A1A2E"
BG_SIDEBAR = "#16213E"
BG_CARD = "#0F3460"
BG_INPUT = "#1A1A3E"
TEXT_PRIMARY = "#EAEAEA"
TEXT_SECONDARY = "#8B8FAD"
TEXT_MUTED = "#5C5F7E"
SUCCESS = "#00D2A0"
WARNING = "#FFC048"
ERROR = "#FF6B6B"
CAL_TODAY = "#6C5CE7"
CAL_HAS_REMINDER = "#00D2A0"


class LocalAssistantApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        init_db()
        self.llm = LLMEngine()
        self.reminders = ReminderManager()
        self.files = FileAssistant()
        self.router = ToolRouter(self.reminders, self.files)
        self.personality = self.llm.personality

        self.reminders.start_checking(interval_seconds=60)

        self.current_conversation_id = None
        self.current_page = "chat"
        self.cal_year = datetime.now().year
        self.cal_month = datetime.now().month

        self.title("Local Assistant")
        self.geometry("1100x750")
        self.minsize(900, 600)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        self.configure(fg_color=BG_DARK)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_area()
        self.show_chat()

    # ══════════════════════════════════════════════════════════════
    # SIDEBAR
    # ══════════════════════════════════════════════════════════════

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=220, fg_color=BG_SIDEBAR, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        title_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        title_frame.pack(fill="x", padx=20, pady=(25, 5))
        ctk.CTkLabel(title_frame, text="⚡", font=ctk.CTkFont(size=28),
                      text_color=ACCENT).pack(side="left")
        ctk.CTkLabel(title_frame, text=" Local Assistant",
                      font=ctk.CTkFont(size=18, weight="bold"),
                      text_color=TEXT_PRIMARY).pack(side="left")

        status_text = "● Online" if self.llm.is_available() else "○ LLM Offline"
        status_color = SUCCESS if self.llm.is_available() else TEXT_MUTED
        self.status_label = ctk.CTkLabel(self.sidebar, text=status_text,
                                          font=ctk.CTkFont(size=11), text_color=status_color)
        self.status_label.pack(padx=25, anchor="w", pady=(0, 20))

        self.nav_buttons = {}
        nav_items = [
            ("chat", "💬  Chat"),
            ("reminders", "🔔  Reminders"),
            ("calendar", "📅  Calendar"),
            ("files", "📂  Files"),
            ("personality", "🎭  Personality"),
            ("audit", "🔍  Transparency Log"),
        ]
        for key, label in nav_items:
            btn = ctk.CTkButton(
                self.sidebar, text=label, font=ctk.CTkFont(size=14),
                fg_color="transparent", text_color=TEXT_SECONDARY,
                hover_color=BG_CARD, anchor="w", height=40, corner_radius=8,
                command=lambda k=key: self._navigate(k),
            )
            btn.pack(fill="x", padx=12, pady=2)
            self.nav_buttons[key] = btn

        ctk.CTkFrame(self.sidebar, fg_color="transparent").pack(fill="both", expand=True)
        ctk.CTkLabel(self.sidebar, text="100% Local • 100% Private",
                      font=ctk.CTkFont(size=10), text_color=TEXT_MUTED).pack(pady=(0, 15))

    def _navigate(self, page: str):
        self._navigate_style(page)
        self.current_page = page
        pages = {
            "chat": self.show_chat,
            "reminders": self.show_reminders,
            "calendar": self.show_calendar,
            "files": self.show_files,
            "personality": self.show_personality,
            "audit": self.show_audit,
        }
        pages.get(page, self.show_chat)()

    def _navigate_style(self, active: str):
        for key, btn in self.nav_buttons.items():
            if key == active:
                btn.configure(fg_color=ACCENT, text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color=TEXT_SECONDARY)

    # ══════════════════════════════════════════════════════════════
    # MAIN AREA
    # ══════════════════════════════════════════════════════════════

    def _build_main_area(self):
        self.main_frame = ctk.CTkFrame(self, fg_color=BG_DARK, corner_radius=0)
        self.main_frame.grid(row=0, column=1, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(0, weight=1)

    def _clear_main(self):
        for w in self.main_frame.winfo_children():
            w.destroy()

    # ══════════════════════════════════════════════════════════════
    # CHAT PAGE
    # ══════════════════════════════════════════════════════════════

    def show_chat(self):
        self._clear_main()
        self._navigate_style("chat")

        container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(container, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(header, text="Chat", font=ctk.CTkFont(size=24, weight="bold"),
                      text_color=TEXT_PRIMARY).pack(side="left")
        ctk.CTkButton(header, text="+ New Chat", font=ctk.CTkFont(size=13),
                       fg_color=ACCENT, hover_color=ACCENT_HOVER, height=32,
                       width=110, corner_radius=8,
                       command=self._new_conversation).pack(side="right")

        self.chat_display = ctk.CTkScrollableFrame(container, fg_color=BG_SIDEBAR, corner_radius=12)
        self.chat_display.grid(row=1, column=0, sticky="nsew")

        if self.current_conversation_id:
            self._load_messages()
        else:
            self._new_conversation()

        input_frame = ctk.CTkFrame(container, fg_color="transparent", height=50)
        input_frame.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        input_frame.grid_columnconfigure(0, weight=1)

        self.chat_input = ctk.CTkEntry(
            input_frame,
            placeholder_text="Type a message... (try: 'remind me to study at 5pm')",
            font=ctk.CTkFont(size=14), fg_color=BG_INPUT, border_color=BG_CARD,
            text_color=TEXT_PRIMARY, height=45, corner_radius=10,
        )
        self.chat_input.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.chat_input.bind("<Return>", self._send_message)

        ctk.CTkButton(
            input_frame, text="Send", font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=ACCENT, hover_color=ACCENT_HOVER, width=80, height=45,
            corner_radius=10, command=self._send_message,
        ).grid(row=0, column=1)

    def _new_conversation(self):
        self.current_conversation_id = create_conversation()
        if hasattr(self, "chat_display"):
            for w in self.chat_display.winfo_children():
                w.destroy()
            greeting = self.personality.get("greeting")
            self._add_chat_bubble("assistant",
                f"👋 {greeting}\n\n"
                "I can help you with:\n"
                "• Set reminders and calendar events\n"
                "• Scan and organize files (only in folders you approve)\n"
                "• Answer questions using the local LLM\n\n"
                "What would you like to do?"
            )

    def _add_chat_bubble(self, role: str, content: str):
        is_user = role == "user"
        bubble = ctk.CTkFrame(self.chat_display,
                               fg_color=ACCENT if is_user else BG_CARD, corner_radius=12)
        bubble.pack(fill="x", padx=(80 if is_user else 10, 10 if is_user else 80),
                    pady=5, anchor="e" if is_user else "w")

        ctk.CTkLabel(bubble, text="You" if is_user else self.personality.get("name"),
                      font=ctk.CTkFont(size=11, weight="bold"),
                      text_color="white" if is_user else ACCENT).pack(anchor="w", padx=12, pady=(8, 0))
        ctk.CTkLabel(bubble, text=content, font=ctk.CTkFont(size=13),
                      text_color="white" if is_user else TEXT_PRIMARY,
                      wraplength=500, justify="left").pack(anchor="w", padx=12, pady=(2, 10))

    def _load_messages(self):
        if not self.current_conversation_id:
            return
        for msg in get_messages(self.current_conversation_id):
            self._add_chat_bubble(msg["role"], msg["content"])

    def _send_message(self, event=None):
        if not hasattr(self, "chat_input"):
            return
        user_text = self.chat_input.get().strip()
        if not user_text:
            return
        self.chat_input.delete(0, "end")

        if self.current_conversation_id:
            add_message(self.current_conversation_id, "user", user_text)
        self._add_chat_bubble("user", user_text)

        thinking = ctk.CTkFrame(self.chat_display, fg_color=BG_CARD, corner_radius=12)
        thinking.pack(fill="x", padx=(10, 80), pady=5, anchor="w")
        ctk.CTkLabel(thinking, text="⏳ Thinking...", font=ctk.CTkFont(size=13),
                      text_color=TEXT_SECONDARY).pack(padx=12, pady=10)

        def process():
            messages = [{"role": "user", "content": user_text}]
            history = []
            if self.current_conversation_id:
                hist = get_messages(self.current_conversation_id)
                history = [{"role": m["role"], "content": m["content"]} for m in hist[:-1]]

            response = self.llm.chat(messages, conversation_history=history[-10:])
            tool_calls = self.llm.parse_tool_calls(response)
            tool_results = self.router.execute_all(tool_calls) if tool_calls else []
            clean = self.llm.get_clean_response(response)

            full = clean
            if tool_results:
                full += "\n\n" + "\n\n".join(tool_results)
            if not full.strip():
                full = "\n".join(tool_results) if tool_results else "I'm not sure how to respond to that."

            # Chime + desktop notification when done
            notify_thinking_done(full[:80])

            self.after(0, lambda: self._display_response(thinking, full))

        threading.Thread(target=process, daemon=True).start()

    def _display_response(self, thinking_frame, response: str):
        thinking_frame.destroy()
        self._add_chat_bubble("assistant", response)
        if self.current_conversation_id:
            add_message(self.current_conversation_id, "assistant", response)

    # ══════════════════════════════════════════════════════════════
    # REMINDERS PAGE (with dropdown time pickers)
    # ══════════════════════════════════════════════════════════════

    def show_reminders(self):
        self._clear_main()
        self._navigate_style("reminders")

        container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)

        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", pady=(0, 15))
        ctk.CTkLabel(header, text="🔔 Reminders", font=ctk.CTkFont(size=24, weight="bold"),
                      text_color=TEXT_PRIMARY).pack(side="left")
        ctk.CTkButton(header, text="+ New Reminder", font=ctk.CTkFont(size=13),
                       fg_color=ACCENT, hover_color=ACCENT_HOVER, height=32,
                       corner_radius=8, command=self._show_add_reminder_dialog).pack(side="right")

        self.reminders_list = ctk.CTkScrollableFrame(container, fg_color=BG_SIDEBAR, corner_radius=12)
        self.reminders_list.pack(fill="both", expand=True)
        self._refresh_reminders()

    def _refresh_reminders(self):
        if not hasattr(self, "reminders_list"):
            return
        for w in self.reminders_list.winfo_children():
            w.destroy()

        active = self.reminders.list_active()
        if not active:
            ctk.CTkLabel(self.reminders_list, text="No active reminders. Create one to get started!",
                          font=ctk.CTkFont(size=14), text_color=TEXT_SECONDARY).pack(pady=40)
            return

        for r in active:
            card = ctk.CTkFrame(self.reminders_list, fg_color=BG_CARD, corner_radius=10)
            card.pack(fill="x", padx=10, pady=5)

            info = ctk.CTkFrame(card, fg_color="transparent")
            info.pack(fill="x", padx=15, pady=10, side="left", expand=True)
            ctk.CTkLabel(info, text=r["title"], font=ctk.CTkFont(size=15, weight="bold"),
                          text_color=TEXT_PRIMARY).pack(anchor="w")
            due_text = f"Due: {r['due_at']}"
            if r.get("description"):
                due_text += f"  •  {r['description']}"
            ctk.CTkLabel(info, text=due_text, font=ctk.CTkFont(size=12),
                          text_color=TEXT_SECONDARY).pack(anchor="w")

            actions = ctk.CTkFrame(card, fg_color="transparent")
            actions.pack(side="right", padx=10)
            ctk.CTkButton(actions, text="✓", width=35, height=35, fg_color=SUCCESS,
                           hover_color="#00B389", corner_radius=8,
                           command=lambda rid=r["id"]: self._complete_reminder(rid)).pack(side="left", padx=3)
            ctk.CTkButton(actions, text="✕", width=35, height=35, fg_color=ERROR,
                           hover_color="#E55555", corner_radius=8,
                           command=lambda rid=r["id"]: self._delete_reminder(rid)).pack(side="left", padx=3)

    def _show_add_reminder_dialog(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("New Reminder")
        dialog.geometry("450x420")
        dialog.configure(fg_color=BG_DARK)
        dialog.transient(self)
        dialog.grab_set()

        ctk.CTkLabel(dialog, text="New Reminder", font=ctk.CTkFont(size=20, weight="bold"),
                      text_color=TEXT_PRIMARY).pack(pady=(20, 15))

        # Title
        title_entry = ctk.CTkEntry(dialog, placeholder_text="Reminder title", fg_color=BG_INPUT,
                                    text_color=TEXT_PRIMARY, width=350, height=40, corner_radius=8)
        title_entry.pack(pady=5)

        # Description
        desc_entry = ctk.CTkEntry(dialog, placeholder_text="Description (optional)", fg_color=BG_INPUT,
                                   text_color=TEXT_PRIMARY, width=350, height=40, corner_radius=8)
        desc_entry.pack(pady=5)

        # ── Date dropdowns ────────────────────────────────────────
        ctk.CTkLabel(dialog, text="Due Date & Time", font=ctk.CTkFont(size=13, weight="bold"),
                      text_color=TEXT_SECONDARY).pack(pady=(15, 5))

        date_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        date_frame.pack(pady=5)

        now = datetime.now()

        # Month dropdown
        months = [f"{i:02d}" for i in range(1, 13)]
        month_var = ctk.StringVar(value=f"{now.month:02d}")
        ctk.CTkLabel(date_frame, text="Month", font=ctk.CTkFont(size=11),
                      text_color=TEXT_MUTED).grid(row=0, column=0, padx=5)
        month_menu = ctk.CTkOptionMenu(date_frame, variable=month_var, values=months,
                                        width=70, height=35, fg_color=BG_INPUT,
                                        button_color=ACCENT, button_hover_color=ACCENT_HOVER)
        month_menu.grid(row=1, column=0, padx=5)

        # Day dropdown
        days = [f"{i:02d}" for i in range(1, 32)]
        day_var = ctk.StringVar(value=f"{now.day:02d}")
        ctk.CTkLabel(date_frame, text="Day", font=ctk.CTkFont(size=11),
                      text_color=TEXT_MUTED).grid(row=0, column=1, padx=5)
        day_menu = ctk.CTkOptionMenu(date_frame, variable=day_var, values=days,
                                      width=70, height=35, fg_color=BG_INPUT,
                                      button_color=ACCENT, button_hover_color=ACCENT_HOVER)
        day_menu.grid(row=1, column=1, padx=5)

        # Year dropdown
        years = [str(y) for y in range(now.year, now.year + 3)]
        year_var = ctk.StringVar(value=str(now.year))
        ctk.CTkLabel(date_frame, text="Year", font=ctk.CTkFont(size=11),
                      text_color=TEXT_MUTED).grid(row=0, column=2, padx=5)
        year_menu = ctk.CTkOptionMenu(date_frame, variable=year_var, values=years,
                                       width=85, height=35, fg_color=BG_INPUT,
                                       button_color=ACCENT, button_hover_color=ACCENT_HOVER)
        year_menu.grid(row=1, column=2, padx=5)

        # Time dropdowns
        time_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        time_frame.pack(pady=5)

        hours = [f"{i:02d}" for i in range(0, 24)]
        hour_var = ctk.StringVar(value=f"{now.hour:02d}")
        ctk.CTkLabel(time_frame, text="Hour", font=ctk.CTkFont(size=11),
                      text_color=TEXT_MUTED).grid(row=0, column=0, padx=5)
        hour_menu = ctk.CTkOptionMenu(time_frame, variable=hour_var, values=hours,
                                       width=80, height=35, fg_color=BG_INPUT,
                                       button_color=ACCENT, button_hover_color=ACCENT_HOVER)
        hour_menu.grid(row=1, column=0, padx=5)

        ctk.CTkLabel(time_frame, text=":", font=ctk.CTkFont(size=18, weight="bold"),
                      text_color=TEXT_PRIMARY).grid(row=1, column=1)

        minutes = [f"{i:02d}" for i in range(0, 60, 5)]
        minute_var = ctk.StringVar(value="00")
        ctk.CTkLabel(time_frame, text="Min", font=ctk.CTkFont(size=11),
                      text_color=TEXT_MUTED).grid(row=0, column=2, padx=5)
        min_menu = ctk.CTkOptionMenu(time_frame, variable=minute_var, values=minutes,
                                      width=80, height=35, fg_color=BG_INPUT,
                                      button_color=ACCENT, button_hover_color=ACCENT_HOVER)
        min_menu.grid(row=1, column=2, padx=5)

        def save():
            title = title_entry.get().strip()
            if not title:
                return
            due = f"{year_var.get()}-{month_var.get()}-{day_var.get()} {hour_var.get()}:{minute_var.get()}"
            self.reminders.create(title=title, description=desc_entry.get().strip(), due_at=due)
            dialog.destroy()
            self._refresh_reminders()

        ctk.CTkButton(dialog, text="Create Reminder", fg_color=ACCENT,
                       hover_color=ACCENT_HOVER, height=40, width=200,
                       corner_radius=8, command=save).pack(pady=20)

    def _complete_reminder(self, rid):
        self.reminders.mark_complete(rid)
        self._refresh_reminders()

    def _delete_reminder(self, rid):
        self.reminders.remove(rid)
        self._refresh_reminders()

    # ══════════════════════════════════════════════════════════════
    # CALENDAR PAGE
    # ══════════════════════════════════════════════════════════════

    def show_calendar(self):
        self._clear_main()
        self._navigate_style("calendar")

        container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)

        # Header with navigation
        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", pady=(0, 15))

        ctk.CTkButton(header, text="◀", width=40, height=36, fg_color=BG_CARD,
                       hover_color=ACCENT, corner_radius=8, font=ctk.CTkFont(size=16),
                       command=self._cal_prev_month).pack(side="left", padx=(0, 10))

        self.cal_title_label = ctk.CTkLabel(
            header, text="", font=ctk.CTkFont(size=22, weight="bold"), text_color=TEXT_PRIMARY)
        self.cal_title_label.pack(side="left")

        ctk.CTkButton(header, text="▶", width=40, height=36, fg_color=BG_CARD,
                       hover_color=ACCENT, corner_radius=8, font=ctk.CTkFont(size=16),
                       command=self._cal_next_month).pack(side="left", padx=10)

        ctk.CTkButton(header, text="Today", width=70, height=32, fg_color=ACCENT,
                       hover_color=ACCENT_HOVER, corner_radius=8, font=ctk.CTkFont(size=13),
                       command=self._cal_go_today).pack(side="right")

        # Calendar grid
        self.cal_grid_frame = ctk.CTkFrame(container, fg_color=BG_SIDEBAR, corner_radius=12)
        self.cal_grid_frame.pack(fill="both", expand=True)

        # Day details panel
        self.cal_detail_frame = ctk.CTkFrame(container, fg_color=BG_CARD, corner_radius=10, height=120)
        self.cal_detail_frame.pack(fill="x", pady=(10, 0))
        self.cal_detail_frame.pack_propagate(False)

        self.cal_detail_label = ctk.CTkLabel(
            self.cal_detail_frame, text="Click a day to see reminders",
            font=ctk.CTkFont(size=13), text_color=TEXT_SECONDARY)
        self.cal_detail_label.pack(pady=15, padx=15, anchor="w")

        self._render_calendar()

    def _render_calendar(self):
        for w in self.cal_grid_frame.winfo_children():
            w.destroy()

        month_name = cal_mod.month_name[self.cal_month]
        self.cal_title_label.configure(text=f"📅  {month_name} {self.cal_year}")

        # Configure grid columns to be equal width
        for col in range(7):
            self.cal_grid_frame.grid_columnconfigure(col, weight=1)

        # Day-of-week headers
        day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        for i, name in enumerate(day_names):
            ctk.CTkLabel(
                self.cal_grid_frame, text=name,
                font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_MUTED,
            ).grid(row=0, column=i, pady=(12, 6), padx=4)

        # Get reminders for this month
        all_reminders = get_reminders(include_completed=False)
        reminder_days = set()
        for r in all_reminders:
            try:
                dt = datetime.strptime(r["due_at"], "%Y-%m-%d %H:%M")
                if dt.year == self.cal_year and dt.month == self.cal_month:
                    reminder_days.add(dt.day)
            except (ValueError, KeyError):
                continue

        today = datetime.now()
        month_cal = cal_mod.monthcalendar(self.cal_year, self.cal_month)

        for row_idx, week in enumerate(month_cal):
            for col_idx, day in enumerate(week):
                if day == 0:
                    # Empty cell
                    ctk.CTkLabel(self.cal_grid_frame, text="",
                                  width=60, height=50).grid(row=row_idx + 1, column=col_idx, padx=3, pady=3)
                    continue

                is_today = (day == today.day and self.cal_month == today.month
                            and self.cal_year == today.year)
                has_reminder = day in reminder_days

                if is_today:
                    bg = CAL_TODAY
                elif has_reminder:
                    bg = CAL_HAS_REMINDER
                else:
                    bg = BG_CARD

                btn = ctk.CTkButton(
                    self.cal_grid_frame, text=str(day),
                    width=60, height=50, corner_radius=8,
                    fg_color=bg, hover_color=ACCENT_HOVER,
                    font=ctk.CTkFont(size=14, weight="bold" if is_today or has_reminder else "normal"),
                    text_color="white",
                    command=lambda d=day: self._cal_show_day(d),
                )
                btn.grid(row=row_idx + 1, column=col_idx, padx=3, pady=3, sticky="nsew")

        # Make rows expand
        for r in range(len(month_cal) + 1):
            self.cal_grid_frame.grid_rowconfigure(r, weight=1 if r > 0 else 0)

    def _cal_show_day(self, day: int):
        """Show reminders for a specific day."""
        date_str = f"{self.cal_year}-{self.cal_month:02d}-{day:02d}"
        all_reminders = get_reminders(include_completed=False)

        day_reminders = []
        for r in all_reminders:
            try:
                if r["due_at"].startswith(date_str):
                    day_reminders.append(r)
            except (KeyError, TypeError):
                continue

        for w in self.cal_detail_frame.winfo_children():
            w.destroy()

        date_label = f"{cal_mod.month_name[self.cal_month]} {day}, {self.cal_year}"

        if not day_reminders:
            ctk.CTkLabel(
                self.cal_detail_frame,
                text=f"{date_label}  —  No reminders",
                font=ctk.CTkFont(size=14), text_color=TEXT_SECONDARY,
            ).pack(pady=15, padx=15, anchor="w")
        else:
            ctk.CTkLabel(
                self.cal_detail_frame,
                text=f"{date_label}  —  {len(day_reminders)} reminder(s):",
                font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_PRIMARY,
            ).pack(pady=(12, 5), padx=15, anchor="w")

            for r in day_reminders:
                time_part = r["due_at"].split(" ")[1] if " " in r["due_at"] else ""
                text = f"  🔔 {time_part}  {r['title']}"
                if r.get("description"):
                    text += f"  —  {r['description']}"
                ctk.CTkLabel(
                    self.cal_detail_frame, text=text,
                    font=ctk.CTkFont(size=13), text_color=TEXT_SECONDARY,
                ).pack(anchor="w", padx=15, pady=1)

    def _cal_prev_month(self):
        if self.cal_month == 1:
            self.cal_month = 12
            self.cal_year -= 1
        else:
            self.cal_month -= 1
        self._render_calendar()

    def _cal_next_month(self):
        if self.cal_month == 12:
            self.cal_month = 1
            self.cal_year += 1
        else:
            self.cal_month += 1
        self._render_calendar()

    def _cal_go_today(self):
        now = datetime.now()
        self.cal_year = now.year
        self.cal_month = now.month
        self._render_calendar()

    # ══════════════════════════════════════════════════════════════
    # PERSONALITY PAGE
    # ══════════════════════════════════════════════════════════════

    def show_personality(self):
        self._clear_main()
        self._navigate_style("personality")

        container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)

        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", pady=(0, 15))
        ctk.CTkLabel(header, text="🎭 Personality", font=ctk.CTkFont(size=24, weight="bold"),
                      text_color=TEXT_PRIMARY).pack(side="left")

        # Info
        ctk.CTkLabel(container,
                      text="Customize how your assistant behaves, talks, and introduces itself. Changes are saved locally.",
                      font=ctk.CTkFont(size=12), text_color=TEXT_SECONDARY).pack(anchor="w", pady=(0, 15))

        form = ctk.CTkScrollableFrame(container, fg_color=BG_SIDEBAR, corner_radius=12)
        form.pack(fill="both", expand=True)

        fields = {}

        def add_field(label: str, key: str, height: int = 40, placeholder: str = ""):
            ctk.CTkLabel(form, text=label, font=ctk.CTkFont(size=14, weight="bold"),
                          text_color=TEXT_PRIMARY).pack(anchor="w", padx=20, pady=(15, 3))
            if height > 40:
                entry = ctk.CTkTextbox(form, height=height, fg_color=BG_INPUT,
                                        text_color=TEXT_PRIMARY, corner_radius=8,
                                        font=ctk.CTkFont(size=13))
                entry.insert("1.0", self.personality.get(key))
            else:
                entry = ctk.CTkEntry(form, fg_color=BG_INPUT, text_color=TEXT_PRIMARY,
                                      height=height, corner_radius=8, font=ctk.CTkFont(size=13),
                                      placeholder_text=placeholder)
                entry.insert(0, self.personality.get(key))
            entry.pack(fill="x", padx=20, pady=(0, 5))
            fields[key] = (entry, height > 40)

        add_field("Assistant Name", "name", placeholder="e.g. Jarvis, Nova, Buddy")
        add_field("Greeting Message", "greeting", height=70)
        add_field("Tone", "tone", placeholder="e.g. Friendly and casual, Professional, Sarcastic but helpful")
        add_field("Personality Traits", "traits", placeholder="e.g. Witty, concise, loves puns")
        add_field("Custom Instructions", "custom_instructions", height=100)

        # Preset buttons
        ctk.CTkLabel(form, text="Quick Presets", font=ctk.CTkFont(size=14, weight="bold"),
                      text_color=TEXT_PRIMARY).pack(anchor="w", padx=20, pady=(20, 8))

        presets_frame = ctk.CTkFrame(form, fg_color="transparent")
        presets_frame.pack(fill="x", padx=20, pady=(0, 10))

        presets = [
            ("Professional", {"tone": "Professional and efficient", "traits": "Concise, thorough, formal"}),
            ("Friendly", {"tone": "Warm and friendly", "traits": "Casual, encouraging, uses simple language"}),
            ("Sarcastic", {"tone": "Witty and sarcastic", "traits": "Humorous, dry wit, still helpful underneath"}),
            ("Minimal", {"tone": "Brief and direct", "traits": "Extremely concise, no fluff, just answers"}),
        ]

        for preset_name, preset_vals in presets:
            ctk.CTkButton(
                presets_frame, text=preset_name, width=100, height=32,
                fg_color=BG_CARD, hover_color=ACCENT, corner_radius=8,
                font=ctk.CTkFont(size=12),
                command=lambda v=preset_vals, f=fields: self._apply_preset(v, f),
            ).pack(side="left", padx=5)

        # Save / Reset buttons
        btn_frame = ctk.CTkFrame(form, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=20)

        ctk.CTkButton(
            btn_frame, text="Save Changes", fg_color=ACCENT, hover_color=ACCENT_HOVER,
            height=40, width=150, corner_radius=8, font=ctk.CTkFont(size=14, weight="bold"),
            command=lambda: self._save_personality(fields),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_frame, text="Reset to Default", fg_color=ERROR, hover_color="#E55555",
            height=40, width=150, corner_radius=8, font=ctk.CTkFont(size=14),
            command=lambda: self._reset_personality(fields),
        ).pack(side="left")

        self._personality_fields = fields

    def _apply_preset(self, values: dict, fields: dict):
        for key, val in values.items():
            if key in fields:
                entry, is_textbox = fields[key]
                if is_textbox:
                    entry.delete("1.0", "end")
                    entry.insert("1.0", val)
                else:
                    entry.delete(0, "end")
                    entry.insert(0, val)

    def _save_personality(self, fields: dict):
        for key, (entry, is_textbox) in fields.items():
            if is_textbox:
                val = entry.get("1.0", "end-1c").strip()
            else:
                val = entry.get().strip()
            self.personality.set(key, val)
        self.personality.save()

        # Show confirmation
        self._show_toast("✅ Personality saved!")

    def _reset_personality(self, fields: dict):
        self.personality.reset()
        # Refresh fields
        for key, (entry, is_textbox) in fields.items():
            if is_textbox:
                entry.delete("1.0", "end")
                entry.insert("1.0", self.personality.get(key))
            else:
                entry.delete(0, "end")
                entry.insert(0, self.personality.get(key))
        self._show_toast("🔄 Reset to defaults!")

    def _show_toast(self, message: str):
        """Show a brief toast notification inside the app."""
        toast = ctk.CTkFrame(self.main_frame, fg_color=SUCCESS, corner_radius=10)
        toast.place(relx=0.5, rely=0.95, anchor="center")
        ctk.CTkLabel(toast, text=message, font=ctk.CTkFont(size=13, weight="bold"),
                      text_color="white").pack(padx=20, pady=8)
        self.after(2000, toast.destroy)

    # ══════════════════════════════════════════════════════════════
    # FILES PAGE
    # ══════════════════════════════════════════════════════════════

    def show_files(self):
        self._clear_main()
        self._navigate_style("files")

        container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)

        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", pady=(0, 15))
        ctk.CTkLabel(header, text="📂 File Assistant", font=ctk.CTkFont(size=24, weight="bold"),
                      text_color=TEXT_PRIMARY).pack(side="left")
        ctk.CTkButton(header, text="+ Add Directory", font=ctk.CTkFont(size=13),
                       fg_color=ACCENT, hover_color=ACCENT_HOVER, height=32,
                       corner_radius=8, command=self._add_directory).pack(side="right")

        notice = ctk.CTkFrame(container, fg_color=BG_CARD, corner_radius=10)
        notice.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(notice,
                      text="🔒 Only directories you explicitly approve are accessible. File contents are never read — only metadata.",
                      font=ctk.CTkFont(size=12), text_color=TEXT_SECONDARY, wraplength=700).pack(padx=15, pady=10)

        self.dirs_frame = ctk.CTkFrame(container, fg_color=BG_SIDEBAR, corner_radius=12)
        self.dirs_frame.pack(fill="x", pady=(0, 10))

        search_frame = ctk.CTkFrame(container, fg_color="transparent")
        search_frame.pack(fill="x", pady=(0, 10))
        search_frame.grid_columnconfigure(0, weight=1)

        self.file_search = ctk.CTkEntry(search_frame, placeholder_text="Search indexed files...",
                                         fg_color=BG_INPUT, text_color=TEXT_PRIMARY,
                                         height=40, corner_radius=8)
        self.file_search.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ctk.CTkButton(search_frame, text="Search", fg_color=ACCENT, hover_color=ACCENT_HOVER,
                       height=40, corner_radius=8, command=self._search_files).grid(row=0, column=1)

        self.file_results = ctk.CTkScrollableFrame(container, fg_color=BG_SIDEBAR, corner_radius=12)
        self.file_results.pack(fill="both", expand=True)
        self._refresh_directories()

    def _add_directory(self):
        directory = filedialog.askdirectory(title="Select a directory to grant access")
        if directory:
            self.files.add_directory(directory)
            self.files.scan_directory(directory)
            self._refresh_directories()

    def _refresh_directories(self):
        if not hasattr(self, "dirs_frame"):
            return
        for w in self.dirs_frame.winfo_children():
            w.destroy()

        dirs = self.files.get_allowed_directories()
        if not dirs:
            ctk.CTkLabel(self.dirs_frame, text="No approved directories yet. Click '+ Add Directory' to get started.",
                          font=ctk.CTkFont(size=13), text_color=TEXT_SECONDARY).pack(pady=15)
            return

        ctk.CTkLabel(self.dirs_frame, text="Approved Directories:",
                      font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w", padx=15, pady=(10, 5))

        for d in dirs:
            row = ctk.CTkFrame(self.dirs_frame, fg_color="transparent")
            row.pack(fill="x", padx=15, pady=2)
            ctk.CTkLabel(row, text=f"📁 {d}", font=ctk.CTkFont(size=12),
                          text_color=TEXT_SECONDARY).pack(side="left")
            ctk.CTkButton(row, text="Scan", width=60, height=26, font=ctk.CTkFont(size=11),
                           fg_color=BG_CARD, hover_color=ACCENT, corner_radius=6,
                           command=lambda dir=d: self._scan_directory(dir)).pack(side="right", padx=3)
            ctk.CTkButton(row, text="Organize", width=70, height=26, font=ctk.CTkFont(size=11),
                           fg_color=BG_CARD, hover_color=ACCENT, corner_radius=6,
                           command=lambda dir=d: self._suggest_organization(dir)).pack(side="right", padx=3)

        ctk.CTkFrame(self.dirs_frame, fg_color="transparent", height=5).pack()

    def _scan_directory(self, directory: str):
        result = self.files.scan_directory(directory)
        if not hasattr(self, "file_results"):
            return
        for w in self.file_results.winfo_children():
            w.destroy()
        if "error" in result:
            ctk.CTkLabel(self.file_results, text=f"❌ {result['error']}",
                          text_color=ERROR).pack(pady=10)
            return
        ctk.CTkLabel(self.file_results,
                      text=f"Scanned {result['total_files']} files ({result['total_size_mb']} MB)",
                      font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_PRIMARY).pack(pady=(10, 5), anchor="w", padx=15)
        for ftype, count in result["by_type"].items():
            ctk.CTkLabel(self.file_results, text=f"  {ftype}: {count} files",
                          font=ctk.CTkFont(size=13), text_color=TEXT_SECONDARY).pack(anchor="w", padx=25)

    def _suggest_organization(self, directory: str):
        result = self.files.suggest_organization(directory)
        if not hasattr(self, "file_results"):
            return
        for w in self.file_results.winfo_children():
            w.destroy()
        if "error" in result:
            ctk.CTkLabel(self.file_results, text=f"❌ {result['error']}",
                          text_color=ERROR).pack(pady=10)
            return
        if not result["suggestions"]:
            ctk.CTkLabel(self.file_results, text="✨ This directory looks well organized!",
                          font=ctk.CTkFont(size=14), text_color=SUCCESS).pack(pady=20)
            return

        ctk.CTkLabel(self.file_results, text="Organization Suggestions:",
                      font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_PRIMARY).pack(pady=(10, 5), anchor="w", padx=15)

        for s in result["suggestions"]:
            card = ctk.CTkFrame(self.file_results, fg_color=BG_CARD, corner_radius=8)
            card.pack(fill="x", padx=10, pady=5)
            info = ctk.CTkFrame(card, fg_color="transparent")
            info.pack(fill="x", padx=12, pady=8, side="left", expand=True)
            ctk.CTkLabel(info, text=s["action"], font=ctk.CTkFont(size=13, weight="bold"),
                          text_color=TEXT_PRIMARY).pack(anchor="w")
            ctk.CTkLabel(info, text=s["reason"], font=ctk.CTkFont(size=12),
                          text_color=TEXT_SECONDARY).pack(anchor="w")
            category = s["action"].replace("Create '", "").replace("' folder", "")
            ctk.CTkButton(card, text="Apply", width=60, height=30, fg_color=SUCCESS,
                           hover_color="#00B389", corner_radius=6,
                           command=lambda d=directory, c=category: self._apply_organization(d, c)).pack(side="right", padx=12)

    def _apply_organization(self, directory: str, category: str):
        result = self.files.execute_organization(directory, category)
        if "error" not in result:
            self._scan_directory(directory)

    def _search_files(self):
        query = self.file_search.get().strip()
        if not query:
            return
        results = self.files.search(query)
        for w in self.file_results.winfo_children():
            w.destroy()
        if not results:
            ctk.CTkLabel(self.file_results, text=f"No files found matching '{query}'",
                          font=ctk.CTkFont(size=14), text_color=TEXT_SECONDARY).pack(pady=20)
            return
        ctk.CTkLabel(self.file_results, text=f"Found {len(results)} file(s):",
                      font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_PRIMARY).pack(pady=(10, 5), anchor="w", padx=15)
        for f in results[:50]:
            size = f.get("file_size", 0) / 1024
            ctk.CTkLabel(self.file_results,
                          text=f"📄 {f['file_name']}  ({size:.1f} KB)  —  {f['file_path']}",
                          font=ctk.CTkFont(size=12), text_color=TEXT_SECONDARY).pack(anchor="w", padx=25, pady=1)

    # ══════════════════════════════════════════════════════════════
    # AUDIT LOG PAGE
    # ══════════════════════════════════════════════════════════════

    def show_audit(self):
        self._clear_main()
        self._navigate_style("audit")

        container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)

        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", pady=(0, 15))
        ctk.CTkLabel(header, text="🔍 Transparency Log", font=ctk.CTkFont(size=24, weight="bold"),
                      text_color=TEXT_PRIMARY).pack(side="left")
        ctk.CTkButton(header, text="Clear Log", font=ctk.CTkFont(size=13),
                       fg_color=ERROR, hover_color="#E55555", height=32,
                       corner_radius=8, command=self._clear_audit).pack(side="right")
        ctk.CTkButton(header, text="Refresh", font=ctk.CTkFont(size=13),
                       fg_color=BG_CARD, hover_color=ACCENT, height=32,
                       corner_radius=8, command=self.show_audit).pack(side="right", padx=10)

        ctk.CTkLabel(container,
                      text="Every action the assistant takes is logged here. Full visibility into what's happening.",
                      font=ctk.CTkFont(size=12), text_color=TEXT_SECONDARY).pack(anchor="w", pady=(0, 10))

        log_frame = ctk.CTkScrollableFrame(container, fg_color=BG_SIDEBAR, corner_radius=12)
        log_frame.pack(fill="both", expand=True)

        entries = tlog.get_recent(200)
        if not entries:
            ctk.CTkLabel(log_frame, text="No actions logged yet.",
                          font=ctk.CTkFont(size=14), text_color=TEXT_SECONDARY).pack(pady=40)
            return

        action_colors = {
            "llm_query": "#6C5CE7", "file_scan": "#0984E3", "file_read": "#0984E3",
            "file_move": WARNING, "reminder_create": SUCCESS, "reminder_complete": SUCCESS,
            "reminder_delete": ERROR, "directory_access": WARNING,
            "tool_call": "#A29BFE", "error": ERROR,
        }

        for entry in entries:
            row = ctk.CTkFrame(log_frame, fg_color=BG_CARD, corner_radius=8)
            row.pack(fill="x", padx=8, pady=3)
            color = action_colors.get(entry.get("action_type", ""), TEXT_MUTED)
            ctk.CTkLabel(row, text=f" {entry.get('action_type', 'unknown')} ",
                          font=ctk.CTkFont(size=10, weight="bold"), text_color="white",
                          fg_color=color, corner_radius=4).pack(side="left", padx=(10, 8), pady=8)
            ctk.CTkLabel(row, text=entry.get("description", ""),
                          font=ctk.CTkFont(size=12), text_color=TEXT_PRIMARY).pack(side="left", padx=(0, 10))
            ctk.CTkLabel(row, text=entry.get("created_at", ""),
                          font=ctk.CTkFont(size=10), text_color=TEXT_MUTED).pack(side="right", padx=10)

    def _clear_audit(self):
        tlog.clear()
        self.show_audit()

    # ══════════════════════════════════════════════════════════════
    # CLEANUP
    # ══════════════════════════════════════════════════════════════

    def on_closing(self):
        self.reminders.stop_checking()
        self.destroy()


def main():
    app = LocalAssistantApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()


if __name__ == "__main__":
    main()
