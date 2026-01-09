# Multi-Tenant AI SaaS - Quick Start Guide

## 🚀 Quick Setup

### Step 1: Backend Setup

```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Start backend
uvicorn main:app --reload
```

Backend will run on: **http://localhost:8000**

### Step 2: Frontend Setup

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Create environment file
cp .env.local.example .env.local

# Start frontend
npm run dev
```

Frontend will run on: **http://localhost:3000**

## 📋 Common Issues & Solutions

### Issue: "Cannot find module" errors

**Solution:** Make sure to install dependencies:
```bash
cd frontend
npm install
```

### Issue: Backend connection errors

**Solution:** 
1. Make sure backend is running on http://localhost:8000
2. Check .env.local has correct API URL:
   ```
   NEXT_PUBLIC_API_URL=http://localhost:8000
   ```

### Issue: Database connection errors

**Solution:**
1. Make sure PostgreSQL is installed and running
2. Create database: `createdb multi_tenant_ai_saas`
3. Update DATABASE_URL in .env

### Issue: Missing API keys

**Solution:**
Add your OpenAI API key to .env:
```
OPENAI_API_KEY=sk-your-api-key-here
```

## 🎯 Testing the Application

1. **Start Backend:**
   ```bash
   uvicorn main:app --reload
   ```

2. **Start Frontend (new terminal):**
   ```bash
   cd frontend
   npm run dev
   ```

3. **Open Browser:**
   - Go to http://localhost:3000
   - **Demo Account (already created):**
     - Email: `demo@example.com`
     - Password: `demo123`
   - Or register a new account
   - Upload a document
   - Start chatting!

## 📚 API Documentation

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

## 🐳 Docker Quick Start

```bash
# Start backend with Docker
docker-compose up -d

# Start frontend
cd frontend
npm install
npm run dev
```

## 💡 Tips

- Use RAG toggle in chat for document-based Q&A
- Upload PDF, DOCX, or TXT files (max 10MB)
- Create multiple chat sessions
- Each company (tenant) has isolated data

## 🆘 Need Help?

Check the full documentation:
- [Main README](README.md)
- [Frontend README](frontend/README.md)
- [API Docs](http://localhost:8000/docs) (when backend is running)
