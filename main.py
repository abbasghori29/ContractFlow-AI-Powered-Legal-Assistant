"""
Main FastAPI application entry point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.core.config import settings
from app.api.v1 import api_router
from app.core.database import engine, Base
import os

# Create database tables (in production, use Alembic migrations)
# Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="API for analyzing contracts with version control and thread management",
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router, prefix=settings.API_V1_STR)

# Mount static files
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "docs": "/docs",
        "api": settings.API_V1_STR,
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


# Frontend routes - serve HTML files without .html extension
@app.get("/auth")
async def auth_page():
    """Serve authentication page"""
    auth_file = os.path.join(os.path.dirname(__file__), "static", "auth.html")
    if os.path.exists(auth_file):
        return FileResponse(auth_file)
    raise FileNotFoundError("auth.html not found")


@app.get("/chat")
async def chat_page():
    """Serve chat/contract analysis page"""
    chat_file = os.path.join(os.path.dirname(__file__), "static", "chat.html")
    if os.path.exists(chat_file):
        return FileResponse(chat_file)
    raise FileNotFoundError("chat.html not found")


@app.get("/login")
async def login_redirect():
    """Redirect /login to /auth"""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/auth")


@app.get("/signup")
async def signup_redirect():
    """Redirect /signup to /auth"""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/auth")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)

