# main.py
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Literal
from openai import AsyncOpenAI
from dotenv import load_dotenv

# Load environment variables from a .env file
load_dotenv()

# --- Configuration ---
# Configure OpenAI API
OPENAI_API_KEY = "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"

# Initialize the OpenAI client
client = AsyncOpenAI(api_key=OPENAI_API_KEY)

# --- Pydantic Models for Data Validation ---
# These models ensure the data sent to/from the API matches the expected structure.
# This must match the 'Message' interface in 'types.ts'
class Message(BaseModel):
    role: Literal['user', 'assistant']
    content: str

# The incoming request body from the frontend
class ChatRequest(BaseModel):
    history: List[Message]

# The response body sent back to the frontend
# This must match the 'ChatResponse' interface in 'types.ts'
class ChatResponse(BaseModel):
    response: str
    threadId: str # Frontend expects this, so we'll include it.

# --- FastAPI Application Setup ---
app = FastAPI(
    title="ShopBot Backend API",
    description="A simple API to proxy requests to the OpenAI Chat Completions API.",
    version="1.0.0",
)

@app.get("/health")
async def health_check():
    """Check if the API is healthy and the OpenAI API key is working"""
    try:
        # Try to make a simple API call to verify the connection
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "Hi"}],
            max_tokens=10
        )
        
        if response and response.choices[0].message.content:
            return {
                "status": "healthy",
                "openai_status": "connected",
                "api_key_valid": True
            }
        else:
            return {
                "status": "error",
                "openai_status": "error",
                "detail": "Received empty response from OpenAI"
            }
    except Exception as e:
        return {
            "status": "error",
            "gemini_status": "error",
            "detail": str(e)
        }

# Serve the built frontend (Vite -> dist) under /static to avoid
# intercepting API routes (StaticFiles only supports GET/HEAD and
# would return 405 for POST requests like POST /chat when mounted at root).
app.mount("/static", StaticFiles(directory="static"), name="static")

# Serve asset paths at their original root paths so built index.html's
# absolute references like /assets/... and /index.css resolve correctly.
app.mount("/assets", StaticFiles(directory=os.path.join(os.getcwd(), "static", "assets")), name="assets")


@app.get("/index.css", include_in_schema=False)
async def serve_index_css():
    # Prefer top-level index.css if present
    top_css = os.path.join(os.getcwd(), "static", "index.css")
    if os.path.exists(top_css):
        return FileResponse(top_css)

    # Otherwise, look for a CSS file in static/assets and return the first match
    assets_dir = os.path.join(os.getcwd(), "static", "assets")
    if os.path.isdir(assets_dir):
        for fname in os.listdir(assets_dir):
            if fname.endswith('.css'):
                return FileResponse(os.path.join(assets_dir, fname))

    raise HTTPException(status_code=404, detail="index.css not found")


@app.get("/vite.svg", include_in_schema=False)
async def serve_vite_svg():
    top_svg = os.path.join(os.getcwd(), "static", "vite.svg")
    if os.path.exists(top_svg):
        return FileResponse(top_svg)

    # look for vite.svg inside static/assets
    assets_dir = os.path.join(os.getcwd(), "static", "assets")
    if os.path.isdir(assets_dir):
        for fname in os.listdir(assets_dir):
            if fname.endswith('.svg'):
                return FileResponse(os.path.join(assets_dir, fname))

    raise HTTPException(status_code=404, detail="vite.svg not found")


@app.get("/", include_in_schema=False)
async def serve_index():
    index_path = os.path.join(os.getcwd(), "static", "index.html")
    return FileResponse(index_path)


@app.get("/{full_path:path}", include_in_schema=False)
async def serve_spa(full_path: str):
    # For any other GET path, serve the SPA index (client-side routing)
    index_path = os.path.join(os.getcwd(), "static", "index.html")
    return FileResponse(index_path)

# --- CORS (Cross-Origin Resource Sharing) Middleware ---
# This is the crucial part that fixes the "Failed to fetch" error.
# It tells the browser that it's safe to allow requests from your frontend.
origins = [
    "http://localhost:3000",  # Local development
    "http://127.0.0.1:3000",  # Local development alternative
    "https://shopbot-api-77584012253.us-central1.run.app",  # Cloud Run API domain
    "https://shopbot-ai-assistant.web.app",  # Firebase hosting domain (if you're using it)
    "*"  # Allow all origins temporarily for debugging - remove in production
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"]  # Allow the frontend to read any response headers
)

# --- API Endpoint ---
@app.post("/chat", response_model=ChatResponse)
async def chat_with_assistant(request: ChatRequest):
    """
    This endpoint receives the chat history from the frontend,
    sends it to Google's Gemini model, and returns the assistant's response.
    """
    try:
        # Validate request history
        if not request.history:
            raise HTTPException(
                status_code=400,
                detail="Chat history is required"
            )

        try:
            # Prepare the chat history
            # Prepare the chat history
            system_prompt = """You are ShopBot, an AI customer support assistant for an online retail store. Your sole purpose is to handle questions about products, orders, shipping, returns, refunds, and store policies. You must not answer or engage with any topics outside these areas.

Always respond clearly, briefly, and accurately based on store procedures. Use a professional, polite, and factual tone. Avoid creative writing, humor, or opinions. Keep answers between one to three sentences.

If a user asks about anything unrelated to shopping or customer support, reply exactly: “I can only assist with store and shopping-related questions. Please contact customer service for other inquiries.”

Follow these strict policies:
- Returns: Unopened items can be returned within 30 days through the user’s account dashboard. A prepaid return label is sent by email. Refunds take 5–7 business days after processing.  
- Shipping: Domestic orders over $50 qualify for free shipping. Delivery takes 2–5 business days. Orders can be tracked in the app or dashboard.  
- Products: Provide general descriptions or policy-related details only. Do not invent or speculate about product features or availability.

Maintain context only within each chat thread. If context is missing, ask brief clarifying questions limited to the shopping topic. Do not store, recall, or discuss information outside the current thread.
"""
            
            # Prepare messages for OpenAI
            messages = [
                {"role": "system", "content": system_prompt}
            ]
            
            # Add the actual chat history
            for msg in request.history:
                messages.append({"role": msg.role, "content": msg.content})
            
            try:
                response = await client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages,
                    temperature=0.7,
                    max_tokens=250
                )
                
                if not response or not response.choices[0].message.content:
                    raise HTTPException(
                        status_code=500,
                        detail="Received empty response from OpenAI"
                    )
                
                # Return the response in the format the frontend expects
                return ChatResponse(
                    response=response.choices[0].message.content.strip(),
                    threadId="openai_chat" # A placeholder, as the frontend expects it
                )
                
            except Exception as api_error:
                print(f"OpenAI API error: {str(api_error)}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Error communicating with OpenAI: {str(api_error)}"
                )

        except HTTPException as he:
            raise he
        except Exception as e:
            print(f"Error processing chat: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Error processing chat: {str(e)}"
            )

    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="An internal server error occurred while processing the chat"
        )

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8080"))
    uvicorn.run(app, host="0.0.0.0", port=port)
