import os
import json
import logging
from dotenv import load_dotenv
from openai import OpenAI
import db

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load env variables
load_dotenv()

QWEN_API = os.getenv("QWEN_API")
API_BASE_URL = os.getenv("API_BASE_URL")
MODEL_NAME = "qwen-plus"

if not QWEN_API:
    logger.error("QWEN_API is not set in the environment variables.")

client = OpenAI(
    api_key=QWEN_API,
    base_url=API_BASE_URL
)

def call_qwen_agent(prompt_system: str, prompt_user: str, schema_class, candidate_id: int, agent_name: str, max_retries: int = 3):
    """
    Calls Qwen API in JSON mode, validates the output with a Pydantic schema,
    retries on failure, and logs prompts/responses/errors to the database.
    """
    last_error = None
    
    # We combine prompt details to store in our logs
    full_prompt_log = f"SYSTEM:\n{prompt_system}\n\nUSER:\n{prompt_user}"
    
    for attempt in range(max_retries):
        try:
            logger.info(f"Calling {agent_name} agent for candidate {candidate_id} (Attempt {attempt+1}/{max_retries})")
            
            # Request JSON object format
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": prompt_system},
                    {"role": "user", "content": prompt_user}
                ],
                response_format={"type": "json_object"},
                temperature=0.1  # low temperature for structured tasks
            )
            
            raw_response = response.choices[0].message.content
            logger.info(f"Raw response from {agent_name} agent received.")
            
            # Log the successful call details to DB (will update if parsing succeeds or fails)
            db.log_decision(candidate_id, agent_name, full_prompt_log, raw_response, None)
            
            # Validate JSON
            data = json.loads(raw_response)
            validated_output = schema_class(**data)
            return validated_output
            
        except Exception as e:
            last_error = str(e)
            logger.warning(f"Attempt {attempt+1} failed for {agent_name} agent: {e}")
            # Log the failure attempt
            db.log_decision(candidate_id, agent_name, full_prompt_log, None, f"Attempt {attempt+1} error: {last_error}")
            
    # If we run out of retries, raise an exception
    raise RuntimeError(f"{agent_name} agent failed after {max_retries} retries. Last error: {last_error}")
