# Multi-Tenant AI SaaS Platform

A production-ready, cloud-based AI application that serves multiple companies (tenants) simultaneously. Each tenant has isolated data and AI services, enabling secure and scalable AI-powered features like document Q&A, chatbots, and analytics using RAG (Retrieval Augmented Generation).

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## 🎯 Purpose

This project demonstrates how to build a **secure, scalable AI system** for multiple companies in one application, solving common SaaS challenges:

- ✅ Sharing AI resources among multiple users without security risks
- ✅ Preventing one tenant from accessing another tenant's data
- ✅ Managing AI costs and performance efficiently
- ✅ Implementing RAG for document-based AI features

## ✨ Key Features

- 🔐 **Multi-tenant architecture** with complete data isolation
- 👤 **User authentication** per company (JWT-based)
- 📄 **Secure document storage** for each tenant
- 🤖 **AI-powered Q&A / Chatbot** using RAG with LLMs
- 🗂️ **Vector database support** (FAISS, Pinecone, Qdrant)
- 📊 **Document processing** (PDF, DOCX, TXT)
- 🚀 **Scalable FastAPI backend**
- 🐳 **Docker deployment** ready
- 📝 **Session-based chat** with history

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| **Language** | Python 3.10+ |
| **Backend** | FastAPI |
| **Database** | PostgreSQL |
| **AI/LLM** | OpenAI GPT-4, Anthropic Claude |
| **RAG Framework** | LangChain |
| **Vector DB** | FAISS (local), Pinecone, Qdrant |
| **Document Processing** | pypdf, pdfplumber, python-docx |
| **Embeddings** | OpenAI Ada-002, Sentence Transformers |
| **Authentication** | JWT (python-jose) |
| **Deployment** | Docker, Docker Compose |

## 🏗️ System Architecture

```
                +----------------------+
                |      Frontend        |
                |  (React / Web UI)   |
                +----------------------+
                          |
                          v
                 +-----------------+
                 |  API Gateway /  |
                 |  FastAPI Backend|
                 +-----------------+
                 | Multi-Tenant DB |
                 | (users & auth)  |
                 +-----------------+
                          |
           +--------------+----------------+
           |                               |
   +----------------+               +----------------+
   | Tenant A Vector|               | Tenant B Vector|
   | Database       |               | Database       |
   +----------------+               +----------------+
           |                               |
           v                               v
   +----------------+               +----------------+
   |    LLM Model   |               |    LLM Model   |
   |   (GPT-4 API)  |               |   (GPT-4 API)  |
   +----------------+               +----------------+
```

### Workflow

1. **User signs in** → System identifies the tenant
2. **Upload documents** → Stored per tenant with data isolation
3. **User asks a question** → AI queries the tenant's own vector DB
4. **LLM generates answer** → Returned only to that tenant
5. **Session tracking** → Chat history maintained per user

## 📁 Project Structure

```
multi-tenant-ai-saas/
│
├── Backend (FastAPI)
│   ├── main.py                 # FastAPI application & API routes
│   ├── auth.py                 # Authentication & authorization
│   ├── models.py               # Database models (SQLAlchemy)
│   ├── database.py             # Database connection & session
│   ├── config.py               # Configuration management
│   ├── pdf_processor.py        # Document processing & chunking
│   ├── embeddings.py           # Embedding generation
│   ├── vector_db.py            # Vector database management
│   ├── chat.py                 # LLM integration & RAG
│   ├── requirements.txt        # Python dependencies
│   ├── .env.example            # Environment variables template
│   ├── Dockerfile              # Docker container definition
│   ├── docker-compose.yml      # Multi-container orchestration
│   └── .env.docker             # Docker environment variables
│
├── Frontend (Next.js)
│   ├── app/
│   │   ├── login/              # Login page
│   │   ├── register/           # Registration page
│   │   └── dashboard/
│   │       ├── documents/      # Document management
│   │       └── chat/           # Chat interface with RAG
│   ├── components/             # React components
│   ├── contexts/               # React contexts (Auth)
│   ├── lib/                    # API client & utilities
│   ├── package.json            # Node dependencies
│   └── README.md               # Frontend documentation
│
├── uploads/                    # Document storage (per tenant)
├── faiss_indexes/              # FAISS vector indexes
├── logs/                       # Application logs
│
└── README.md                   # This file
```

