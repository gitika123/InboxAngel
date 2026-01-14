# Inbox Angel

> **The assistant who always has your back in your inbox.**

[![Devpost](https://img.shields.io/badge/Devpost-Submission-blue)](https://devpost.com/software/inbox-angel)
[![Cal Hacks 12.0](https://img.shields.io/badge/Cal%20Hacks-12.0-purple)](https://devpost.com/software/inbox-angel)

Inbox Angel is an email platform with an integrated AI assistant that can answer any question you have about your emails instantly, conversationally, and with direct citations. Whether you're a student managing assignments, a parent juggling bills, or a senior navigating medical care, Inbox Angel is your always-on, always-calm, question-answering guide to your email life.

## 🌟 Inspiration

Like most of us, we've all felt lost in our inbox at the absolute worst moments. After a hospital visit, you might get a flurry of follow-ups, appointment reminders, and hard-to-understand after-care instructions. When something really matters like finding feedback or medical reports, you end up scrolling endlessly, only to feel even more stressed and anxious.

There were times a deadline crept up like a bill due today, a school form needed signed, or a meeting suddenly appearing in a wall of unread notifications. The pain point was always the same: with so many emails, the important stuff slipped through the cracks.

**Inbox Angel is for anyone who knows that gut-churning feeling of missing something critical in their life's digital flood.**

## ✨ What It Does

Instead of users having to manually scroll, open, and interpret each email, our built-in assistant uses state-of-the-art natural language understanding to:

- **Parse and understand** all emails and conversation threads
- **Answer questions instantly** — like "What's due today?", "Did my doctor reply?", or "Are there any important deadlines coming up?"
- **Provide precise, on-demand answers** with references to the exact emails, saving users from digital overload and missed information

### Example Use Cases

**Student Scenario**: A student receives dozens of emails across classes about assignments, results, and reminders. They can simply ask, *"What homeworks and assignments are due today?"* Inbox Angel's assistant surfaces the deadlines and even points back to the original mails all in seconds.

**Medical Scenario**: After a hospital visit, you can ask *"What did the doctor say about my follow-up?"* and get instant answers with citations to the exact email.

**Parent Scenario**: Ask *"Are there any bills due this week?"* and get a clear summary of upcoming payments with direct links to the relevant emails.

## 🏗️ How We Built It

We architected Inbox Angel with a focus on simplicity for users and maximum flexibility for innovation:

### Tech Stack

- **Frontend**: TypeScript + React 18 with Vite, Tailwind CSS, and shadcn/ui components
- **Backend**: Python + FastAPI for RESTful API endpoints
- **Database**: PostgreSQL with custom schema for email threads and messages
- **AI Inference Engine**: [Groq](https://groq.com/) - Industry-leading inferencing speed and reliability
- **AI Memory Management**: [Letta](https://letta.ai/) - High-fidelity memory for contextual awareness and conversational memory
- **Deployment**: Docker Compose with Nginx reverse proxy

### Architecture

```
┌─────────────┐
│   Browser   │
│  (React UI) │
└──────┬──────┘
       │
       ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Nginx     │────▶│  FastAPI    │────▶│ PostgreSQL  │
│  (Port 5173)│     │  (Port 8000)│     │  (Port 5432)│
└─────────────┘     └──────┬──────┘     └─────────────┘
                           │
                           ├──▶ Groq API (Inference)
                           └──▶ Letta API (Memory)
```

### Key Features

- **Conversational Assistant**: Blending Groq's language skills with Letta's memory, users can interact with their inbox as if chatting with a helpful friend
- **Email Database**: Custom database populated with threaded conversations, messages from schools, family, doctors, banks, and more
- **Real-time Q&A**: Instant query answering across thousands of emails with validated efficiency and scalability
- **Direct Citations**: Every answer includes references to the exact emails, making it easy to verify and follow up

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- API Keys:
  - [Groq API Key](https://console.groq.com/)
  - [Letta API Key](https://letta.ai/)

### Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/gitika123/InboxAngel.git
   cd InboxAngel
   ```

2. **Create environment file**:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and add your API keys:
   ```env
   LETTA_API_KEY=your_letta_api_key_here
   GROQ_API_KEY=your_groq_api_key_here
   ```

3. **Start the application**:
   ```bash
   docker compose up --build
   ```

4. **Access the UI**:
   Navigate to `http://localhost:5173?user_email=you@example.com`

### Local Development

#### Backend (API)

```bash
cd api
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

#### Frontend (UI)

```bash
cd ui
npm install
npm run dev
```

## 📁 Project Structure

```
InboxAngel/
├── api/                    # FastAPI backend
│   ├── main.py            # API endpoints
│   ├── groq_planner.py    # Groq integration
│   ├── letta/             # Letta agent integration
│   ├── tools/             # Email search tools
│   └── requirements.txt
├── ui/                     # React frontend
│   ├── src/
│   │   ├── components/    # React components
│   │   ├── lib/          # Utilities & API client
│   │   └── types/        # TypeScript types
│   └── package.json
├── db/                     # Database schema
│   └── schema.sql
├── scripts/                # Data ingestion scripts
├── fixtures/               # Sample email data
├── docker-compose.yml      # Container orchestration
└── README.md
```

## 🎯 Features

### Email Management
- 📧 Gmail-style interface with thread and message views
- 🔍 Full-text search across email subjects and bodies
- 📱 Responsive design - works on desktop, tablet, and mobile
- 🎨 Modern dark-themed UI

### AI Assistant
- 💬 Natural language queries about your emails
- 📝 Markdown-formatted responses with citations
- 🔗 Clickable links to source messages
- 💭 Conversational memory and context awareness
- ⚡ Near-instant response times
- 🔊 Browser-based text-to-speech for responses

### Search & Discovery
- 🔎 Hybrid search (fuzzy matching + substring search)
- 📊 Filter by unread status
- ⏰ Sort by date and relevance
- 🎯 Direct navigation to relevant messages

## 🏆 Accomplishments

- ✅ **End-to-end working demo**: Fully functional prototype that can answer complex user queries about email threads, with direct citations for every answer
- ✅ **Groq + Letta integration**: Successfully blended Groq inferencing and Letta retrieval APIs for advanced conversational assistant functionality
- ✅ **Universal user experience**: Intuitive mail client interface approachable by users of any age or tech background
- ✅ **Real-time Q&A**: Achieved instant query answering across thousands of mails validating our system's efficiency and scalability
- ✅ **Hackathon pace**: Built and refined the entire project within a highly time-constrained weekend

## 🎓 What We Learned

- **Conversational context is hard**: Handling nuanced follow-ups, ambiguous questions, and "real human" conversation isn't solved by keyword search. True AI assistance requires context, memory, and tone.
- **APIs are not one-size-fits-all**: Integrating advanced APIs (Groq, Letta) takes deep experimentation, especially when managing state, request volume, and blending outputs for conversational tasks.
- **Accessibility matters**: Features like voice support, readable UI, and natural interaction dramatically widen who can benefit from digital tools.
- **Performance tuning pays off**: Fast response times are essential for user satisfaction. Caching strategies and batch retrievals can bring response time down significantly.

## 🔮 What's Next

**Future Scope**: We plan to add voice-based interactions, speech-to-text for queries and enhanced text-to-speech for responses. This will make Inbox Angel more natural and accessible, especially for older adults, visually impaired users, and anyone who just wants a hands-free, real conversation with their email.

## 📚 Documentation

- [Deployment Guide](./DEPLOYMENT.md) - Detailed deployment instructions
- [UI README](./ui/README.md) - Frontend development guide
- [UI Quickstart](./ui/QUICKSTART.md) - Quick start for UI development

## 👥 Team

- **Gitika Rath** - [GitHub](https://github.com/gitika123)
- **Aldridge Fonseca**

## 🙏 Acknowledgments

- **Cal Hacks 12.0** - Hackathon organizers
- **Groq** - For providing fast inference capabilities
- **Letta** - For enabling conversational memory and context

---

**Built with ❤️ at Cal Hacks 12.0**

For more details, check out our [Devpost submission](https://devpost.com/software/inbox-angel).
