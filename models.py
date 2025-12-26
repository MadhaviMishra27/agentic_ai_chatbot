# models.py
import os
from typing import Dict, Any
from langchain_groq import ChatGroq
from langchain_core.messages import AIMessage
from dotenv import load_dotenv
import time

load_dotenv()

class ModelManager:
    """Manage different AI models with caching for speed"""
    
    def __init__(self):
        self.models = {
            "llama-3.1-8b-instant": {
                "name": "llama-3.1-8b-instant",
                "provider": "groq",
                "max_tokens": 8192,
                "temperature": 0.7,
                "description": "Fast and efficient for most tasks"
            },
            "llama-3.3-70b-versatile": {
                "name": "llama-3.3-70b-versatile",
                "provider": "groq", 
                "max_tokens": 8192,
                "temperature": 0.7,
                "description": "Most powerful for complex reasoning"
            },
            "mixtral-8x7b-32768": {
                "name": "mixtral-8x7b-32768",
                "provider": "groq",
                "max_tokens": 32768,
                "temperature": 0.7,
                "description": "Excellent for longer conversations"
            }
        }
        
        self.current_model = "llama-3.1-8b-instant"
        self.api_key = os.getenv("GROQ_API_KEY")
        
        # Cache for quick responses to common queries
        self.response_cache = {}
        self.cache_expiry = 300  # 5 minutes
        
        if not self.api_key:
            print("=" * 60)
            print("⚠️  GROQ_API_KEY NOT FOUND!")
            print("=" * 60)
            print("Note: Using mock responses. Add GROQ_API_KEY to .env for real AI.")
            print("=" * 60)
    
    def _get_cache_key(self, messages):
        """Generate cache key from messages"""
        if not messages:
            return None
        # Use the last user message as cache key
        last_msg = messages[-1]
        if hasattr(last_msg, 'content'):
            return f"{self.current_model}:{last_msg.content[:50]}"
        return None
    
    def _check_cache(self, key):
        """Check if response is in cache and not expired"""
        if key in self.response_cache:
            timestamp, response = self.response_cache[key]
            if time.time() - timestamp < self.cache_expiry:
                return response
            else:
                # Remove expired cache
                del self.response_cache[key]
        return None
    
    def _add_to_cache(self, key, response):
        """Add response to cache"""
        if key:
            self.response_cache[key] = (time.time(), response)
    
    def get_model(self, model_name: str = None):
        """Get LangChain model instance with caching"""
        if model_name and model_name in self.models:
            self.current_model = model_name
        
        model_config = self.models.get(
            self.current_model, 
            self.models["llama-3.1-8b-instant"]
        )
        
        if not self.api_key:
            # Return enhanced mock model
            class MockModel:
                async def ainvoke(self, messages):
                    cache_key = self._get_cache_key(messages)
                    cached_response = self._check_cache(cache_key)
                    if cached_response:
                        return cached_response
                    
                    last_message = ""
                    if messages and len(messages) > 0:
                        last_msg = messages[-1]
                        if hasattr(last_msg, 'content'):
                            last_message = last_msg.content
                    
                    # Generate response based on query type
                    if "time" in last_message.lower():
                        current_time = time.strftime("%A, %B %d, %Y at %I:%M:%S %p")
                        content = f"The current time is: {current_time}"
                    elif "calculate" in last_message.lower() or any(op in last_message for op in ['+', '-', '*', '/', '%']):
                        # Extract numbers for mock calculation
                        import re
                        numbers = re.findall(r'\d+', last_message)
                        if numbers:
                            if '+' in last_message:
                                result = sum(int(n) for n in numbers[:2])
                                content = f"Calculation result: {result}"
                            elif '-' in last_message:
                                result = int(numbers[0]) - int(numbers[1]) if len(numbers) >= 2 else int(numbers[0])
                                content = f"Calculation result: {result}"
                            elif '*' in last_message or '×' in last_message:
                                result = int(numbers[0]) * int(numbers[1]) if len(numbers) >= 2 else int(numbers[0])
                                content = f"Calculation result: {result}"
                            elif '/' in last_message or '÷' in last_message:
                                if len(numbers) >= 2 and int(numbers[1]) != 0:
                                    result = int(numbers[0]) / int(numbers[1])
                                    content = f"Calculation result: {result}"
                                else:
                                    content = "Cannot divide by zero."
                            else:
                                content = f"I can calculate that. Add GROQ_API_KEY for real calculations."
                        else:
                            content = f"I can help with calculations. Add GROQ_API_KEY for real AI."
                    elif "file" in last_message.lower():
                        content = "I see you've uploaded a file. I can help process it."
                    else:
                        content = f"Hi! I'm using {model_config['name']}. For real AI responses, add GROQ_API_KEY to .env file.\n\nYou asked: {last_message}"
                    
                    response = AIMessage(content=content)
                    self._add_to_cache(cache_key, response)
                    return response
            
            return MockModel()
        
        try:
            # Create real Groq model
            model = ChatGroq(
                model=model_config["name"],
                groq_api_key=self.api_key,
                temperature=model_config["temperature"],
                max_tokens=model_config["max_tokens"],
                timeout=30,  # 30 second timeout
                max_retries=2  # Retry twice on failure
            )
            
            # Wrap model with caching
            class CachedModel:
                def __init__(self, model, manager):
                    self.model = model
                    self.manager = manager
                
                async def ainvoke(self, messages):
                    cache_key = self.manager._get_cache_key(messages)
                    cached_response = self.manager._check_cache(cache_key)
                    if cached_response:
                        return cached_response
                    
                    try:
                        response = await self.model.ainvoke(messages)
                        self.manager._add_to_cache(cache_key, response)
                        return response
                    except Exception as e:
                        # Fallback to mock on error
                        print(f"Model error: {e}")
                        fallback = AIMessage(content=f"I encountered an error. Please try again or check your API key.")
                        return fallback
            
            return CachedModel(model, self)
            
        except Exception as e:
            print(f"Error creating Groq model: {e}")
            # Fallback to mock
            class MockModel:
                async def ainvoke(self, messages):
                    return AIMessage(content="Model initialization error. Check API key and connection.")
            return MockModel()
    
    def get_available_models(self) -> list:
        """Get list of available models"""
        return [
            {
                "id": model_id,
                "name": config["name"].replace("-", " ").title(),
                "provider": config["provider"],
                "description": config.get("description", "")
            }
            for model_id, config in self.models.items()
        ]