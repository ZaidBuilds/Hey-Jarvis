# 🤖 Jarvis - Your Personal Desktop Voice Assistant

Jarvis is a smart and customizable desktop assistant built using **Python**, **Eel**, **HTML/CSS**, and **JavaScript**. It helps you control your PC and mobile with simple **voice** or **typed commands**.

## ✨ Features

- 🎙️ Control via **Voice & Typing**
- 📞 Make Phone Calls via Mobile (Android)
- 📲 Pickup & Disconnect Calls
- 💻 Launch Desktop Applications (Cross-Platform support)
- 🌐 Open Your Favorite URLs
- 📔 Built-in Phone Book
- 🙋 Store and Use Your Personal Details
- 🤖 Chat Interaction (LLM integrated)
- 🎵 Play Videos/Songs on YouTube
- 🌤️ Check Weather Updates
- 📷 Face Authentication

## 🛠️ Tech Stack

- **Python** – Core logic
- **Eel** – Web-Python integration
- **HTML/CSS/JS** – Interactive frontend
- **SQLite** - Database

## ⚙️ Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/jarvis-python-assistant.git
cd jarvis-python-assistant
```

### 2. Install Dependencies

Ensure you have Python 3.8+ installed.

```bash
pip install -r requirements.txt
```

### 3. Setup Android Debug Bridge (ADB)

To control your Android device, you need to install ADB and enable USB Debugging on your phone.

- **Windows**: Download ADB platform tools and add to PATH.
- **Linux**: `sudo apt install adb`
- **macOS**: `brew install android-platform-tools`

Connect your device via USB first to authorize the connection. The assistant will try to switch to TCP/IP mode for wireless control.

### 4. Configuration

Create a `.env` file in the root directory (optional) or set environment variables:

```
ASSISTANT_NAME=Jarvis
LLM_KEY=your_gemini_api_key
```

### 5. Run

```bash
python run.py
```

## 📝 Usage

- The assistant will start with Face Authentication.
- Once authenticated, you can use voice commands like "Open YouTube", "Call Mom", "Play [Song Name] on YouTube".
- Use the hotword "Jarvis" or "Alexa" to wake it up.
