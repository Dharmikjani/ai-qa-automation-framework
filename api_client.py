import aiohttp
import json
import logging
import asyncio

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AsyncChatAPIClient:
    def __init__(self, base_url="http://10.10.10.172:8080/api/v1"):
        self.base_url = base_url
        self.token = None

    async def login(self, email="user@kipi.ai", password="admin123"):
        """Authenticate and store the JWT token."""
        url = f"{self.base_url}/auth/login"
        payload = {"email": email, "password": password}
        
        async with aiohttp.ClientSession() as session:
            try:
                logger.info(f"Logging in as {email} to {url}")
                async with session.post(url, json=payload) as response:
                    response.raise_for_status()
                    data = await response.json()
                    
                    if "token" in data:
                        self.token = data["token"]
                    elif "data" in data and "token" in data["data"]:
                        self.token = data["data"]["token"]
                    elif "accessToken" in data:
                        self.token = data["accessToken"]
                        
                    if self.token:
                        logger.info("Login successful, token acquired.")
                    else:
                        logger.warning("Login succeeded but no token found.")
                    return data
            except Exception as e:
                logger.error(f"Login failed: {e}")
                raise

    async def create_conversation(self, session):
        """Creates a new conversation and returns the conversation ID."""
        url = f"{self.base_url}/conversations"
        try:
            async with session.post(url, json={}) as response:
                response.raise_for_status()
                data = await response.json()
                conv_id = data.get("id") or (data.get("data") and data["data"].get("id"))
                return conv_id
        except Exception as e:
            logger.error(f"Failed to create conversation: {e}")
            return None

    async def send_message(self, session, conversation_id, message):
        """Sends a message and processes the streamed response."""
        url = f"{self.base_url}/chat/stream"
        payload = {
            "message": message,
            "conversationId": conversation_id,
            "isRetry": False
        }
        
        full_response = ""
        try:
            async with session.post(url, json=payload) as response:
                response.raise_for_status()
                
                async for line in response.content:
                    if line:
                        decoded_line = line.decode('utf-8', errors='ignore')
                        if decoded_line.startswith("data: "):
                            data_content = decoded_line[6:]
                            
                            if data_content.strip() == "[DONE]":
                                break
                                
                            try:
                                chunk = json.loads(data_content)
                                if chunk.get('type') == 'token':
                                    chunk_text = chunk.get('data', {}).get('content', '')
                                    full_response += chunk_text
                            except json.JSONDecodeError:
                                pass
                return full_response.strip()
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            return "ERROR_FETCHING_ANSWER"

    async def ask_question(self, question, q_index):
        """Helper to create a conversation and ask a single question in one go."""
        headers = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
            
        async with aiohttp.ClientSession(headers=headers) as session:
            conv_id = await self.create_conversation(session)
            if not conv_id:
                logger.error(f"[Q{q_index}] Could not get conversation ID")
                return "ERROR_FETCHING_ANSWER"
                
            answer = await self.send_message(session, conv_id, question)
            logger.info(f"[Q{q_index}] Completed. Answer length: {len(answer)} chars")
            return answer

async def main():
    client = AsyncChatAPIClient()
    try:
        await client.login()
        ans = await client.ask_question("hi", 1)
        safe_ans = ans.encode('ascii', 'ignore').decode('ascii')
        print(f"Final AI Answer: {safe_ans}")
    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
