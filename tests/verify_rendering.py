from playwright.sync_api import sync_playwright
import os

def verify_rendering():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        # Load the HTML file
        file_path = os.path.abspath("tests/verify_rendering.html")
        page.goto(f"file://{file_path}")

        # Take a screenshot
        screenshot_path = os.path.abspath("tests/verification.png")
        page.screenshot(path=screenshot_path)
        print(f"Screenshot saved to {screenshot_path}")

        browser.close()

if __name__ == "__main__":
    verify_rendering()
