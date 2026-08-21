import os
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_precision
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings

# In newer versions of RAGAS, we wrap LangChain models
try:
    from ragas.llms import LangchainLLMWrapper
    from ragas.embeddings import LangchainEmbeddingsWrapper
except ImportError:
    LangchainLLMWrapper = lambda x: x
    LangchainEmbeddingsWrapper = lambda x: x

from dotenv import load_dotenv
load_dotenv()
os.environ["GROQ_API_KEY"] = os.getenv("GROQ_API_KEY_1", "")

# Initialize the Groq LLM and wrap it for RAGAS
groq_llm = ChatGroq(model_name="openai/gpt-oss-20b", temperature=0)
ragas_llm = LangchainLLMWrapper(groq_llm)

# Initialize HuggingFace Embeddings (Local, Free) and wrap it
print("Downloading/Loading lightweight embedding model (takes a few seconds)...")
hf_embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
ragas_embeddings = LangchainEmbeddingsWrapper(hf_embeddings)

# STEP 2: Creating the Dataset
data = {
    "question": [
        "What is the purpose of the Add Exam Results action?",
        "Who can view the School Profile?"
    ],
    "answer": [
        "I could not find this information in the WEB_APP Knowledge Base.",
        "School Master Admins, Authorized Admin Staff, Teachers, Students, and Parents can view the School Profile according to their permissions."
    ],
    "contexts": [
        ["Allows authorized users to record examination marks for each student in a selected batch and subject."],
        ["School Master Admins, Authorized Admin Staff, Teachers, Students, and Parents can view the School Profile according to their permissions."]
    ],
    "ground_truth": [
        "It allows authorized users to record examination marks for each student in a selected batch and subject.",
        "School Master Admins, Authorized Admin Staff, Teachers, Students, and Parents can view the School Profile according to their permissions."
    ]
}

dataset = Dataset.from_dict(data)

print("\nStarting Official RAGAS Evaluation using Groq... Please wait.\n")

# STEP 3: Run Evaluation
result = evaluate(
    dataset,
    metrics=[
        faithfulness,
        answer_relevancy,
        context_precision
    ],
    llm=ragas_llm,
    embeddings=ragas_embeddings
)

# STEP 4: Output the Results
print("Evaluation Complete! Here are the scores:")
print(result)

df = result.to_pandas()
df.to_csv("rag_test_report_official.csv", index=False)
print("\nReport saved as 'rag_test_report_official.csv'.")
