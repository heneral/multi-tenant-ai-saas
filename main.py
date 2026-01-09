"""
Multi-Tenant AI SaaS - Main FastAPI Application
"""
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import timedelta
import os
import shutil
from pathlib import Path
from pydantic import BaseModel
from loguru import logger

from config import settings
from database import get_db, init_db
from models import User, Tenant, Document, ChatSession, ChatMessage
from auth import (
    Token, UserCreate, UserResponse, UserLogin, TenantResponse,
    authenticate_user, create_access_token, get_current_active_user,
    create_user, verify_tenant_access
)
from pdf_processor import document_processor
from vector_db import vector_db_manager
from chat import get_chat_service

# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Multi-Tenant AI SaaS Platform with RAG capabilities"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logger.add("logs/app.log", rotation="1 day", retention="7 days", level="INFO")


# Pydantic models for requests/responses
class ChatRequest(BaseModel):
    question: str
    use_rag: bool = True
    session_id: Optional[int] = None


class ChatResponse(BaseModel):
    answer: str
    sources: Optional[List[dict]] = None
    session_id: int
    tokens_used: int


class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    file_size: int
    is_processed: bool
    chunk_count: int
    
    class Config:
        from_attributes = True


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    logger.info("Starting Multi-Tenant AI SaaS application")
    init_db()
    logger.info("Database initialized")


# Health check
@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "database": "connected",
        "vector_db": settings.VECTOR_DB_TYPE,
        "llm_provider": "openai" if settings.OPENAI_API_KEY else "none"
    }


# Authentication endpoints
@app.post("/register", response_model=UserResponse)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user and create tenant if needed"""
    try:
        user = create_user(db, user_data)
        
        # Create vector DB collection for new tenant
        try:
            vector_db_manager.create_tenant_collection(user.tenant_id)
            logger.info(f"Created vector collection for tenant {user.tenant_id}")
        except Exception as e:
            logger.warning(f"Vector collection may already exist: {e}")
        
        return user
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/token", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Login and get access token"""
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "tenant_id": user.tenant_id},
        expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_active_user)
):
    """Get current user information"""
    return current_user


