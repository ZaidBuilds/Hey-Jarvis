# 🛠️ JARVIS Capability Registry

This document tracks all currently implemented skills, plugins, and tools within the Jarvis ecosystem.

## 📋 Table of Contents
1. [Core System Controls](#core-system-controls)
2. [Built-in Plugins](#built-in-plugins)
3. [Smart Tools (Agentic)](#smart-tools-agentic)
4. [Agentic Browser (Experimental)](#agentic-browser-experimental)
5. [Roadmap (Future Skills)](#roadmap-future-skills)

---

## 💻 Core System Controls
Native Windows automation using `pyautogui`, `psutil`, and `ctypes`.

| Skill | Command Examples | Description |
| :--- | :--- | :--- |
| **Volume** | "Volume up", "Mute" | Controls system audio levels. |
| **Brightness** | "Make it brighter" | Controls screen backlight (Laptops). |
| **Screenshot** | "Take a screenshot" | Captures screen and saves to Desktop. |
| **Power** | "Shutdown", "Sleep" | Controls system power states. |
| **Battery** | "Battery status" | Reports percentage and charging state. |
| **Stats** | "System info" | Reports CPU, RAM, and Disk metrics. |
| **Windows** | "Minimize all" | Manages active and background windows. |

---

## 🔌 Built-in Plugins
Modular Python classes for high-level features.

- **Briefing**: Daily status reports (Weather + News).
- **Chrome**: Native shortcut controls for Google Chrome.
- **Music**: YouTube-based music playback and media keys.
- **WhatsApp**: Automated messaging via WhatsApp Web.
- **Clipboard**: Recalls last 10 copied text snippets.
- **Tasks**: Priority-based To-Do list with voice syncing.
- **Weather**: Real-time forecast via Open-Meteo.
- **News**: Top headlines from BBC/Google RSS.

---

## 🧠 Smart Tools (Agentic)
Advanced tools inspired by the Claude Code architecture (`MCP`).

| Tool | Action | Description |
| :--- | :--- | :--- |
| `smart_file_read` | Read File | Reads file contents with line numbers. |
| `smart_file_write` | Write File | Writes/Generates code to specific paths. |
| `smart_web_search` | Search | Live DuckDuckGo search (no tokens). |
| `smart_web_fetch` | Fetch | Scrapes and summarizes website text. |
| `smart_run_command` | Execute | Runs PowerShell/Bash commands safely. |
| `smart_build` | Architect | Multi-step agentic project builder. |
| `smart_grep` | Search Code | Regex-based search across directories. |

---

## 🌐 Browser Agent (Enhanced)
*Status: V1.0 Implemented*

| Skill | Description |
| :--- | :--- |
| **Deep Search** | Searches DuckDuckGo/Google and summarizes top results. |
| **Site Scraper** | Fetches clean text from any URL and summarizes Content. |
| **Smart Fetch** | AI identifies key information (prices, dates, names) from raw text. |
| **[WIP] Auto-Navigate** | Ability to click links and follow a thread across pages. |

---

## 🚀 Roadmap (Future Skills)
1. **📧 Workspace Agent**: Standardize IMAP/SMTP for reading/sending emails and Google/Office 365 API integration.
2. **👁️ Vision-to-Action**: Real-time Screen OCR. Jarvis can "see" what's on your screen and tell you where to click or what error is popping up.
3. **🌐 Playwright Browser**: Remote-controlled browser that can actually click buttons, fill forms, and solve captchas for you.
4. **🧠 Collective Knowledge**: Vector indexing of ALL your local documents (PDF, Docx, TXT) so Jarvis knows your entire workspace.
5. **⌨️ Global Hotkeys**: Call Jarvis from any app with a shortcut (e.g., Ctrl+Space).
6. **🚦 System Optimizer**: Auto-management of background processes and high-priority game/app modes.
