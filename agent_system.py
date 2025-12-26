# agent_system.py
import asyncio
from typing import Dict, Any, List, AsyncGenerator
import re

from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    SystemMessage,
    ToolMessage,
)
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolExecutor
from langchain_core.tools import tool

from tools import ToolManager
from models import ModelManager
from memory import MemoryManager


class AgentState(Dict):
    """State for the agent graph"""
    messages: List[Any]


class AgentSystem:
    """Main agent system with LangGraph - SIMPLIFIED"""
    
    def __init__(self):
        self.tool_manager = ToolManager()
        self.model_manager = ModelManager()
        self.memory_manager = MemoryManager()

        # Define tools for LangChain - SIMPLIFIED
        @tool
        def calculator_tool(expression: str) -> str:
            """Calculate math expressions like 2+2, 5*3, etc."""
            return self.tool_manager.calculate(expression)

        @tool
        def search_tool(query: str) -> str:
            """Search for information. Use for news, weather, facts."""
            return self.tool_manager.search_web(query)

        @tool
        def memory_tool(action: str, key: str = None, value: str = None) -> str:
            """Store or recall information. Actions: store, retrieve, list, clear."""
            return self.tool_manager.manage_memory(action, key, value)

        @tool
        def time_tool(timezone: str = None) -> str:
            """Get current time. Call this whenever user asks about time or date."""
            return self.tool_manager.get_current_time(timezone)
        
        @tool
        def file_processor_tool(filename: str, operation: str = "read") -> str:
            """Process uploaded files. Operations: read, info, process."""
            return self.tool_manager.process_file(filename, operation)

        self.tools = [
            calculator_tool,
            search_tool,
            memory_tool,
            time_tool,
            file_processor_tool,
        ]

        self.tool_executor = ToolExecutor(self.tools)
        
        # Build graph
        self.graph = self._build_graph()
    
    def _should_use_time_tool(self, message: str) -> bool:
        """Check if message is asking for time/date"""
        time_keywords = [
            'time', 'date', 'today', 'now', 'current', 
            'what time', 'what date', 'what day', 'what is the time',
            'what is the date', 'what is today', 'time now', 'date today',
            'day today', 'clock', 'hour', 'minute', 'second'
        ]
        
        message_lower = message.lower()
        return any(keyword in message_lower for keyword in time_keywords)
    
    def _should_use_calculator(self, message: str) -> bool:
        """Check if message is asking for calculation"""
        calc_keywords = ['calculate', 'math', 'add', 'subtract', 'multiply', 'divide',
                        '+', '-', '*', '/', 'plus', 'minus', 'times', 'divided by']
        message_lower = message.lower()
        return any(keyword in message_lower for keyword in calc_keywords) or \
               any(op in message for op in ['+', '-', '*', '/', '='])

    def _build_graph(self):
        """Build optimized LangGraph workflow"""
        workflow = StateGraph(AgentState)

        def should_continue(state: AgentState) -> str:
            last_message = state["messages"][-1]

            # AI wants to call a tool
            if isinstance(last_message, AIMessage) and last_message.tool_calls:
                return "tool"

            # Tool finished → go back to agent
            if isinstance(last_message, ToolMessage):
                return "agent"

            # Final answer
            return END

        async def call_agent(state: AgentState):
            model = self.model_manager.get_model()
            messages = state["messages"]
            
            # Check if user is asking for time
            user_message = ""
            for msg in reversed(messages):
                if isinstance(msg, HumanMessage):
                    user_message = msg.content
                    break
            
            # Force time tool if asking about time
            if self._should_use_time_tool(user_message):
                # Create tool call for time
                response = AIMessage(
                    content="Getting current time...",
                    tool_calls=[{
                        "name": "time_tool",
                        "args": {},
                        "id": "time_call_1"
                    }]
                )
                return {"messages": messages + [response]}
            
            # Force calculator if math question
            elif self._should_use_calculator(user_message):
                # Try to extract expression
                import re
                numbers = re.findall(r'[\d\.]+', user_message)
                if numbers:
                    # Simple expression - just use first two numbers
                    if '+' in user_message:
                        expr = f"{numbers[0]}+{numbers[1]}" if len(numbers) >= 2 else numbers[0]
                    elif '-' in user_message:
                        expr = f"{numbers[0]}-{numbers[1]}" if len(numbers) >= 2 else numbers[0]
                    elif '*' in user_message or '×' in user_message:
                        expr = f"{numbers[0]}*{numbers[1]}" if len(numbers) >= 2 else numbers[0]
                    elif '/' in user_message or '÷' in user_message:
                        expr = f"{numbers[0]}/{numbers[1]}" if len(numbers) >= 2 else numbers[0]
                    else:
                        expr = numbers[0]
                    
                    response = AIMessage(
                        content="Calculating...",
                        tool_calls=[{
                            "name": "calculator_tool",
                            "args": {"expression": expr},
                            "id": "calc_call_1"
                        }]
                    )
                    return {"messages": messages + [response]}

            # Normal AI response
            system_message = SystemMessage(
                content=(
                    "You are Lumina, a helpful AI assistant.\n"
                    "Rules:\n"
                    "1. Be concise and clear\n"
                    "2. Use tools when needed:\n"
                    "   - calculator_tool: for math\n"
                    "   - search_tool: for information\n"
                    "   - memory_tool: to remember things\n"
                    "   - time_tool: for current time/date\n"
                    "   - file_processor_tool: for files\n"
                    "3. Don't explain tool usage, just give results\n"
                    "4. For time questions, ALWAYS use time_tool\n"
                    "5. For math, ALWAYS use calculator_tool\n"
                )
            )

            prompt_messages = [system_message] + messages[-3:]  # Last 3 messages only
            response = await model.ainvoke(prompt_messages)
            
            # Ensure response is AIMessage
            if not isinstance(response, AIMessage):
                response = AIMessage(content=str(response))
            
            # Clean response
            if response.content:
                response.content = self._clean_response(response.content)

            return {"messages": messages + [response]}

        async def call_tool(state: AgentState):
            messages = state["messages"]
            last_message = messages[-1]

            results = []

            for tool_call in last_message.tool_calls:
                result = await self.tool_executor.ainvoke(
                    {
                        "tool": tool_call["name"],
                        "tool_input": tool_call["args"],
                    }
                )
                results.append(
                    ToolMessage(
                        content=str(result),
                        tool_call_id=tool_call["id"],
                    )
                )

            return {"messages": messages + results}

        workflow.add_node("agent", call_agent)
        workflow.add_node("tool", call_tool)

        workflow.set_entry_point("agent")

        workflow.add_conditional_edges(
            "agent",
            should_continue,
            {
                "tool": "tool",
                END: END,
            },
        )

        workflow.add_edge("tool", "agent")

        return workflow.compile()
    
    def _clean_response(self, text: str) -> str:
        """Clean response text"""
        if not text:
            return ""
        
        # Basic cleanup
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def set_model(self, model_name: str):
        self.model_manager.current_model = model_name

    async def process_message(self, message: str, session_id: str = "default", file_info: Dict = None) -> Dict:
        """Process a message - SIMPLIFIED"""
        
        # Prepare message
        final_message = message
        if file_info:
            final_message = f"[File: {file_info.get('name', 'Unknown')}] {message}"
        
        # Save to memory
        self.memory_manager.add_message(session_id, "user", final_message)

        # Get recent history
        history = self.memory_manager.get_session_history(session_id, limit=3)

        # Convert to messages
        messages: List[Any] = []
        for msg in history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))

        # Run graph
        try:
            result = await asyncio.wait_for(
                self.graph.ainvoke({"messages": messages}),
                timeout=15.0
            )
        except asyncio.TimeoutError:
            return {
                "response": "Response timed out. Please try again.",
                "tools_used": [],
                "session_id": session_id,
            }

        final_messages = result["messages"]

        # Extract response
        final_response = None
        tools_used = []

        for msg in reversed(final_messages):
            if isinstance(msg, AIMessage):
                final_response = msg.content
                break

        # Extract tool usage
        for msg in final_messages:
            if isinstance(msg, AIMessage) and msg.tool_calls:
                for tool_call in msg.tool_calls:
                    tools_used.append({
                        "tool": tool_call["name"],
                        "input": tool_call["args"],
                    })

        # Store response
        if final_response:
            self.memory_manager.add_message(
                session_id,
                "assistant",
                final_response,
                {"tools_used": tools_used},
            )

        return {
            "response": final_response or "How can I help?",
            "tools_used": tools_used,
            "session_id": session_id,
        }

    async def stream_response(
        self, message: str, session_id: str = "default", file_info: Dict = None
    ) -> AsyncGenerator[str, None]:
        """Stream response - FASTER"""
        result = await self.process_message(message, session_id, file_info)
        response = result["response"]
        
        # Stream in larger chunks for speed
        words = response.split()
        chunk_size = 6
        
        for i in range(0, len(words), chunk_size):
            chunk = " ".join(words[i:i + chunk_size])
            if i + chunk_size < len(words):
                chunk += " "
            yield chunk
            await asyncio.sleep(0.01)  # Very fast