@app.get("/tenant", response_model=TenantResponse)
async def get_tenant_info(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get current user's tenant information"""
    tenant = db.query(Tenant).filter(Tenant.id == current_user.tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return tenant


# Document upload endpoints
@app.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Upload and process a document for the current tenant
    """
    # Validate file type
    file_ext = file.filename.split('.')[-1].lower()
    if file_ext not in settings.allowed_file_types_list:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed. Allowed types: {settings.ALLOWED_FILE_TYPES}"
        )
    
    # Check file size
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning
    
    if file_size > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE / 1024 / 1024:.1f}MB"
        )
    
    try:
        # Create tenant-specific upload directory
        tenant_dir = Path(settings.UPLOAD_DIR) / f"tenant_{current_user.tenant_id}"
        tenant_dir.mkdir(parents=True, exist_ok=True)
        
        # Save file
        file_path = tenant_dir / file.filename
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Create document record
        document = Document(
            filename=file.filename,
            file_path=str(file_path),
            file_type=file_ext,
            file_size=file_size,
            tenant_id=current_user.tenant_id,
            uploaded_by=current_user.id,
            is_processed=False
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # Process document in background (in production, use Celery or similar)
        try:
            # Extract and chunk text
            processed = document_processor.process_document(
                str(file_path),
                file_ext,
                chunk_size=1000,
                chunk_overlap=200
            )
            
            # Prepare metadata for each chunk
            metadata_list = [
                {
                    "document_id": document.id,
                    "filename": file.filename,
                    "chunk_index": i,
                    "tenant_id": current_user.tenant_id
                }
                for i in range(len(processed["chunks"]))
            ]
            
            # Index in vector database
            vector_db_manager.index_documents(
                tenant_id=current_user.tenant_id,
                texts=processed["chunks"],
                metadata=metadata_list
            )
            
            # Update document status
            document.is_processed = True
            document.chunk_count = processed["chunk_count"]
            db.commit()
            db.refresh(document)
            
            logger.info(
                f"Document {document.id} processed: {document.chunk_count} chunks indexed"
            )
        
        except Exception as e:
            logger.error(f"Error processing document: {e}")
            document.is_processed = False
            db.commit()
            raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")
        
        return document
    
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents", response_model=List[DocumentResponse])
async def list_documents(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """List all documents for current tenant"""
    documents = db.query(Document).filter(
        Document.tenant_id == current_user.tenant_id
    ).order_by(Document.created_at.desc()).all()
    
    return documents


@app.delete("/documents/{document_id}")
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete a document"""
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.tenant_id == current_user.tenant_id
    ).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Delete file
    try:
        if os.path.exists(document.file_path):
            os.remove(document.file_path)
    except Exception as e:
        logger.error(f"Error deleting file: {e}")
    
    # Delete from database
    db.delete(document)
    db.commit()
    
    return {"status": "success", "message": "Document deleted"}


# Chat endpoints
@app.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Chat with AI - with or without RAG
    """
    try:
        # Get or create chat session
        if request.session_id:
            session = db.query(ChatSession).filter(
                ChatSession.id == request.session_id,
                ChatSession.user_id == current_user.id
            ).first()
            if not session:
                raise HTTPException(status_code=404, detail="Session not found")
        else:
            # Create new session
            session = ChatSession(
                user_id=current_user.id,
                tenant_id=current_user.tenant_id,
                session_name=f"Chat {request.question[:30]}..."
            )
            db.add(session)
            db.commit()
            db.refresh(session)
        
        # Get chat history
        history_messages = db.query(ChatMessage).filter(
            ChatMessage.session_id == session.id
        ).order_by(ChatMessage.created_at).all()
        
        chat_history = [
            {"role": msg.role, "content": msg.content}
            for msg in history_messages[-10:]  # Last 10 messages
        ]
        
        # Get chat service
        chat_service = get_chat_service("openai")
        
        # Generate response
        if request.use_rag:
            result = chat_service.chat_with_rag(
                tenant_id=current_user.tenant_id,
                user_question=request.question,
                chat_history=chat_history,
                top_k=5
            )
        else:
            result = chat_service.chat_without_rag(
                user_question=request.question,
                chat_history=chat_history
            )
        
        # Save messages
        user_message = ChatMessage(
            session_id=session.id,
            role="user",
            content=request.question
        )
        db.add(user_message)
        
        assistant_message = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=result["answer"],
            tokens_used=result["tokens_used"]
        )
        db.add(assistant_message)
        db.commit()
        
        return ChatResponse(
            answer=result["answer"],
            sources=result.get("sources"),
            session_id=session.id,
            tokens_used=result["tokens_used"]
        )
    
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/sessions")
async def create_session(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create a new empty chat session"""
    try:
        session = ChatSession(
            user_id=current_user.id,
            tenant_id=current_user.tenant_id,
            session_name="New Chat"
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        
        return {
            "id": session.id,
            "session_name": session.session_name,
            "created_at": session.created_at,
            "message_count": 0
        }
    except Exception as e:
        logger.error(f"Create session error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sessions")
async def list_sessions(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """List all chat sessions for current user"""
    sessions = db.query(ChatSession).filter(
        ChatSession.user_id == current_user.id
    ).order_by(ChatSession.created_at.desc()).all()
    
    return [
        {
            "id": session.id,
            "session_name": session.session_name,
            "created_at": session.created_at,
            "message_count": len(session.messages)
        }
        for session in sessions
    ]


@app.get("/sessions/{session_id}/messages")
async def get_session_messages(
    session_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get all messages in a chat session"""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.created_at).all()
    
    return [
        {
            "role": msg.role,
            "content": msg.content,
            "created_at": msg.created_at
        }
        for msg in messages
    ]


# Run with: uvicorn main:app --reload
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
