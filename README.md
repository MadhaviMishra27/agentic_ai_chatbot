✨ Lumina - Intelligent Task-Solving AI Agent

Lumina is an intelligent AI agent system that can use various tools to solve complex tasks, featuring real-time chat, file processing, memory management, and a beautiful modern UI.

🚀 Features
🤖 Core Capabilities
Multi-Model Support: Switch between LLaMA 3.1 8B, Mixtral 8x7B, and LLaMA 3.3 70B

Tool Integration: Calculator, web search, memory management, time/date, file processing

Conversation Memory: Maintains session history with automatic summarization

Real-time Streaming: WebSocket-based response streaming with typing indicators

File Processing: Upload and process text, PDF, images, and documents

## UI Preview

![Lumina UI](C:\Users\91739\OneDrive\Desktop\MY_PROJECTS\task_agent\images\image.png)

🎨 Modern UI
Responsive Design: Works on desktop and mobile
Real-time Status: Connection status with visual indicators
File Preview: Visual file attachment with preview
Model Switching: Easy toggle between different AI models
Tool Indicators: Visual badges for available tools

⚙️ Technical Features
LangGraph Workflow: Stateful agent execution with tool calling
WebSocket Support: Real-time bidirectional communication
Caching System: Response caching for faster replies
Session Management: Isolated conversation sessions
Error Recovery: Automatic reconnection and fallback mechanisms


🛠️ Installation
1. Clone the Repository
bash
git clone <your-repo-url>
cd lumina-agent
2. Create Virtual Environment
bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
3. Install Dependencies
bash
pip install -r requirements.txt
4. Set Up Environment Variables
Create a .env file in the root directory:

env
GROQ_API_KEY=your_groq_api_key_here
Get your Groq API key from: https://console.groq.com/keys

🏃‍♂️ Running the Application
Start the Server
bash
python main.py
Or with custom host/port:

bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
Access the Web Interface
Open your browser and navigate to:

text
http://localhost:8000
📁 Project Structure
text
lumina-agent/
├── main.py                 # FastAPI server & WebSocket endpoints
├── agent_system.py         # LangGraph agent workflow
├── models.py              # Model manager with caching
├── tools.py               # Tool implementations
├── memory.py              # Conversation memory manager
├── static/
│   ├── index.html         # Main web interface
│   ├── style.css          # Styles (alternative)
│   └── script.js          # JavaScript (alternative)
├── uploads/               # File upload directory
└── .env                   # Environment variables
🔧 Configuration
Available Models
llama-3.1-8b-instant: Fastest model for quick responses

mixtral-8x7b-32768: Balanced model with large context

llama-3.3-70b-versatile: Most capable for complex reasoning

Tool Configuration
Modify tools.py to add or customize tools:

python
@tool
def new_tool(query: str) -> str:
    """Description of your new tool"""
    return "Tool implementation"
🧪 Usage Examples
Basic Chat
text
User: What's 15% of 200?
Lumina: Calculation result: 30.0
Time Queries
text
User: What time is it?
Lumina: Current time: Monday, December 27, 2024 at 02:30:15 PM
File Processing
Click the + button to attach a file

Supported formats: .txt, .pdf, .doc, .docx, .jpg, .png, .csv, .json

Maximum file size: 5MB

Memory Features
text
User: Remember that Alice likes chocolate
Lumina: Stored 'Alice' in memory.

User: What do we know about Alice?
Lumina: Memory: 'Alice' = likes chocolate
🔌 API Endpoints
REST API
GET / - Web interface

GET /api/models - List available models

GET /api/tools - List available tools

GET /api/time - Get current time

POST /api/chat - Chat endpoint

WebSocket
ws://localhost:8000/ws - Real-time chat streaming

⚡ Performance Tips
Use LLaMA 3.1 8B for fastest responses

Enable caching in models.py for common queries

Limit session history in memory.py if memory usage is high

Use WebSocket for real-time streaming instead of HTTP

🔒 Security Notes
File Uploads: Files are saved locally in uploads/ directory

API Keys: Store API keys in .env file, never commit to Git

Memory: Session data is stored in memory, not persisted to disk

Input Validation: Always validate and sanitize user inputs

📚 Dependencies
Core Dependencies
FastAPI: Web framework
LangChain/LangGraph: AI agent framework
LangChain-Groq: Groq model integration
Pydantic: Data validation
Websockets: Real-time communication

Development
Uvicorn: ASGI server

Python-dotenv: Environment management

Pytz: Timezone handling
📄 License
This project is licensed under the MIT License - see the LICENSE file for details.

🙏 Acknowledgments
LangChain/LangGraph team for the excellent agent framework

Groq for providing fast LLM inference

FastAPI for the high-performance web framework


Made with ❤️ by the Lumina Team

"Intelligence augmented by tools, delivered with elegance."