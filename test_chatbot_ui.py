import sys
import traceback
from playwright.sync_api import sync_playwright

def run():
    print("[*] Automation Started!")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        print("[*] Navigating to the app...")
        page.goto("http://10.10.10.172:8080/")
        page.wait_for_timeout(2000)

        # Check if login is needed
        if page.locator("input[type='email']").is_visible() or page.get_by_role("textbox", name="Email").is_visible():
            print("[*] Logging in...")
            # Use reliable generic locators if possible
            page.locator("input[type='email']").fill("dharmik@yopmail.com")
            page.locator("input[type='password']").fill("Test@123")
            page.get_by_role("button", name="Sign in").click()
            print("[*] Waiting for dashboard...")
            page.wait_for_timeout(3000)
        else:
            print("[*] Already logged in! Skipping login steps.")

        print("[*] Typing message to Chatbot...")
        # Fallback locators for the chat input
        chat_input = page.get_by_placeholder("Message Kipi AI...")
        if not chat_input.is_visible():
            chat_input = page.locator("textarea").first

        chat_input.click()
        page.wait_for_timeout(1000)
        chat_input.fill("hi")
        page.wait_for_timeout(1000)
        
        print("[*] Pressing Enter...")
        chat_input.press("Enter")

        print("[*] Message Sent! Browser will close after 15 seconds...")
        page.wait_for_timeout(15000)

try:
    run()
except Exception as e:
    print(f"\n[!] ERROR DETECTED:\n{traceback.format_exc()}")
    with open("crash_log.txt", "w", encoding="utf-8") as f:
        f.write(traceback.format_exc())
    input("Press Enter to exit...")
