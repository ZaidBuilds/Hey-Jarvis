import os
import sys
import json

# Add src to path
sys.path.append(os.path.abspath("src"))

def clear():
    os.system('cls' if os.name == 'nt' else 'clear')

def safe_print(text):
    """Print without crashing on emoji encoding issues."""
    try:
        print(text.encode('ascii', 'ignore').decode('ascii'))
    except:
        print("[Content hidden due to encoding issues]")

def test_system():
    print("\n--- [1] Testing System Control ---")
    from jarvis.tools import system_control as sc
    
    print("Choose a system check:")
    print("1. Time & Date")
    print("2. Battery Status")
    print("3. System Stats (CPU/RAM)")
    print("4. Screenshot (Take one now)")
    print("b. Back")
    
    choice = input("\nChoice: ").strip().lower()
    if choice == '1':
        safe_print(f"Time: {sc.current_time()}")
        safe_print(f"Date: {sc.current_date()}")
    elif choice == '2':
        safe_print(f"Battery: {sc.battery_status()}")
    elif choice == '3':
        safe_print(f"Stats: {sc.system_info()}")
    elif choice == '4':
        safe_print(f"Result: {sc.take_screenshot()}")
    
    input("\nPress Enter to continue...")

def test_plugins():
    print("\n--- [2] Testing Plugin Registry ---")
    from jarvis.plugins.registry import list_plugins, initialize_plugins, execute_plugin
    initialize_plugins()
    
    plugins = list_plugins()
    print(f"Found {len(plugins)} registered plugins:")
    for i, p in enumerate(plugins, 1):
        print(f"{i}. {p['name']}")
    
    choice = input("\nEnter plugin number to test (or 'q' to quit): ").strip()
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(plugins):
            plugin = plugins[idx]
            query = input(f"Enter test query for '{plugin['name']}': ").strip()
            if not query:
                # Default keyword trigger
                query = plugin['keywords'][0] if plugin['keywords'] else "test"
            
            print(f"\nExecuting: '{query}'...")
            result = execute_plugin(query)
            safe_print(f"Result Handled: {result.handled}")
            safe_print(f"Response: {result.response}")
    
    input("\nPress Enter to continue...")

def test_smart():
    print("\n--- [3] Testing Smart Tools ---")
    from jarvis.tools import smart_tools as st
    
    print("Select a smart tool to test:")
    print("1. Web Search (DuckDuckGo)")
    print("2. Web Fetch (Scrape URL)")
    print("3. To-Do List")
    print("4. Run Command (Safe Shell)")
    print("b. Back")
    
    choice = input("\nChoice: ").strip()
    if choice == '1':
        q = input("What do you want to search for? ").strip()
        safe_print(st.smart_web_search(q))
    elif choice == '2':
        url = input("Enter URL to fetch: ").strip()
        safe_print(st.smart_web_fetch(url))
    elif choice == '3':
        print("a. Add Task")
        print("l. List Tasks")
        sub = input("Sub-choice: ").strip().lower()
        if sub == 'a':
            task = input("Task description: ").strip()
            safe_print(st.smart_todo('add', task))
        else:
            safe_print(st.smart_todo('list'))
    elif choice == '4':
        cmd = input("Enter command to run: ").strip()
        safe_print(st.smart_run_command(cmd))

    input("\nPress Enter to continue...")

def main():
    while True:
        clear()
        print("========================================")
        print("    JARVIS INTERACTIVE TEST SUITE       ")
        print("========================================")
        print("1. System Control Tools")
        print("2. Built-in Plugins")
        print("3. Smart Tools (Agentic)")
        print("q. Exit")
        
        choice = input("\nMain Choice: ").strip().lower()
        
        if choice == '1':
            test_system()
        elif choice == '2':
            test_plugins()
        elif choice == '3':
            test_smart()
        elif choice == 'q':
            break
        else:
            print("Invalid choice.")
            time.sleep(1)

if __name__ == "__main__":
    import time
    main()
