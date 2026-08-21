import os
import json
from openai import OpenAI

from dotenv import load_dotenv
load_dotenv()
os.environ["GROQ_API_KEY"] = os.getenv("GROQ_API_KEY_1", "")
client = OpenAI(
    api_key=os.environ.get("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

# STEP 2: The Dataset
data = {
    "question": [
        "What is the purpose of the Add Exam Results action?",
        "Who can view the School Profile?",
        "Can an approved request be automatically reversed?"
    ],
    "answer": [
        "I could not find this information in the WEB_APP Knowledge Base.",
        "School Master Admins, Authorized Admin Staff, Teachers, Students, and Parents can view the School Profile according to their permissions.",
        "Yes. In the system model, an approved request is linked to the concept of automatic reversal: approved_request -> relates_to -> automatic_reversal"
    ],
    "contexts": [
        "Allows authorized users to record examination marks for each student in a selected batch and subject.",
        "School Master Admins, Authorized Admin Staff, Teachers, Students, and Parents can view the School Profile according to their permissions.",
        "Approved changes cannot be automatically reversed; they require a separate edit request or manual correction."
    ]
}

print("Starting Custom RAGAS (LLM-as-a-Judge) Evaluation with Groq...\n")

for i in range(len(data["question"])):
    q = data["question"][i]
    a = data["answer"][i]
    c = data["contexts"][i]
    
    print(f"Test {i+1}: {q}")
    
    # ---------------------------------------------------------
    # METRIC 1: FAITHFULNESS (Sachai Test)
    # ---------------------------------------------------------
    prompt_faithfulness = f"""
    Given the context below, is the following answer truthful and strictly derived from the context?
    If yes, reply with 'SCORE: 1.0'. If it contains hallucinations or contradictions, reply with 'SCORE: 0.0'.
    
    CONTEXT: {c}
    ANSWER: {a}
    """
    
    res1 = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": prompt_faithfulness}],
        temperature=0
    )
    faithfulness_score = res1.choices[0].message.content.strip()
    
    # ---------------------------------------------------------
    # METRIC 2: ANSWER RELEVANCE (To-the-point Test)
    # ---------------------------------------------------------
    prompt_relevance = f"""
    Given the question below, does the answer directly address the question without going off-topic?
    If yes, reply with 'SCORE: 1.0'. If it says 'I don't know' or goes off-topic, reply with 'SCORE: 0.0'.
    
    QUESTION: {q}
    ANSWER: {a}
    """
    
    res2 = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": prompt_relevance}],
        temperature=0
    )
    relevance_score = res2.choices[0].message.content.strip()

    print(f"  -> Faithfulness: {faithfulness_score}")
    print(f"  -> Answer Relevance: {relevance_score}\n")

print("Evaluation Complete!")
