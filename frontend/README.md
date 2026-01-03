# Multi-Tenant AI SaaS - Frontend

Next.js 14 frontend application for the Multi-Tenant AI SaaS platform.

## Features

- 🔐 User authentication (login/register)
- 📄 Document upload with drag & drop
- 🤖 AI-powered chat with RAG
- 💬 Session-based conversations
- 🎨 Modern UI with Tailwind CSS
- 📱 Responsive design

## Getting Started

### Prerequisites

- Node.js 18+ 
- npm or yarn
- Running backend API (see main README)

### Installation

```bash
# Install dependencies
npm install

# Create environment file
cp .env.local.example .env.local

# Edit .env.local and set your API URL
# NEXT_PUBLIC_API_URL=http://localhost:8000

# Run development server
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### Build for Production

```bash
# Build the application
npm run build

# Start production server
npm start
```

## Project Structure

```
frontend/
├── app/
│   ├── page.tsx                    # Home/redirect page
│   ├── layout.tsx                  # Root layout
│   ├── globals.css                 # Global styles
│   ├── login/                      # Login page
│   ├── register/                   # Register page
│   └── dashboard/
│       ├── layout.tsx              # Dashboard layout
│       ├── documents/              # Document management
│       └── chat/                   # Chat interface
├── components/
│   ├── ProtectedRoute.tsx          # Auth guard
│   └── DashboardLayout.tsx         # Dashboard UI
├── contexts/
│   └── AuthContext.tsx             # Auth state management
├── lib/
│   └── api.ts                      # API client
└── package.json
```

## Key Technologies

- **Next.js 14** - React framework with App Router
- **TypeScript** - Type safety
- **Tailwind CSS** - Utility-first styling
- **React Dropzone** - File uploads
- **React Markdown** - Markdown rendering
- **Axios** - HTTP client
- **React Hot Toast** - Notifications
- **Lucide React** - Icons

## Environment Variables

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm start` - Start production server
- `npm run lint` - Run ESLint

## Features Guide

### Authentication
- Register with email, name, password, and company name
- Login with email and password
- JWT token-based authentication
- Automatic logout on 401 errors

### Document Management
- Drag & drop file upload
- Support for PDF, DOCX, TXT
- File size limit: 10MB
- Automatic processing and chunking
- View all uploaded documents
- Delete documents

### AI Chat
- Create new chat sessions
- Toggle RAG on/off
- Real-time responses
- Markdown support in responses
- Session history
- Document-based Q&A with RAG

## License

MIT
