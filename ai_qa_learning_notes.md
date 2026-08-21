# AI QA Engineer - Learning Notes

> [!NOTE]
> Yeh notes AI QA ki field mein enter karne aur top companies (jaise E2M Solutions) ke interviews clear karne ke liye banaye gaye hain.

## 1. AI QA ke Important Tools

### Core AI Evaluation
*   **DeepEval & RAGAS:** AI ke jawab ko score karne wale tools. Yeh check karte hain ki AI jhooth (hallucinate) toh nahi bol raha, aur kya usne context ke hisaab se sahi reference (citation) diya hai.
*   **Promptfoo:** Prompt regression testing ke liye. Naya instruction add karne par purane prompts break na hon, yeh ensure karta hai.

### AI Observability (Monitoring)
*   **LangSmith / Langfuse:** AI ke backend ka "X-Ray". Yeh batata hai ki AI ne step-by-step kya socha, kitna time lagaya, aur kitne tokens (paise) kharch kiye.

### Data Storage & Backend
*   **Pinecone / ChromaDB (Vector Databases):** AI data ko words mein nahi, numbers (vectors) mein samajhta hai. Yeh databases in numbers ko store aur search karte hain.
*   **Postman:** AI APIs (frontend se backend ka connection) ko test karne ke liye.

### UI Automation
*   **Playwright / Cypress:** Website aur AI dashboards ke UI ko automatically test karne ke liye (login karna, chat enter karna, response ka wait karna).

---

## 2. E2M Solutions: Job Requirements & Focus Areas

E2M ek white-label agency hai jo RAG pipelines, AI CRMs, aur Agentic Workflows banati hai. Unhe ek QA se in cheezon ki ummeed hoti hai:

> [!IMPORTANT]
> **Adversarial Testing (Red Teaming):** AI ko hack karne ki koshish karna (Jailbreaking, Prompt Injection) taki system ki security test ho sake.

*   **Experience:** 2-5 years (Agile aur Automation background).
*   **RAG Testing:** Retrieval accuracy check karna. (Kya AI sahi pdf ya database se data la raha hai?)
*   **Agentic Workflows:** MCP (Model Context Protocol) aur n8n par bane agents ko test karna. Ensure karna ki Agent infinite "loop" mein na phase aur sahi tool (jaise internet search ya calculator) use kare.
*   **Output Quality:** Factual accuracy, tone, aur 'Refusal Behavior' (galat sawalon ko mana karne ki kshamta) ko validate karna.
*   **Golden Datasets:** Regression testing ke liye hazaron perfect sawal-jawab ka ek reference database (golden dataset) banana aur maintain karna.

---

## 3. Tools ki Cost & Availability (Free vs Paid)

Zyadatar AI testing tools Open-Source (free) ya Freemium model par chalte hain, isliye seekhne ke liye aapko paise kharch karne ki zarurat nahi hai.

### 100% Free (Open-Source)
*   **Python:** Programming language (Completely Free).
*   **Playwright & Cypress:** UI Testing frameworks (Completely Free).
*   **ChromaDB:** Local vector database (Completely Free).
*   **Promptfoo, DeepEval, RAGAS:** Inke Python libraries aur local versions bilkul free hain.

### Freemium (Learning ke liye Free)
*   **Postman:** Basic API testing ke liye lifetime free.
*   **Pinecone (Vector DB):** Account banane par 1 project (Index) free milta hai.
*   **LangSmith / Langfuse:** Tracing ke liye har mahine free credits milte hain jo practice ke liye kafi hain.

*(Note: ChatGPT ya Claude API models ko test karne ke liye unki API keys chahiye hoti hain, jisme practice ke dauran lagbhag ₹100-₹200 lag sakte hain, par tool khud free hain).*

---

## 4. AI QA Learning Roadmap (Kahan se shuru karein?)

Agar aap E2M ya kisi top startup ke liye prepare kar rahe hain, toh is order mein padhai karein:

1.  **Step 1 - Foundation (Neev):** Python basics aur GitHub seekhein.
2.  **Step 2 - Traditional Automation:** Postman se API testing aur Playwright se UI testing seekhein.
3.  **Step 3 - AI Concepts:** LLMs, Prompts, Tokens, aur RAG (Vector DBs) ki working ko deeply samjhein.
4.  **Step 4 - AI Automation (The Money Skills):** DeepEval ya RAGAS use karke Python mein apne pehle test scripts likhein.
5.  **Step 5 - AI Security (Red Teaming):** Prompt Injection aur Jailbreaking ki techniques ko study karein.


## Phase 4: CI/CD Pipeline & Load Testing (Future Learning)
- **CI/CD with GitHub Actions:** Running Ragas & Playwright tests automatically in the cloud on every developer push.
- **Load Testing with Locust:** Stress-testing the chatbot API with 100+ concurrent fake users to measure response time and server stability.
