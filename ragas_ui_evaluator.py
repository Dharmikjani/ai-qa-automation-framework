import os
import sys
sys.stdout.reconfigure(encoding='utf-8')
import csv
import time
import traceback
import pandas as pd
from playwright.sync_api import sync_playwright

# Official Ragas Imports
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import answer_correctness
from ragas.run_config import RunConfig

# Langchain Imports
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import HuggingFaceEmbeddings
import asyncio
import re
import typing

# Ragas Imports
from ragas.llms import BaseRagasLLM
from ragas.llms.prompt import PromptValue
from ragas.llms import LangchainLLMWrapper

# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------
from dotenv import load_dotenv
load_dotenv()

GROQ_API_KEY_1 = os.getenv("GROQ_API_KEY_1")
GROQ_API_KEY_2 = os.getenv("GROQ_API_KEY_2")
OPENAI_API_KEY_1 = os.getenv("OPENAI_API_KEY_1")
OPENAI_API_KEY_2 = os.getenv("OPENAI_API_KEY_2")
GEMINI_API_KEY_1 = os.getenv("GEMINI_API_KEY_1")
GEMINI_API_KEY_2 = os.getenv("GEMINI_API_KEY_2")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(SCRIPT_DIR, "ragas_test_dataset.csv")
OUTPUT_FILE = os.path.join(SCRIPT_DIR, "final_evaluation_results.csv")
TEMP_EXTRACT_FILE = os.path.join(SCRIPT_DIR, "temp_extracted_answers.csv")

# ---------------------------------------------------------
# STATEFUL RAGAS LLM WRAPPER
# ---------------------------------------------------------
class StatefulRagasLLMWrapper(BaseRagasLLM):
    def __init__(self, llm_list, delay=12):
        self.llm_list = [LangchainLLMWrapper(llm) for llm in llm_list]
        self.current_index = 0
        self.delay = delay

    def _handle_error(self, e: Exception):
        err = str(e).lower()
        if "429" in err or "rate limit" in err or "quota" in err or "exhaust" in err or "credit" in err:
            print(f"\n[!] LLM {self.current_index} failed permanently ({e}). Switching to LLM {self.current_index + 1}.")
            self.current_index += 1
        else:
            raise e

    def generate_text(self, *args, **kwargs) -> typing.Any:
        import time
        # Strip Ragas specific kwargs that cause crashes with certain Langchain models (Gemini)
        kwargs.pop("temperature", None)
        kwargs.pop("stop_sequences", None)
        kwargs.pop("stop", None)
        
        while self.current_index < len(self.llm_list):
            try:
                time.sleep(self.delay) # Rate limit cooling
                return self.llm_list[self.current_index].generate_text(*args, **kwargs)
            except Exception as e:
                self._handle_error(e)
        raise Exception("All APIs exhausted.")
        
    async def agenerate_text(self, *args, **kwargs) -> typing.Any:
        import asyncio
        # Strip Ragas specific kwargs that cause crashes with certain Langchain models (Gemini)
        kwargs.pop("temperature", None)
        kwargs.pop("stop_sequences", None)
        kwargs.pop("stop", None)
        
        while self.current_index < len(self.llm_list):
            try:
                await asyncio.sleep(self.delay) # Rate limit cooling
                return await self.llm_list[self.current_index].agenerate_text(*args, **kwargs)
            except Exception as e:
                self._handle_error(e)
        raise Exception("All APIs exhausted.")

