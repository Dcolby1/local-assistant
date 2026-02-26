# ⚡ Local Desktop Assistant

A privacy-focused, fully offline desktop assistant powered by a local LLM. Everything runs on your machine — no data ever leaves.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Platform-Windows-blue)

## 🔒 Privacy Principles

- **100% Local**: All AI inference runs on your machine via Ollama
- **No Network Calls**: Zero telemetry, zero cloud dependencies
- **Explicit Consent**: File access requires you to approve each directory
- **Full Transparency**: Every action is logged in the audit trail you can review
- **Your Data, Your Control**: All data stored in a local SQLite database you can inspect or delete

## ✨ Features

### 💬 AI Chat
- Natural language conversation with a local LLM (Llama 3.1 8B)
- Context-aware with conversation history
- Tool-calling capability for reminders and file management

### 🔔 Reminders & Notifications
- Create reminders via chat ("remind me to submit homework at 5pm")
- Or use the dedicated Reminders panel
- Desktop notifications when reminders are due
- Complete, delete, and manage from the UI

### 📂 File Assistant
- Scan directories you approve (only metadata — never file contents)
- Search indexed files by name
- Get organization suggestions (group by file type)
- One-click file organization into categorized folders

### 🔍 Transparency Log
- Every LLM query, file scan, reminder action, and tool call is logged
- Color-coded by action type
- Timestamps for full accountability
- User can clear the log at any time

## 🚀 Quick Start

### Prerequisites

1. **Python 3.10+** — [Download](https://www.python.org/downloads/)
2. **Ollama** — [Download](https://ollama.com/download)

### Setup (5 minutes)

```bash
# 1. Clone or download this project
cd local-assistant

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Start Ollama (open a separate terminal)
ollama serve

# 4. Pull the LLM model (~4.7 GB download, one-time)
ollama pull llama3.1:8b

# 5. Run the assistant!
python main.py
```

### First Launch

1. The app opens with a sleek dark-themed interface
2. The status indicator in the sidebar shows if Ollama is connected
3. Start chatting! Try:
   - "Remind me to study for finals tomorrow at 3pm"
   - "What files are in my Downloads folder?" (you'll need to approve the directory first)
   - "Help me organize my Desktop"

## 🏗 Architecture

```
local-assistant/
├── main.py                    # Entry point
├── config.yaml                # User configuration
├── requirements.txt           # Python dependencies
├── backend/
│   ├── database.py            # SQLite storage (conversations, reminders, files, audit log)
│   ├── llm_engine.py          # Ollama LLM interface with tool-calling support
│   ├── reminder_manager.py    # Reminder CRUD + desktop notifications
│   ├── file_assistant.py      # File scanning, search, and organization
│   ├── tool_router.py         # Routes LLM tool calls to backend modules
│   └── transparency.py        # Audit logging for all actions
├── frontend/
│   └── app.py                 # CustomTkinter UI (sidebar nav, chat, reminders, files, audit)
└── data/
    └── assistant.db           # Local SQLite database (created on first run)
```

## 🛠 Tech Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| LLM | Ollama + Llama 3.1 8B | Local inference, good tool-use, fits in 8GB RAM |
| UI | CustomTkinter | Modern native look, pure Python, fast to develop |
| Database | SQLite | Zero-config, file-based, easy to inspect/delete |
| Notifications | Plyer | Cross-platform desktop notifications |

## 🔧 Configuration

Edit `config.yaml` to customize:

```yaml
llm:
  model: "llama3.1:8b"     # Change model (try mistral, phi3, etc.)
  temperature: 0.7           # Creativity (0.0 = focused, 1.0 = creative)

privacy:
  allowed_directories: []    # Pre-approve directories here
  enable_audit_log: true     # Toggle transparency logging

ui:
  theme: "dark"              # dark or light
  accent_color: "#6C5CE7"   # UI accent color
```

## 📋 Development Roadmap

### MVP (Week 1) ✅
- [x] Local LLM chat with Ollama
- [x] Reminder system with notifications
- [x] File scanning and organization
- [x] Transparency/audit log
- [x] Modern CustomTkinter UI

### Future Enhancements
- [ ] Calendar view for reminders
- [ ] Recurring reminders (daily, weekly)
- [ ] File content search (opt-in, using local embeddings)
- [ ] Drag-and-drop file organization
- [ ] System tray integration
- [ ] Voice input support
- [ ] Plugin system for extensibility
- [ ] Export/import settings and data

## 🤝 Contributing

This is a class project, but suggestions are welcome! Feel free to:
1. Open an issue for bugs or feature requests
2. Submit a pull request

## 📄 License

MIT License — use it however you like.
