# AI QA Automation Framework

An advanced End-to-End QA Automation framework designed to evaluate the performance and accuracy of Retrieval-Augmented Generation (RAG) AI chatbots. This project leverages Playwright for UI interaction, and RAGAS (LLM-as-a-judge) for answer evaluation, wrapped in a custom Stateful LLM Router for robust rate-limit handling across multiple LLM providers.

## 🚀 Key Features

*   **Automated Dataset Generation:** Parses raw JSON documentation to dynamically generate Question-Ground Truth pairs (`generate_dataset.py`).
*   **Playwright UI Automation:** Simulates real user interactions to extract chatbot responses directly from the web interface.
*   **LLM-as-a-Judge Evaluation (RAGAS):** Evaluates extracted answers based on Faithfulness and Answer Relevance.
*   **Stateful LLM Fallback Router:** Custom wrapper that automatically switches between Groq, OpenAI, and Gemini APIs if rate limits (429) or token exhaustion occur, ensuring 100% test completion.

## 🛠️ Technology Stack

*   **Language:** Python 3.10+
*   **UI Automation:** Playwright
*   **AI Evaluation:** Ragas, Langchain, HuggingFace Embeddings
*   **LLM Providers:** Groq, OpenAI, Google Gemini

## ⚙️ Setup & Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Dharmikjani/ai-qa-automation-framework.git
   cd ai-qa-automation-framework
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   playwright install
   ```

3. **Configure Environment Variables:**
   Create a `.env` file in the root directory and add your API keys:
   ```env
   GROQ_API_KEY_1=your_key
   OPENAI_API_KEY_1=your_key
   GEMINI_API_KEY_1=your_key
   ```

## 🧪 How to Run

1. **Generate Test Data:**
   ```bash
   python generate_dataset.py
   ```

2. **Run E2E UI Evaluation:**
   ```bash
   python ragas_ui_evaluator.py
   ```
   *The script will automatically launch the browser, query the chatbot, extract answers, and generate a final CSV report with Ragas scores.*

## 📈 Future Roadmap
- [ ] Implement API-Level RAG Testing (bypass UI for faster evaluation).
- [ ] Integrate CI/CD Pipeline (GitHub Actions) for automated testing on deployment.
- [ ] Perform Load Testing using Locust to stress-test the LLM backend.