## 🚀 Installation & Setup

### Prerequisites

- Python 3.10 or higher
- Node.js 18 or higher
- PostgreSQL 12+ (or use Docker)
- OpenAI API key or Anthropic API key
- Git

### Option 1: Local Installation

#### Backend Setup

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/multi-tenant-ai-saas.git
cd multi-tenant-ai-saas

# 2. Create virtual environment
python -m venv venv

# Linux / Mac
source venv/bin/activate

# Windows
venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment variables
cp .env.example .env

# Edit .env with your configuration
nano .env  # or use your preferred editor

# 5. Set up PostgreSQL database
# Create a database named 'multi_tenant_ai_saas'
createdb multi_tenant_ai_saas

# 6. Run the backend
uvicorn main:app --reload

# Backend will start at http://localhost:8000
```

#### Frontend Setup

```bash
# 1. Navigate to frontend directory
cd frontend

# 2. Install dependencies
npm install

# 3. Set up environment
cp .env.local.example .env.local
# Edit .env.local if needed (default: http://localhost:8000)

# 4. Run the frontend
npm run dev

# Frontend will start at http://localhost:3000
```

### Option 2: Docker Installation (Recommended)

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/multi-tenant-ai-saas.git
cd multi-tenant-ai-saas

# 2. Configure environment
cp .env.docker .env
# Edit .env with your API keys

# 3. Build and run backend with Docker Compose
docker-compose up -d

# 4. Run frontend (in a new terminal)
cd frontend
npm install
npm run dev

# Backend: http://localhost:8000
# Frontend: http://localhost:3000
```

### Environment Variables

Create a `.env` file with the following variables:

```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/multi_tenant_ai_saas

# JWT Authentication
SECRET_KEY=your-secret-key-change-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=30

# AI API Keys
OPENAI_API_KEY=sk-your-openai-api-key
ANTHROPIC_API_KEY=your-anthropic-api-key

# Vector Database (choose one)
VECTOR_DB_TYPE=faiss  # Options: faiss, pinecone, qdrant

# Application Settings
MAX_UPLOAD_SIZE=10485760  # 10MB
ALLOWED_FILE_TYPES=pdf,docx,txt
```

## 📖 API Usage Guide

### Access the Application

Once both backend and frontend are running:

- **Frontend UI**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs (Swagger)**: http://localhost:8000/docs
- **API Docs (ReDoc)**: http://localhost:8000/redoc

### Demo Credentials

For testing purposes, a demo account has been pre-configured:

- **Email**: `demo@example.com`
- **Password**: `demo123`
- **Tenant**: Demo Company

You can use these credentials to log in immediately, or register a new account to create your own tenant.

### Using the Web Interface

1. **Register**: Go to http://localhost:3000/register
   - Enter your email, name, password, and company name
   - Click "Create account"

2. **Login**: You'll be redirected to login
   - Enter your credentials
   - Access the dashboard

3. **Upload Documents**: 
   - Navigate to "Documents" tab
   - Drag & drop or click to upload PDF/DOCX/TXT files
   - Wait for processing to complete

4. **Chat with AI**:
   - Navigate to "Chat" tab
   - Toggle "Use RAG" for document-based Q&A
   - Ask questions about your documents
   - View sources and chat history

### API Endpoints (for developers)

### 1. Register a New User

```bash
curl -X POST "http://localhost:8000/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@company.com",
    "username": "John Doe",
    "password": "secure_password",
    "tenant_name": "Acme Corp"
  }'
```

**Response:**
```json
{
  "id": 1,
  "email": "user@company.com",
  "username": "John Doe",
  "tenant_id": 1,
  "is_active": true,
  "is_admin": false
}
```

### 2. Login & Get Access Token

```bash
curl -X POST "http://localhost:8000/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=user@company.com&password=secure_password"
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

### 3. Upload Document

```bash
curl -X POST "http://localhost:8000/upload" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "file=@document.pdf"
```

**Response:**
```json
{
  "id": 1,
  "filename": "document.pdf",
  "file_type": "pdf",
  "file_size": 524288,
  "is_processed": true,
  "chunk_count": 15
}
```

### 4. Ask a Question (RAG)

```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Summarize the main points of the document",
    "use_rag": true
  }'
