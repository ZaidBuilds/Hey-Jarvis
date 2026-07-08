# CONCEPTS TO LEARN

This project is a masterclass in modern system architecture. To master it, you need to understand these core Computer Science concepts.

---

## 1. Object-Oriented Programming (OOP) & Inheritance
*   **The Concept**: Creating "Blueprints" (Classes) for objects. Inheritance allows a "Child" class to take all the properties of a "Parent" class.
*   **In Jarvis**: Every skill (like `WorkspacePlugin`) inherits from a base class `JarvisPlugin`. This ensures every skill has a name, keywords, and an `execute()` method.
*   **Tiny Example**:
    ```python
    class Tool:
        def run(self): print("Working...")

    class Hammer(Tool):  # Child inherits from Parent
        def swing(self): print("Whack!")

    h = Hammer()
    h.run()    # Inherited behavior
    h.swing()  # Specific behavior
    ```
*   **Real Engineering Importance**: It allows you to build modular, plug-and-play systems where you can add new features without changing the core code.
*   **Go Deeper**: "Python Class Inheritance" or "SOLID principles in Python."

## 2. Multi-threading
*   **The Concept**: Running multiple parts of a program at the same time. While one part is "waiting" for you to speak, another part is keeping the UI alive.
*   **In Jarvis**: We use `threading.Thread` to launch the background wake-word listener so the main dashboard window doesn't freeze and stop responding.
*   **Tiny Example**:
    ```python
    import threading
    import time

    def listen():
        while True:
            print("Listening...")
            time.sleep(2)

    # Runs in the background
    t = threading.Thread(target=listen, daemon=True)
    t.start()
    print("Main program still running!")
    ```
*   **Real Engineering Importance**: Essential for any app that has a User Interface (UI), as you never want long-running tasks (like AI processing) to lock the screen.
*   **Go Deeper**: "Python Threading vs Multiprocessing" or "Global Interpreter Lock (GIL)."

## 3. Decoraters (`@`)
*   **The Concept**: A way to wrap a function to change its behavior or "register" it somewhere else without modifying its code.
*   **In Jarvis**: We use `@eel.expose` to tell the `Eel` library, "Hey, this Python function should be visible and callable by the Javascript in the browser!"
*   **Tiny Example**:
    ```python
    def notify(func):
        def wrapper():
            print("Starting task...")
            func()
            print("Finished!")
        return wrapper

    @notify
    def do_work():
        print("I am working.")

    do_work()
    ```
*   **Real Engineering Importance**: Used heavily in web frameworks (Flask/Django) and logging systems to add functionality to many functions at once.
*   **Go Deeper**: "Python Decorators explained" or "Functional Programming in Python."

## 4. Regular Expressions (Regex)
*   **The Concept**: A "Search Pattern" used for matching and extracting information from text.
*   **In Jarvis**: Used in `command.py` to find numbers inside a sentence (e.g., extracting "50" from "Set volume to 50 percent").
*   **Tiny Example**:
    ```python
    import re
    text = "increase volume by 20"
    number = re.search(r'(\d+)', text).group(1)
    print(number) # Outputs: 20
    ```
*   **Real Engineering Importance**: Crucial for data validation, logs analysis, and building any system that needs to "parse" human-written text.
*   **Go Deeper**: "Regex101.com" or "Python package 're' tutorial."

## 5. LLM Prompting & JSON Orchestration
*   **The Concept**: Using natural language as a "Programming Language" for AI and forcing that AI to return data in a machine-readable format (JSON).
*   **In Jarvis**: The `INTENT_PROMPT` instructs Gemma 4 to ONLY output JSON. This turns an unstable AI into a reliable piece of software.
*   **Tiny Example**:
    ```python
    prompt = "Tell me the weather in JSON format. Only JSON."
    # AI returns: {"location": "London", "temp": "15C"}
    # Python can then use: data['temp']
    ```
*   **Real Engineering Importance**: This is the foundation of "Agentic Workflows"—building autonomous AI systems that can actually use tools.
*   **Go Deeper**: "Chain of Thought prompting" or "LLM Output Parsing."

## 6. Local IPC (Inter-Process Communication)
*   **The Concept**: How two different programs or languages (like Python and Javascript) talk to each other while running on the same computer.
*   **In Jarvis**: `Eel` uses WebSockets as a hidden tunnel to send data between the Python logic and the HTML/JS dashboard.
*   **Tiny Example**:
    ```javascript
    // JS calls Python
    eel.python_function("hello");

    // Python calls JS
    eel.js_function("hi");
    ```
*   **Real Engineering Importance**: Necessary for building cross-platform desktop apps that need the performance of a backend language and the beauty of a web frontend.
*   **Go Deeper**: "WebSockets simplified" or "Standard Streams IPC."

---

## CONCEPT RANKING (What to learn first)

| Priority | Concept | Difficulty | Why? |
| :--- | :--- | :--- | :--- |
| **1** | **OOP / Inheritance** | Beginner | You won't understand how Jarvis adds new features without this. |
| **2** | **Decorators** | Intermediate | Needed to understand how the bridge between Python and the UI works. |
| **3** | **LLM & JSON** | Beginner | This is the "Magic" that makes the app smart. |
| **4** | **Multi-threading** | Advanced | Critical for performance, but can be confusing for a pure beginner. |
| **5** | **Regex** | Intermediate | Useful for "cleaning up" user input before the AI sees it. |

---

## LEVEL BREAKDOWN

### 🟢 Beginner
*   **OOP (Classes/Methods)**: Basics of organizing code.
*   **LLM Basics**: How to talk to an AI via API.
*   **File I/O**: How Jarvis reads/writes logs and database files.

### 🟡 Intermediate
*   **Decorators**: Understanding "wrappers" and function registration.
*   **Regex**: Mastering patterns and string manipulation.
*   **SQL Logic**: Basic queries used in `db.py`.

### 🔴 Advanced
*   **Multi-threading**: Handling deadlocks and background cycles.
*   **Computer Vision (OpenCV)**: Understanding how images are converted to arrays for face recognition.
*   **Streaming Responses**: Managing real-time data flow from an AI.

---

## RECOMMENDED READING
1.  **OOP**: [Real Python's Guide to OOP](https://realpython.com/python3-object-oriented-programming/)
2.  **Threading**: [Python Threading Documentation](https://docs.python.org/3/library/threading.html)
3.  **AI Orchestration**: [Prompt Engineering Guide](https://www.promptingguide.ai/)
4.  **Eel / Web-UI**: [Eel Official Repo](https://github.com/python-eel/Eel)
5.  **Regex**: Practice at [Regex101.com](https://regex101.com/)
