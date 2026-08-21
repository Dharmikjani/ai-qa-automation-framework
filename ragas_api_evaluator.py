import os
import pandas as pd
import asyncio
from datasets import Dataset
from ragas import evaluate
import logging
from api_client import AsyncChatAPIClient

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def fetch_all_answers(df, client):
    tasks = []
    for index, row in df.iterrows():
        question = row['question']
        # We pass index+1 to help with logging tracking
        tasks.append(client.ask_question(question, index + 1))
        
    logger.info(f"Sending {len(tasks)} questions concurrently to the backend...")
    # This will run all questions in parallel!
    responses = await asyncio.gather(*tasks)
    return responses

async def run_api_evaluation(dataset_path="ragas_test_dataset.csv", output_path="api_evaluation_results.csv"):
    logger.info(f"Loading dataset from {dataset_path}")
    df = pd.read_csv(dataset_path)
    
    client = AsyncChatAPIClient()
    logger.info("Authenticating with Backend API...")
    try:
        await client.login()
    except Exception as e:
        logger.error("Authentication failed. Ensure backend is running and credentials are correct.")
        return
        
    logger.info("Starting API interactions to fetch answers asynchronously...")
    responses = await fetch_all_answers(df, client)
            
    # Add answers to our dataframe
    df['answer'] = responses
    
    # We need to format the dataframe for Ragas
    if 'contexts' in df.columns and isinstance(df['contexts'].iloc[0], str):
        import ast
        try:
            df['contexts'] = df['contexts'].apply(ast.literal_eval)
        except Exception:
            df['contexts'] = df['contexts'].apply(lambda x: [x])
            
    # Remove rows where API failed
    df_clean = df[df['answer'] != "ERROR_FETCHING_ANSWER"].copy()
    
    if df_clean.empty:
        logger.error("No successful answers retrieved. Cannot run evaluation.")
        return
        
    logger.info("Building HuggingFace Dataset for Ragas...")
    dataset = Dataset.from_pandas(df_clean)
    
    # We only use metrics that do NOT require 'contexts'
    from ragas.metrics import answer_relevancy, answer_correctness
    metrics = [
        answer_relevancy,
        answer_correctness
    ]
    
    logger.info("Running Ragas Evaluation...")
    
    # Load .env file and setup Fallback LLMs
    from dotenv import load_dotenv
    from langchain_openai import ChatOpenAI
    from langchain_groq import ChatGroq
    from langchain_google_genai import ChatGoogleGenerativeAI
    from ragas.llms import LangchainLLMWrapper
    
    load_dotenv()
    
    llm_list = []
    
    # Groq Keys (Using a model verified to exist on this key)
    for key_name in ["GROQ_API_KEY_1", "GROQ_API_KEY_2"]:
        if os.getenv(key_name):
            llm_list.append(ChatGroq(api_key=os.getenv(key_name), model="qwen/qwen3.6-27b", max_retries=1))
            
    # Fallback to Gemini (though Ragas has a temperature bug with Gemini LLM, we include it as last resort)
    for key_name in ["GEMINI_API_KEY_1", "GEMINI_API_KEY_2"]:
        if os.getenv(key_name):
            llm_list.append(ChatGoogleGenerativeAI(google_api_key=os.getenv(key_name), model="gemini-1.5-flash", max_retries=1))
            
    if not llm_list:
        logger.error("No API keys found in .env! Ragas evaluation requires at least one LLM.")
        return
        
    primary_llm = llm_list[0]
    if len(llm_list) > 1:
        logger.info(f"Setting up Fallback LLM logic with {len(llm_list)} keys to handle quota limits.")
        fallback_llm = primary_llm.with_fallbacks(llm_list[1:])
    else:
        fallback_llm = primary_llm
        
    ragas_llm = LangchainLLMWrapper(fallback_llm)
    
    # We must also provide a Fallback Embedding model because OpenAI is out of credits
    from langchain_google_genai import GoogleGenerativeAIEmbeddings
    from ragas.embeddings import LangchainEmbeddingsWrapper
    
    if os.getenv("GEMINI_API_KEY_1"):
        gemini_emb = GoogleGenerativeAIEmbeddings(google_api_key=os.getenv("GEMINI_API_KEY_1"), model="models/text-embedding-004")
        ragas_emb = LangchainEmbeddingsWrapper(gemini_emb)
    else:
        logger.warning("No Gemini Key found. Ragas will try default OpenAI embeddings (which might fail if credits are 0).")
        ragas_emb = None # Let Ragas use its default
        
    from ragas.run_config import RunConfig
    
    # We restrict max_workers=1 because free API keys have strict rate limits (e.g. 30 requests/min).
    # If it still hits 429, Langchain will retry based on max_retries
    run_config = RunConfig(max_workers=1, max_retries=10)
    
    result = evaluate(
        dataset = dataset,
        metrics = metrics,
        llm = ragas_llm,
        embeddings = ragas_emb,
        run_config = run_config
    )
    
    logger.info("Evaluation Complete!")
    logger.info(f"Results: {result}")
    
    result_df = result.to_pandas()
    result_df.to_csv(output_path, index=False)
    logger.info(f"Results saved to {output_path}")

if __name__ == "__main__":
    asyncio.run(run_api_evaluation())
