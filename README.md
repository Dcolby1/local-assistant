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
- Desktop notification + chime when response is ready

### 🔔 Reminders & Notifications
- Create reminders via chat or the dedicated Reminders panel
- Dropdown date/time picker (month, day, year, hour, minute)
- Desktop notifications with chime sound when reminders are due

### 📅 Calendar
- Visual month-view calendar
- Days with reminders highlighted in green
- Click any day to see its reminders
- Navigate between months

### 📂 File Assistant
- Scan directories you approve (only metadata — never file contents)
- Search indexed files by name
- Get organization suggestions (group by file type)
- One-click file organization into categorized folders

### 🎭 Personality
- Customize the assistant's name, greeting, tone, and traits
- Quick presets: Professional, Friendly, Sarcastic, Minimal
- Add custom instructions that persist across sessions
- Settings saved locally in `data/personality.json`

### 🔍 Transparency Log
- Every LLM query, file scan, reminder action, and tool call is logged
- Color-coded by action type with timestamps
- User can clear the log at any time

## 🚀 Quick Start

### One-Click Install (Recommended)

1. Download or clone this repository
2. **Double-click `install.bat`**

That's it! The installer automatically:
- Installs **Python 3.12** if you don't have it
- Installs **Ollama** if you don't have it
- Installs all Python libraries
- Downloads the AI model (~4.7 GB, one-time)

After setup, **double-click `run.bat`** to start the assistant.

### Manual Setup

If you prefer to install things yourself:

```bash
# 1. Install Python 3.10+ from https://www.python.org/downloads/
#    (check "Add Python to PATH" during installation)

# 2. Install Ollama from https://ollama.com/download

# 3. Install dependencies
cd local-assistant
pip install -r requirements.txt

# 4. Pull the AI model
ollama pull llama3.1:8b

# 5. Run
python main.py
```

### Building a Standalone .exe

```bash
python build.py
```

This creates `LocalAssistant.exe` in the project folder. Double-click to run.
Note: Ollama still needs to be installed and running separately.

## 🏗 Architecture

```
local-assistant/
├── main.py                    # Entry point
├── install.bat                # One-click installer launcher
├── setup.ps1                  # PowerShell setup (auto-installs Python + Ollama)
├── run.bat                    # Quick launcher
├── build.py                   # Builds .exe with PyInstaller
├── config.yaml                # User configuration
├── requirements.txt           # Python dependencies
├── backend/
│   ├── database.py            # SQLite storage
│   ├── llm_engine.py          # Ollama LLM interface with tool-calling
│   ├── personality.py         # Personality customization + persistence
│   ├── reminder_manager.py    # Reminder CRUD + due checking
│   ├── file_assistant.py      # File scanning, search, and organization
│   ├── tool_router.py         # Routes LLM tool calls to backend modules
│   ├── transparency.py        # Audit logging for all actions
│   └── notifier.py            # Desktop notifications + chime sounds
├── frontend/
│   └── app.py                 # CustomTkinter UI
└── data/                      # Local database + settings (created on first run)
```

## 🛠 Tech Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| LLM | Ollama + Llama 3.1 8B | Local inference, good tool-use, fits in 8GB RAM |
| UI | CustomTkinter | Modern native look, pure Python, fast to develop |
| Database | SQLite | Zero-config, file-based, easy to inspect/delete |
| Notifications | Plyer + winsound | Cross-platform desktop notifications with chime |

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

### MVP ✅
- [x] Local LLM chat with Ollama
- [x] Reminder system with dropdown pickers and notifications
- [x] Calendar view with reminder highlighting
- [x] File scanning and organization
- [x] Personality customization
- [x] Transparency/audit log
- [x] Modern CustomTkinter UI
- [x] Desktop notifications with chime sounds
- [x] One-click installer (Python + Ollama)
- [x] Standalone .exe build

### Future Enhancements
- [ ] Recurring reminders (daily, weekly)
- [ ] File content search (opt-in, using local embeddings)
- [ ] Drag-and-drop file organization
- [ ] System tray integration
- [ ] Voice input support
- [ ] Plugin system for extensibility

## 🤝 Contributing

Suggestions and pull requests are welcome!

## 📄 License

MIT License — use it however you like.
