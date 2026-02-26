"""
notifier.py - Desktop notifications with sound.
Handles chime sounds and Windows toast notifications.
"""

import os
import sys
import threading

try:
    from plyer import notification as plyer_notify
except ImportError:
    plyer_notify = None


def _play_chime():
    """Play a notification chime sound on Windows."""
    try:
        if sys.platform == "win32":
            import winsound
            # Play the Windows default notification sound
            winsound.PlaySound("SystemAsterisk", winsound.SND_ALIAS | winsound.SND_ASYNC)
        else:
            # Fallback: terminal bell
            print("\a", end="", flush=True)
    except Exception:
        pass


def notify(title: str, message: str, play_sound: bool = True):
    """
    Send a desktop notification with optional chime.
    Runs in a thread to avoid blocking the UI.
    """
    def _do():
        if play_sound:
            _play_chime()

        if plyer_notify:
            try:
                plyer_notify.notify(
                    title=title,
                    message=message or " ",
                    app_name="Local Assistant",
                    timeout=8,
                )
            except Exception:
                pass

    thread = threading.Thread(target=_do, daemon=True)
    thread.start()


def notify_thinking_done(summary: str = ""):
    """Notify the user that the assistant has finished thinking."""
    notify(
        title="⚡ Local Assistant",
        message=summary[:200] if summary else "Response ready!",
        play_sound=True,
    )


def notify_reminder(title: str, description: str = ""):
    """Notify the user about a due reminder."""
    notify(
        title=f"🔔 Reminder: {title}",
        message=description or "This reminder is now due!",
        play_sound=True,
    )
