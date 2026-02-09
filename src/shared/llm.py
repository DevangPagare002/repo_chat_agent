import httpx
import json
from typing import Union, Dict, Any
from src.shared.config import config

API_KEY = config.OPENROUTER_API_KEY

ANTHROPIC_MODEL_HAIKU = "claude-haiku-4-5-20251001"
ANTHROPIC_MODEL_SONNET = "claude-sonnet-4-5-20250929"
OPENROUTER_MODEL = "nvidia/nemotron-3-nano-30b-a3b:free"
OPENROUTER_MODELS = ["openrouter/pony-alpha", "openai/gpt-oss-120b:free", "qwen/qwen3-coder:free", "qwen/qwen3-30b-a3b" "nvidia/nemotron-3-nano-30b-a3b:free", "arcee-ai/trinity-large-preview:free"]

async def call_openrouter(
    query: str,
    models: str = None,
    max_tokens: int = 1000,
    temperature: float = 0.1,
    response_format: str = "text"
) -> Union[str, Dict[str, Any]]:

    if models is None:
        models = OPENROUTER_MODEL

    print("calling openrouter...", query)
    if not API_KEY:
        raise RuntimeError("OpenRouter API key not found")
    
    try:
        # response = requests.post(
        #     "https://openrouter.ai/api/v1/chat/completions",
        #     json={
        #         "model": model,
        #         "max_tokens": max_tokens,
        #         "messages": [
        #             {
        #                 "content": query,
        #                 "role": "user"
        #             }
        #         ]
        #     },
        #     headers={
        #         "content-type": "application/json",
        #         "Authorization": f"Bearer {API_KEY}"
        #     },
        # )
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                url="https://openrouter.ai/api/v1/chat/completions",
                headers={
                  "Authorization": f"Bearer {API_KEY}",
                  "Content-Type": "application/json",
                },
                json={
                  "model": models,
                  "messages": [
                      {
                        "role": "user",
                        "content": query
                      }
                  ],
                  "max_tokens": max_tokens,
                  "temperature": temperature,
                }
            )

            response.raise_for_status()

            result = response.json()

            print("Result from openrouter API:", result)
            text_response = result["choices"][0]["message"]["content"]
            
            if response_format == "json":
                try:
                    if "```json" in text_response:
                        json_start = text_response.find("```json") + 7
                        json_end = text_response.find("```", json_start)
                        json_str = text_response[json_start:json_end].strip()
                        return json.loads(json_str)
                    elif "```" in text_response:
                        json_start = text_response.find("```") + 3
                        json_end = text_response.find("```", json_start)
                        json_str = text_response[json_start:json_end].strip()
                        return json.loads(json_str)
                    else:
                        return json.loads(text_response)
                except json.JSONDecodeError as e:
                    print(f"Warning: Failed to parse JSON response: {e}")
                    print(f"Raw response: {text_response}")
                    return {"error": "json_parse_failed", "raw_response": text_response}
            
            return text_response
    
    except httpx.HTTPStatusError as e:
        print(f"Error calling OpenRouter API: {e}")
        return {"error": "api_call_failed", "message": str(e)}
    except httpx.TimeoutException as e:
        print(f"Timeout calling OpenRouter API: {e}")
        return {"error": "timeout", "message": str(e)}
    except Exception as e:
        print(f"Unexpected error: {e}")
        return {"error": "unexpected_error", "message": str(e)}