```

**Response:**
```json
{
  "answer": "Based on the documents, the main points are...",
  "sources": [
    {
      "index": 1,
      "text": "Document excerpt...",
      "score": 0.89
    }
  ],
  "session_id": 1,
  "tokens_used": 450
}
```

### 5. List Documents

```bash
curl -X GET "http://localhost:8000/documents" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### 6. Get Chat Sessions

```bash
curl -X GET "http://localhost:8000/sessions" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

## 🔒 Security & Data Isolation

### Multi-Tenant Security Features

1. **Tenant Isolation**: Each tenant has a unique ID and isolated database records
2. **JWT Authentication**: All API endpoints require valid JWT tokens
3. **Authorization Checks**: Users can only access their tenant's data
4. **API Key Management**: Each tenant has a unique API key
5. **Separate Vector Databases**: Each tenant's embeddings are stored separately
6. **File Storage Isolation**: Documents stored in tenant-specific directories

### Best Practices Implemented

- ✅ Password hashing with bcrypt
- ✅ JWT token expiration
- ✅ SQL injection prevention (SQLAlchemy ORM)
- ✅ File size and type validation
- ✅ CORS protection
- ✅ Environment variable security
- ✅ Logging and monitoring

## 🧪 Testing

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html
```

## 📊 Monitoring & Logging

Logs are stored in the `logs/` directory with daily rotation:

```bash
# View logs
tail -f logs/app.log

# Docker logs
docker-compose logs -f app
```

## 🚀 Deployment

### Production Deployment Checklist

- [ ] Change `SECRET_KEY` to a strong random value
- [ ] Set `DEBUG=False` in production
- [ ] Use production-grade database (managed PostgreSQL)
- [ ] Configure proper CORS origins
- [ ] Set up SSL/TLS certificates
- [ ] Use managed vector database (Pinecone/Qdrant Cloud)
- [ ] Implement rate limiting
- [ ] Set up monitoring (Prometheus, Grafana)
- [ ] Configure backup strategy
- [ ] Use environment secrets management (AWS Secrets Manager, etc.)

### Deploy to Cloud Platforms

#### AWS (ECS/Fargate)
```bash
# Build and push Docker image
docker build -t multi-tenant-ai-saas .
docker tag multi-tenant-ai-saas:latest YOUR_ECR_REPO:latest
docker push YOUR_ECR_REPO:latest
```

#### Google Cloud Run
```bash
gcloud run deploy multi-tenant-ai-saas \
  --image gcr.io/YOUR_PROJECT/multi-tenant-ai-saas \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

## 🔄 Future Improvements

- [ ] Real-time chat interface with WebSockets
- [ ] Multi-language support
- [ ] Role-based access control (RBAC)
- [ ] Usage analytics dashboard
- [ ] AI cost optimization per tenant
- [ ] Support for more LLM providers (Gemini, etc.)
- [ ] Background task queue (Celery)
- [ ] Caching layer (Redis)
- [ ] API rate limiting per tenant
- [ ] Webhook support for events
- [ ] Mobile app (React Native)
- [ ] Advanced document preview
- [ ] Export chat history
- [ ] Team collaboration features

## 📚 Documentation

### API Documentation

Once the backend server is running, access the interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Frontend Documentation

See [frontend/README.md](frontend/README.md) for detailed frontend documentation.

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) - Modern web framework
- [LangChain](https://python.langchain.com/) - LLM application framework
- [OpenAI](https://openai.com/) - GPT models
- [Anthropic](https://www.anthropic.com/) - Claude models
- [FAISS](https://github.com/facebookresearch/faiss) - Vector similarity search

## 📧 Contact & Support

- **GitHub Issues**: [Create an issue](https://github.com/yourusername/multi-tenant-ai-saas/issues)
- **Email**: your.email@example.com
- **Documentation**: [Wiki](https://github.com/yourusername/multi-tenant-ai-saas/wiki)

---

**Built with ❤️ for the AI community**

⭐ If you find this project helpful, please give it a star!
