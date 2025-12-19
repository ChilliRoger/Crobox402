"""
Ollama Client - 100% FREE Local AI Integration
Replaces paid ASI:One API with free local LLM

Requirements:
1. Install Ollama: https://ollama.ai
2. Pull a model: ollama pull llama3.2:1b (fast, 1GB)
3. Ollama runs locally - no API keys, no cost, complete privacy

Models (all FREE):
- llama3.2:1b (1GB) - Fast, good for NLP
- llama3.2:3b (2GB) - Better quality
- mistral:7b (4GB) - High quality
"""

import os
import httpx
import json
from typing import Optional, Dict, Any, List
from loguru import logger


class OllamaClient:
    """
    Free local AI client using Ollama
    
    Zero cost, runs on your computer, complete privacy
    """
    
    def __init__(
        self, 
        base_url: Optional[str] = None,
        model: Optional[str] = None
    ):
        """
        Initialize Ollama client
        
        Args:
            base_url: Ollama API endpoint (default: http://localhost:11434)
            model: Model to use (default: llama3.2:1b)
        """
        self.base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.model = model or os.getenv("OLLAMA_MODEL", "llama3.2:1b")
        self.enabled = os.getenv("OLLAMA_ENABLED", "true").lower() == "true"
        
        if self.enabled:
            logger.info(f"✅ Ollama client initialized (model: {self.model})")
        else:
            logger.warning("⚠️ Ollama disabled - set OLLAMA_ENABLED=true to enable")
    
    async def is_available(self) -> bool:
        """Check if Ollama is running and available"""
        if not self.enabled:
            return False
        
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                if response.status_code == 200:
                    models = response.json().get("models", [])
                    model_names = [m["name"] for m in models]
                    
                    if self.model in model_names or any(self.model in name for name in model_names):
                        logger.info(f"✅ Ollama available with model: {self.model}")
                        return True
                    else:
                        logger.warning(f"⚠️ Model {self.model} not found. Available: {model_names}")
                        logger.info(f"💡 Install with: ollama pull {self.model}")
                        return False
                return False
        except Exception as e:
            logger.debug(f"Ollama not available: {e}")
            return False
    
    async def generate(
        self, 
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 500
    ) -> Optional[str]:
        """
        Generate text completion using Ollama
        
        Args:
            prompt: User prompt
            system: System prompt (instructions)
            temperature: Randomness (0-1)
            max_tokens: Max response length
            
        Returns:
            Generated text or None if error
        """
        if not self.enabled:
            return None
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                payload = {
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens
                    }
                }
                
                if system:
                    payload["system"] = system
                
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json=payload
                )
                
                if response.status_code == 200:
                    result = response.json()
                    generated_text = result.get("response", "")
                    logger.debug(f"✅ Ollama generated {len(generated_text)} chars")
                    return generated_text
                else:
                    logger.error(f"Ollama error: {response.status_code}")
                    return None
                    
        except Exception as e:
            logger.error(f"Ollama generation error: {e}")
            return None
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 500
    ) -> Optional[str]:
        """
        Chat completion (OpenAI-style messages format)
        
        Args:
            messages: List of {"role": "user/assistant/system", "content": "..."}
            temperature: Randomness (0-1)
            max_tokens: Max response length
            
        Returns:
            Assistant response or None
        """
        if not self.enabled:
            return None
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                payload = {
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens
                    }
                }
                
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json=payload
                )
                
                if response.status_code == 200:
                    result = response.json()
                    assistant_message = result.get("message", {}).get("content", "")
                    logger.debug(f"✅ Ollama chat: {len(assistant_message)} chars")
                    return assistant_message
                else:
                    logger.error(f"Ollama chat error: {response.status_code}")
                    return None
                    
        except Exception as e:
            logger.error(f"Ollama chat error: {e}")
            return None
    
    async def extract_json(self, prompt: str, system: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Generate and extract JSON from response
        
        Useful for structured outputs like tool calls
        """
        if system:
            full_system = f"{system}\n\nRespond ONLY with valid JSON. No markdown, no explanations."
        else:
            full_system = "Respond ONLY with valid JSON. No markdown, no explanations."
        
        response = await self.generate(
            prompt=prompt,
            system=full_system,
            temperature=0.3  # Lower temp for structured output
        )
        
        if not response:
            return None
        
        # Try to extract JSON
        try:
            # Remove markdown code blocks if present
            clean = response.strip()
            if clean.startswith("```"):
                clean = clean.split("```")[1]
                if clean.startswith("json"):
                    clean = clean[4:]
            
            # Parse JSON
            return json.loads(clean.strip())
        except Exception as e:
            logger.error(f"Failed to parse JSON from Ollama: {e}")
            logger.debug(f"Raw response: {response}")
            return None


# Singleton instance
_ollama_client: Optional[OllamaClient] = None


def get_ollama_client() -> OllamaClient:
    """Get singleton Ollama client instance"""
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient()
    return _ollama_client


async def test_ollama():
    """Test Ollama integration"""
    print("\n" + "="*80)
    print("OLLAMA CLIENT TEST - FREE LOCAL AI")
    print("="*80 + "\n")
    
    client = get_ollama_client()
    
    # Check availability
    print("1. Checking Ollama availability...")
    available = await client.is_available()
    if not available:
        print("❌ Ollama not available")
        print("\n💡 To install Ollama:")
        print("   1. Visit: https://ollama.ai")
        print("   2. Download and install")
        print("   3. Run: ollama pull llama3.2:1b")
        print("   4. Ollama will start automatically")
        return
    
    print(f"✅ Ollama is available with model: {client.model}\n")
    
    # Test text generation
    print("2. Testing text generation...")
    response = await client.generate(
        prompt="Explain what Cronos blockchain is in one sentence.",
        temperature=0.7
    )
    if response:
        print(f"✅ Response: {response}\n")
    else:
        print("❌ Generation failed\n")
    
    # Test chat
    print("3. Testing chat completion...")
    chat_response = await client.chat(
        messages=[
            {"role": "system", "content": "You are a blockchain expert."},
            {"role": "user", "content": "What is x402 protocol?"}
        ]
    )
    if chat_response:
        print(f"✅ Chat: {chat_response}\n")
    else:
        print("❌ Chat failed\n")
    
    # Test JSON extraction
    print("4. Testing JSON extraction...")
    json_response = await client.extract_json(
        prompt='Generate a JSON object with fields: {"blockchain": "cronos", "token": "CRO", "price": 0.09}',
    )
    if json_response:
        print(f"✅ JSON: {json.dumps(json_response, indent=2)}\n")
    else:
        print("❌ JSON extraction failed\n")
    
    print("="*80)
    print("✅ OLLAMA TEST COMPLETE - Ready to use FREE local AI!")
    print("="*80 + "\n")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_ollama())
