# memory.py
from typing import Dict, List, Any
from datetime import datetime
import json

class MemoryManager:
    """Manage conversation memory"""
    
    def __init__(self):
        self.sessions: Dict[str, List[Dict]] = {}
        self.max_messages_per_session = 50
    
    def add_message(self, session_id: str, role: str, content: str, metadata: Dict = None):
        """Add a message to session memory"""
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        self.sessions[session_id].append(message)
        
        # Keep only recent messages
        if len(self.sessions[session_id]) > self.max_messages_per_session:
            self.sessions[session_id] = self.sessions[session_id][-self.max_messages_per_session:]
    
    def get_session_history(self, session_id: str, limit: int = 10) -> List[Dict]:
        """Get recent conversation history for a session"""
        if session_id not in self.sessions:
            return []
        
        return self.sessions[session_id][-limit:]
    
    def clear_session(self, session_id: str):
        """Clear all messages from a session"""
        if session_id in self.sessions:
            self.sessions[session_id] = []
    
    def get_summary(self, session_id: str) -> str:
        """Get a summary of the conversation"""
        if session_id not in self.sessions or not self.sessions[session_id]:
            return "No conversation history"
        
        messages = self.sessions[session_id]
        user_messages = [msg["content"] for msg in messages if msg["role"] == "user"]
        
        if len(user_messages) == 0:
            return "No user messages yet"
        
        # Create a simple summary
        summary = f"Conversation has {len(messages)} messages. "
        summary += f"Recent topics: {', '.join(user_messages[-3:])}"
        
        return summary