def evaluate_with_official_ragas(questions, answers, ground_truths):
    """Uses Official Ragas library to evaluate Answer Correctness."""
    print("\n[*] Initializing Official RAGAS Engine...")
    
    try:
        # Initialize Langchain Models for Fallback Chain
        groq_2 = ChatGroq(model="openai/gpt-oss-20b", groq_api_key=GROQ_API_KEY_2)
        groq_1 = ChatGroq(model="openai/gpt-oss-20b", groq_api_key=GROQ_API_KEY_1)
        gemini_1 = ChatGoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=GEMINI_API_KEY_1)
        gemini_2 = ChatGoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=GEMINI_API_KEY_2)
        openai_1 = ChatOpenAI(model="gpt-4o-mini", api_key=OPENAI_API_KEY_1)
        openai_2 = ChatOpenAI(model="gpt-4o-mini", api_key=OPENAI_API_KEY_2)
        
        # Statefully wrapped LLMs chain
        llms = [groq_2, groq_1, gemini_1, gemini_2, openai_1, openai_2]
        ragas_llm = StatefulRagasLLMWrapper(llms, delay=15)
        
        embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        
        # max_workers=1 to avoid hitting parallel rate limits
        config = RunConfig(max_workers=1, max_retries=1, timeout=60)
        
        # Build HuggingFace Dataset
        data = {
            "question": questions,
            "answer": answers,
            "ground_truth": ground_truths
        }
        dataset = Dataset.from_dict(data)
        
        print(f"[*] Starting RAGAS Evaluation on {len(questions)} items (Batch Processing)...")
        # Run Ragas Evaluation
        result = evaluate(
            dataset,
            metrics=[answer_correctness],
            llm=ragas_llm,
            embeddings=embeddings,
            run_config=config
        )
        
        return result.to_pandas()
    except Exception as e:
        print(f"RAGAS EVALUATION ERROR: {str(e)}")
        return None

