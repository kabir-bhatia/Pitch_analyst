# FastAPI is a Python library that turns your code into a web server
# Instead of running your script directly, FastAPI makes it listen for requests
# from the browser and respond to them
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from google import genai
from googlesearch import search
import pypdf
import json
import os
import io

# This creates your web server — think of it like client = genai.Client()
# but instead of connecting to Gemini, it creates a local server
app = FastAPI()

# CORS = Cross Origin Resource Sharing
# By default browsers BLOCK your HTML file from talking to your Python server
# This middleware tells the server "allow requests from anywhere"
# Without this, your frontend and backend cannot communicate
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def serve_frontend():
    with open("frontend.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

# ─── Gemini Setup (same as before) ───────────────────────────────
client = genai.Client()

# ─── Tool Functions (same as before) ─────────────────────────────
def read_file(filepath: str) -> str:
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return f"Error: File '{filepath}' not found"
    except Exception as e:
        return f"Error reading file: {e}"

def read_pdf(filepath: str) -> str:
    try:
        reader = pypdf.PdfReader(filepath)
        text = "\n".join([page.extract_text() for page in reader.pages])
        if not text.strip():
            return "Error: PDF appears to be empty or scanned (no extractable text)"
        return text
    except FileNotFoundError:
        return f"Error: File '{filepath}' not found"
    except Exception as e:
        return f"Error reading PDF: {e}"

def read_pdf_from_bytes(file_bytes: bytes) -> str:
    # This version reads a PDF from memory (bytes) instead of from disk
    # When user uploads a file from browser, it arrives as bytes not a filepath
    # io.BytesIO wraps the raw bytes so pypdf can read it like a file
    try:
        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        text = "\n".join([page.extract_text() for page in reader.pages])
        if not text.strip():
            return "Error: PDF appears to be empty or scanned"
        return text
    except Exception as e:
        return f"Error reading PDF: {e}"

def search_web(query: str) -> str:
    try:
        results = list(search(query, num_results=5))
        return "\n".join(results)
    except Exception as e:
        return f"Search failed: {e}"

# ─── Tool Declarations (same as before) ──────────────────────────
tools = [
    genai.types.Tool(
        function_declarations=[
            genai.types.FunctionDeclaration(
                name="search_web",
                description="Searches the internet for current information. Use this to research competitors, market size, or validate claims in a pitch.",
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "search query e.g. 'JEE NEET edtech competitors India 2024'"
                        }
                    },
                    "required": ["query"]
                }
            )
        ]
    )
]

SYSTEM_PROMPT = """You are an expert startup pitch analyst with experience evaluating pitches at top Indian startup competitions.

When asked to analyze a pitch, use search_web to research the competitive landscape, then return your feedback in this exact JSON format and nothing else:

{
  "startup_name": "name here",
  "scores": {
    "problem_clarity": 0,
    "solution_differentiation": 0,
    "market_size": 0,
    "team_fit": 0,
    "traction": 0,
    "overall": 0
  },
  "competitors_found": ["competitor 1", "competitor 2"],
  "strengths": ["point 1", "point 2"],
  "improvements": ["point 1", "point 2", "point 3"],
  "investor_verdict": "one sentence verdict"
}

Score each category from 1-10. Be honest and critical — founders need real feedback, not flattery."""

# ─── Tool Router (same as before) ────────────────────────────────
def handle_tool_call(fn_name, fn_args):
    print(f"  [calling tool: {fn_name}({dict(fn_args)})]")
    if fn_name == "search_web":
        result = search_web(fn_args["query"])
    else:
        result = "unknown tool"
    print(f"  [tool result preview: {str(result)[:100]}...]")
    return result

# ─── In-memory chat session ───────────────────────────────────────
# In the terminal version, chat was a global variable and stayed alive
# In a web server, we need to store the chat session somewhere
# This dictionary holds chat sessions — one per user (identified by session_id)
# For now we use one fixed session_id "default" since it's single user
chat_sessions = {}

def get_chat(session_id="default"):
    # If a chat session doesn't exist yet, create one
    # If it already exists, return the existing one (so history is preserved)
    if session_id not in chat_sessions:
        chat_sessions[session_id] = client.chats.create(
            model="gemini-2.5-flash",
            config=genai.types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=tools
            )
        )
    return chat_sessions[session_id]

# ─── API Routes ───────────────────────────────────────────────────
# A "route" is a URL that your server listens on
# When browser sends a request to that URL, the function below it runs
# @app.post("/chat") means: when browser POSTs to /chat, run this function

@app.post("/chat")
async def chat_endpoint(
    message: str = Form(...),        # text message from the chat box
    file: UploadFile = None          # optional file upload (pdf or txt)
):
    # This is the main endpoint — browser sends message + optional file here
    # Form(...) means this field is required, comes from HTML form data
    
    chat = get_chat()
    
    # If user uploaded a file, read its contents and prepend to message
    file_content = ""
    if file and file.filename:
        file_bytes = await file.read()  # read file as bytes from the upload
        
        if file.filename.endswith(".pdf"):
            file_content = read_pdf_from_bytes(file_bytes)
        else:
            # For txt files, decode bytes to string
            file_content = file_bytes.decode("utf-8", errors="ignore")
        
        # We inject the file content directly into the message
        # so the AI sees both the user's question AND the file contents
        # This is simpler than saving to disk and using read_file tool
        full_message = f"Analyze this pitch:\n\n{file_content}\n\nUser note: {message}"
    else:
        full_message = message

    # Send message to Gemini and handle tool calls — same loop as before
    response = chat.send_message(full_message)

    while True:
        tool_called = False
        for part in response.candidates[0].content.parts:
            if hasattr(part, "function_call") and part.function_call:
                fn = part.function_call
                tool_result = handle_tool_call(fn.name, fn.args)
                tool_called = True
                response = chat.send_message(
                    genai.types.Part.from_function_response(
                        name=fn.name,
                        response={"result": tool_result}
                    )
                )
                break
        if not tool_called:
            break

    # Send the response back to the browser as JSON
    # The browser's JavaScript will read response.reply and display it
    return {"reply": response.text}


@app.post("/reset")
async def reset():
    # Clears the chat session so user can start fresh
    if "default" in chat_sessions:
        del chat_sessions["default"]
    return {"status": "reset"}