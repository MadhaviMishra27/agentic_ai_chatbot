# main.pyimport os
import json
import base64
import time
import os
from datetime import datetime
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from agent_system import AgentSystem

app = FastAPI(title="Lumina - Intelligent Task-Solving Agent")

# Create necessary directories
os.makedirs("uploads", exist_ok=True)
os.makedirs("static", exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")

class ConnectionManager:
    def __init__(self):
        self.active_connections = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

manager = ConnectionManager()

# Initialize agent system
agent_system = AgentSystem()

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Serve the main dashboard UI"""
    with open("static/index.html", "r") as f:
        html_content = f.read()
    return HTMLResponse(content=html_content)

@app.get("/api/models")
async def get_models():
    """Get available models"""
    return JSONResponse({
        "models": [
            {"id": "llama-3.1-8b-instant", "name": "LLaMA 3.1 8B", "provider": "Groq", "description": "Fastest"},
            {"id": "mixtral-8x7b-32768", "name": "Mixtral 8x7B", "provider": "Groq", "description": "Balanced"},
            {"id": "llama-3.3-70b-versatile", "name": "LLaMA 3.3 70B", "provider": "Groq", "description": "Most capable"}
        ]
    })

@app.get("/api/tools")
async def get_tools():
    """Get available tools"""
    return JSONResponse({
        "tools": [
            {"id": "calculator", "name": "Calculator", "description": "Mathematical calculations"},
            {"id": "search", "name": "Search", "description": "Find information"},
            {"id": "memory", "name": "Memory", "description": "Store and recall"},
            {"id": "time", "name": "Time", "description": "Get current time"},
            {"id": "file_processor", "name": "File Processor", "description": "Process files"}
        ]
    })

@app.get("/api/time")
async def get_current_time():
    """Direct API for getting current time"""
    current_time = datetime.now().strftime("%A, %B %d, %Y at %I:%M:%S %p")
    return JSONResponse({
        "time": current_time,
        "timestamp": time.time()
    })

@app.post("/api/chat")
async def chat_endpoint(request: Request):
    """Handle chat requests"""
    start_time = time.time()
    
    data = await request.json()
    message = data.get("message", "")
    model = data.get("model", "llama-3.1-8b-instant")
    session_id = data.get("session_id", "default")
    file_info = data.get("file", None)
    
    try:
        # Quick time response
        if "time" in message.lower() or "date" in message.lower():
            current_time = datetime.now().strftime("%A, %B %d, %Y at %I:%M:%S %p")
            return JSONResponse({
                "response": f"The current time is: {current_time}",
                "tools_used": [{"tool": "time", "input": {}}],
                "session_id": session_id,
                "response_time": f"{time.time() - start_time:.2f}s"
            })
        
        # Set model
        agent_system.set_model(model)
        
        # Process file if present
        processed_file_info = None
        if file_info:
            file_data = file_info.get("data", "")
            filename = file_info.get("name", "uploaded_file")
            
            if file_data:
                file_bytes = base64.b64decode(file_data)
                file_path = os.path.join("uploads", filename)
                with open(file_path, "wb") as f:
                    f.write(file_bytes)
                
                processed_file_info = {
                    "name": filename,
                    "path": file_path
                }
        
        # Process message
        response = await agent_system.process_message(
            message=message,
            session_id=session_id,
            file_info=processed_file_info
        )
        
        return JSONResponse({
            "response": response["response"],
            "tools_used": response.get("tools_used", []),
            "session_id": session_id,
            "response_time": f"{time.time() - start_time:.2f}s"
        })
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket for streaming responses"""
    await manager.connect(websocket)
    
    try:
        while True:
            data = await websocket.receive_json()
            message = data.get("message", "")
            model = data.get("model", "llama-3.1-8b-instant")
            session_id = data.get("session_id", "default")
            file_info = data.get("file", None)
            
            # Quick time response
            if "time" in message.lower() or "date" in message.lower():
                current_time = datetime.now().strftime("%A, %B %d, %Y at %I:%M:%S %p")
                await websocket.send_json({
                    "type": "chunk",
                    "content": f"The current time is: {current_time}"
                })
                await websocket.send_json({
                    "type": "complete",
                    "content": "[DONE]"
                })
                continue
            
            # Set model
            agent_system.set_model(model)
            
            # Process file if present
            processed_file_info = None
            if file_info:
                file_data = file_info.get("data", "")
                filename = file_info.get("name", "uploaded_file")
                
                if file_data:
                    try:
                        file_bytes = base64.b64decode(file_data)
                        file_path = os.path.join("uploads", filename)
                        with open(file_path, "wb") as f:
                            f.write(file_bytes)
                        
                        processed_file_info = {
                            "name": filename,
                            "path": file_path
                        }
                    except Exception as e:
                        await websocket.send_json({
                            "type": "error",
                            "content": f"Error processing file: {str(e)}"
                        })
            
            # Stream response
            async for chunk in agent_system.stream_response(
                message=message,
                session_id=session_id,
                file_info=processed_file_info
            ):
                await websocket.send_json({
                    "type": "chunk",
                    "content": chunk
                })
            
            await websocket.send_json({
                "type": "complete",
                "content": "[DONE]"
            })
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "content": str(e)
        })

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)