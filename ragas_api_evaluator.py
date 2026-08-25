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
    
    # LIMIT FOR THIS RUN: 2 questions
    df = df.head(2)
    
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
    dataset = Dataset.from_pandas(df)
    
    # Check if ground_truth exists, else only use answer_relevancy
    from ragas.metrics import answer_relevancy, answer_correctness
    metrics = [answer_relevancy]
    if 'ground_truth' in df_clean.columns:
        metrics.append(answer_correctness)
    else:
        logger.warning("'ground_truth' column missing in dataset. Skipping 'answer_correctness' metric.")
    
    logger.info("Running Ragas Evaluation...")
    
    # Load .env file and setup Fallback LLMs
    from dotenv import load_dotenv
    from langchain_openai import ChatOpenAI
    from langchain_groq import ChatGroq
    from langchain_google_genai import ChatGoogleGenerativeAI
    from ragas.llms import LangchainLLMWrapper
    
    load_dotenv()
    llm_list = []
    
    # Define a patched Gemini to fix the Ragas temperature bug and intercept calls for debugging
    global_call_count = [0]
    class PatchedGemini(ChatGoogleGenerativeAI):
        async def _agenerate(self, messages, stop=None, run_manager=None, **kwargs):
            global_call_count[0] += 1
            logger.info(f"-> [LLM CALL #{global_call_count[0]}] Ragas is sending a prompt to Gemini...")
            kwargs.pop("temperature", None)
            return await super()._agenerate(messages, stop, run_manager, **kwargs)
        def _generate(self, messages, stop=None, run_manager=None, **kwargs):
            global_call_count[0] += 1
            logger.info(f"-> [LLM CALL #{global_call_count[0]}] Ragas is sending a prompt to Gemini...")
            kwargs.pop("temperature", None)
            return super()._generate(messages, stop, run_manager, **kwargs)

    # Use Gemini 3.6 as Primary LLM
    for key_name in ["GEMINI_API_KEY_1", "GEMINI_API_KEY_2"]:
        if os.getenv(key_name):
            llm_list.append(PatchedGemini(google_api_key=os.getenv(key_name), model="gemini-3.6-flash", max_retries=0))
            break # Only add 1 key to save slots
            
    # OpenAI Fallback
    for key_name in ["OPENAI_API_KEY_1", "OPENAI_API_KEY_2"]:
        if os.getenv(key_name):
            llm_list.append(ChatOpenAI(api_key=os.getenv(key_name), model="gpt-4o-mini", max_retries=0))
            break # Only add 1 key
            
    if not llm_list:
        logger.error("No API keys found in .env! Ragas evaluation requires at least one LLM.")
        return
        
    # Limit total models to 2 as requested ("max 2 kafi hai tisra nahi")
    if len(llm_list) > 2:
        llm_list = llm_list[:2]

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
        gemini_emb = GoogleGenerativeAIEmbeddings(google_api_key=os.getenv("GEMINI_API_KEY_1"), model="models/gemini-embedding-2")
        ragas_emb = LangchainEmbeddingsWrapper(gemini_emb)
    else:
        logger.warning("No Gemini Key found. Ragas will try default OpenAI embeddings (which might fail if credits are 0).")
        ragas_emb = None # Let Ragas use its default
        
    from ragas.run_config import RunConfig
    
    # We restrict max_workers=1 and disable infinite Ragas retries.
    run_config = RunConfig(max_workers=1, max_retries=1)
    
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