def run_end_to_end():
    # 1. Read the Dataset
    print("[*] Reading Questions from CSV...")
    dataset = []
    with open(CSV_FILE, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            dataset.append(row)
    
    test_subset = dataset
    print(f"[*] Found {len(dataset)} questions in the dataset.")

    extracted_answers = []
    questions_list = []
    ground_truths_list = []

    # Phase Separation: Check if extraction was already completed
    if os.path.exists(TEMP_EXTRACT_FILE):
        print(f"[*] Found existing {TEMP_EXTRACT_FILE}. Loading cached answers to skip UI Extraction...")
        with open(TEMP_EXTRACT_FILE, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                questions_list.append(row['question'])
                ground_truths_list.append(row['ground_truth'])
                extracted_answers.append(row['extracted_answer'])
        
        if len(questions_list) == len(test_subset):
            print(f"[*] Loaded all {len(questions_list)} extracted answers successfully. Skipping Playwright!")
            do_extraction = False
        else:
            print("[!] Cached answers count mismatch. Proceeding with UI Extraction.")
            do_extraction = True
            questions_list = []
            ground_truths_list = []
            extracted_answers = []
    else:
        do_extraction = True

    # 2. Launch UI Automation (only if not loaded from cache)
    if do_extraction:
        with sync_playwright() as p:
            print("[*] Launching Browser...")
            browser = p.chromium.launch(headless=False)
            context = browser.new_context()
            page = context.new_page()

            print("[*] Navigating to the App...")
            try:
                page.goto("http://10.10.10.172:8080/", timeout=60000)
                page.wait_for_timeout(2000)

                # Login if needed
                if page.locator("input[type='email']").is_visible() or page.get_by_role("textbox", name="Email").is_visible():
                    print("[*] Logging in...")
                    page.locator("input[type='email']").fill("dharmik@yopmail.com")
                    page.locator("input[type='password']").fill("Test@123")
                    page.get_by_role("button", name="Sign in").click()
                    page.wait_for_timeout(3000)
            except Exception as e:
                print(f"[!] Critical Error during App Load/Login: {e}")
                return

            # Initialize temporary CSV file for Checkpointing (Robustness Fix 2)
            with open(TEMP_EXTRACT_FILE, "w", newline="", encoding="utf-8") as tf:
                writer = csv.writer(tf)
                writer.writerow(["question", "ground_truth", "extracted_answer"])

            # 3. Loop through questions to collect answers
            for idx, data in enumerate(test_subset):
                q = data['question']
                gt = data['ground_truth']
                bot_answer = ""
                
                print(f"\n--- [Question {idx+1}/{len(test_subset)}] ---")
                print(f"  Q: {q}")
                
                try:
                    # Find input box
                    chat_input = page.get_by_placeholder("Message Kipi AI...")
                    if not chat_input.is_visible():
                        chat_input = page.locator("textarea").first
                    
                    # Robustness Fix: Wait for a NEW bot message container to appear
                    initial_count = page.locator(".rounded-tl-none").count()
                    
                    chat_input.fill(q)
                    page.wait_for_timeout(500)
                    chat_input.press("Enter")
                    
                    print("  [wait] Bot is typing. Monitoring response stream dynamically...")
                    
                    # Wait up to 30 seconds for the new bot message bubble to be added to the DOM
                    # Use polling instead of evaluate for maximum compatibility
                    for _ in range(30):
                        if page.locator(".rounded-tl-none").count() > initial_count:
                            break
                        page.wait_for_timeout(1000)
                    else:
                        raise Exception("Timeout 30000ms exceeded while waiting for new bot message")
                    
                    container = page.locator(".rounded-tl-none").last
                    
                    last_text_length = 0
                    no_change_count = 0
                    
                    # Poll every 2 seconds. If length hasn't changed for 3 consecutive polls (6 seconds), assume it's done.
                    max_polls = 30 # Maximum 60 seconds total wait
                    for _ in range(max_polls):
                        page.wait_for_timeout(2000)
                        current_text = container.inner_text()
                        
                        if len(current_text) == last_text_length and len(current_text) > 0:
                            no_change_count += 1
                            if no_change_count >= 3:
                                break # Stream finished
                        else:
                            no_change_count = 0
                            
                        last_text_length = len(current_text)
                    
                    # Final Extraction
                    bot_answer = container.inner_text()
                    
                    # Regex Cleanup: Remove useless tokens to reduce prompt length
                    bot_answer = re.sub(r'GPT OSS 20B\s*·\s*[\d,]+\s*tokens?', '', bot_answer, flags=re.IGNORECASE)
                    bot_answer = bot_answer.replace('Formatting inline citations and compressing context...', '')
                    bot_answer = bot_answer.replace('Retrieving context (Dense + Sparse + Metadata RRF)...', '')
                    bot_answer = bot_answer.replace('Thinking...', '')
                    bot_answer = bot_answer.replace('Retry Generation', '')
                    
                    if "SOURCES" in bot_answer:
                        bot_answer = bot_answer.split("SOURCES")[0].strip()
                        
                    bot_answer = bot_answer.strip()
                        
                except Exception as e:
                    bot_answer = f"UI EXTRACTION ERROR: {str(e)}"
                    print(f"  [!] Extraction failed for this question: {e}")
                
                preview = bot_answer[:100].replace('\n', ' ') + '...' if len(bot_answer) > 100 else bot_answer
                print(f"  [] Extracted Answer: {preview}")
                
                questions_list.append(q)
                ground_truths_list.append(gt)
                extracted_answers.append(bot_answer)
                
                # Checkpoint saving
                with open(TEMP_EXTRACT_FILE, "a", newline="", encoding="utf-8") as tf:
                    writer = csv.writer(tf)
                    writer.writerow([q, gt, bot_answer])
                
                page.wait_for_timeout(1000)
                
            print("\n[*] All UI extractions finished. Closing browser.")
            page.wait_for_timeout(1000)

    # 4. Score using Official RAGAS Batch Evaluation
    print("\n[*] Starting Batch Evaluation (Rate Limit Protected)...")
    results_df = evaluate_with_official_ragas(questions_list, extracted_answers, ground_truths_list)
    
    if results_df is not None:
        # 5. Save Results to CSV
        print(f"[*] Saving scores to {OUTPUT_FILE}...")
        results_df.to_csv(OUTPUT_FILE, index=False)
        print("[+] Done! Check the CSV for the real decimal scores.")
        
        # Cleanup temporary file
        if os.path.exists(TEMP_EXTRACT_FILE):
            os.remove(TEMP_EXTRACT_FILE)
    else:
        print("[-] Evaluation failed. UI Answers are safely saved in temp_extracted_answers.csv")

if __name__ == "__main__":
    try:
        run_end_to_end()
    except Exception as e:
        print(f"\n[!] CRASH DETECTED:\n{traceback.format_exc()}")
        input("Press Enter to exit...")
