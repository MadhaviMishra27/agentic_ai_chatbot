# tools.py
import math
import os
import json
from datetime import datetime
from typing import Dict, Any
import pytz

class ToolManager:
    """Manage all available tools"""
    
    def __init__(self):
        self.tools = {
            "calculator": self.calculate,
            "search": self.search_web,
            "memory": self.manage_memory,
            "time": self.get_current_time,
            "file_processor": self.process_file,
        }
        
        # Memory storage
        self.memory_store = {}
        self.uploads_dir = "uploads"
        
        # Ensure uploads directory exists
        os.makedirs(self.uploads_dir, exist_ok=True)
    
    def calculate(self, expression: str) -> str:
        """Calculate mathematical expressions safely"""
        try:
            # Clean the expression
            expression = expression.strip()
            
            # Security: Only allow safe operations
            allowed_names = {
                k: v for k, v in math.__dict__.items() 
                if not k.startswith("_")
            }
            
            # Add basic math functions
            allowed_names['abs'] = abs
            allowed_names['round'] = round
            allowed_names['min'] = min
            allowed_names['max'] = max
            allowed_names['sum'] = sum
            
            # Remove dangerous functions
            allowed_names.pop('__builtins__', None)
            
            # Evaluate safely
            result = eval(expression, {"__builtins__": {}}, allowed_names)
            return f"Calculation result: {result}"
        except Exception as e:
            return f"Error: {str(e)}"
    
    def search_web(self, query: str) -> str:
        """Mock web search"""
        query_lower = query.lower()
        
        # Common search results
        mock_data = {
            "weather": "Current weather: Sunny, 25°C. Forecast: Clear skies tomorrow.",
            "news": "Latest news: AI advancements announced, Tech conference next week.",
            "technology": "Technology update: New smartphone released, AI tools improved.",
            "sports": "Sports: Team wins championship, New player signed.",
            "stock": "Stock market: Tech stocks rising, Market stable overall."
        }
        
        # Find matching topic
        for topic, result in mock_data.items():
            if topic in query_lower:
                return f"Search results for '{query}': {result}"
        
        return f"Found information about '{query}'. (Mock search)"
    
    def manage_memory(self, action: str, key: str = None, value: str = None) -> str:
        """Store and retrieve information from memory"""
        action = action.lower()
        
        if action == "store":
            if key and value:
                self.memory_store[key] = value
                return f"Stored '{key}' in memory."
            return "Need key and value to store."
        
        elif action == "retrieve":
            if key in self.memory_store:
                return f"Memory: '{key}' = {self.memory_store[key]}"
            return f"No memory for '{key}'"
        
        elif action == "list":
            if self.memory_store:
                return f"Memories: {json.dumps(self.memory_store, indent=2)}"
            return "No memories stored."
        
        elif action == "clear":
            self.memory_store.clear()
            return "Memories cleared."
        
        return "Invalid action. Use: store, retrieve, list, clear"
    
    def get_current_time(self, timezone: str = None) -> str:
        """Get current time - FIXED to show real current time"""
        try:
            # Get current time
            now = datetime.now()
            
            # Format nicely
            day = now.strftime("%A")
            date = now.strftime("%B %d, %Y")
            time_str = now.strftime("%I:%M:%S %p")
            
            if timezone and timezone.upper() != "UTC":
                try:
                    # Try to convert to requested timezone
                    tz = pytz.timezone(timezone)
                    now_tz = datetime.now(tz)
                    day = now_tz.strftime("%A")
                    date = now_tz.strftime("%B %d, %Y")
                    time_str = now_tz.strftime("%I:%M:%S %p")
                    return f"Current time in {timezone}: {day}, {date} at {time_str}"
                except:
                    # Fallback to local time with timezone info
                    return f"Current time (local): {day}, {date} at {time_str}"
            
            # Return local time by default
            return f"Current time: {day}, {date} at {time_str}"
            
        except Exception as e:
            # Simple fallback
            return f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    
    def process_file(self, filename: str, operation: str = "read") -> str:
        """Process uploaded files"""
        filepath = os.path.join(self.uploads_dir, filename)
        
        if not os.path.exists(filepath):
            # Try to find file
            for f in os.listdir(self.uploads_dir):
                if filename in f:
                    filepath = os.path.join(self.uploads_dir, f)
                    break
        
        if not os.path.exists(filepath):
            return f"File '{filename}' not found in uploads."
        
        try:
            file_size = os.path.getsize(filepath)
            file_extension = os.path.splitext(filepath)[1].lower()
            
            if operation == "info":
                return f"File: {filename}, Size: {file_size} bytes, Type: {file_extension}"
            
            elif operation == "read":
                # Read text files
                if file_extension in ['.txt', '.py', '.js', '.html', '.css', '.md', '.json', '.csv']:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read(3000)
                    
                    if len(content) >= 3000:
                        content += "\n\n[Content truncated.]"
                    
                    return f"File content:\n\n{content}"
                else:
                    return f"File is {file_extension.upper()} format. Can read text files only."
            
            elif operation == "process":
                return f"File processed: {filename}"
            
            else:
                return f"Unknown operation '{operation}'"
                
        except Exception as e:
            return f"Error: {str(e)}"
    
    def execute_tool(self, tool_name: str, **kwargs) -> str:
        """Execute a tool by name"""
        if tool_name in self.tools:
            try:
                return self.tools[tool_name](**kwargs)
            except Exception as e:
                return f"Error: {str(e)}"
        else:
            return f"Tool '{tool_name}' not found."