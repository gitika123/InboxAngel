# Email Voice Assistant - UI

A modern, responsive web interface for the Email Voice Assistant, built with React, TypeScript, and Tailwind CSS.

## Features

- 📧 **Gmail-style interface** with thread and message views
- 🤖 **AI Assistant** powered by your backend API
- 🔍 **Email search** with instant results
- 📱 **Responsive design** - works on desktop, tablet, and mobile
- 🎨 **Dark mode** with elegant UI components
- ⚡ **Real-time updates** with React Query caching
- 🔔 **Toast notifications** for user feedback

## Tech Stack

- **Framework**: React 18 + TypeScript
- **Build Tool**: Vite
- **Styling**: Tailwind CSS + shadcn/ui components
- **State Management**: TanStack Query (React Query)
- **Icons**: Lucide React
- **Markdown**: react-markdown

## Getting Started

### Prerequisites

- Node.js 18+ (for local development)
- Docker & Docker Compose (for containerized deployment)
- The Email Voice Assistant API running on port 8000

### Local Development

1. **Install dependencies**:
   ```bash
   npm install
   ```

2. **Create environment file** (optional):
   ```bash
   cp .env.example .env
   ```
   Edit `.env` to set `VITE_API_BASE` if your API is not on `http://localhost:8000`.

3. **Start development server**:
   ```bash
   npm run dev
   ```

4. **Open in browser**:
   Navigate to `http://localhost:5173`

5. **Set user email**:
   Add `?user_email=your@email.com` to the URL, or use the input in the header.

### Docker Deployment

1. **Build and run with Docker Compose**:
   ```bash
   docker compose up --build
   ```

2. **Access the UI**:
   Navigate to `http://localhost:5173`

3. **Stop the container**:
   ```bash
   docker compose down
   ```

### Environment Variables

- `VITE_API_BASE`: Base URL for the backend API (default: `http://localhost:8000`)

## Project Structure

```
ui/
├── src/
│   ├── components/         # React components
│   │   ├── ui/            # shadcn/ui components
│   │   ├── Header.tsx     # Top navigation
│   │   ├── ThreadsPane.tsx    # Thread list
│   │   ├── MessagesPane.tsx   # Message list + preview
│   │   ├── AssistantPane.tsx  # AI assistant + search tabs
│   │   └── ...
│   ├── lib/               # Utilities
│   │   ├── api.ts        # API client
│   │   ├── markdown.tsx  # Markdown renderer
│   │   ├── time.ts       # Date formatting
│   │   └── utils.ts      # Helper functions
│   ├── state/            # State management
│   ├── types/            # TypeScript types
│   ├── App.tsx           # Main app component
│   ├── main.tsx          # Entry point
│   └── styles.css        # Global styles
├── Dockerfile            # Multi-stage Docker build
├── docker-compose.yml    # Docker Compose config
├── nginx.conf           # Nginx configuration
├── package.json         # Dependencies
├── vite.config.ts       # Vite configuration
└── README.md           # This file
```

## Features Overview

### Thread List

- View all email threads for the logged-in user
- Filter by unread status
- See unread counts and last message time
- Click to view messages in a thread

### Message View

- List all messages in the selected thread
- Preview message content
- Mark messages as read/unread
- Relative timestamps with hover tooltips

### AI Assistant

- Ask questions about your emails in natural language
- Receive markdown-formatted responses
- View citations with clickable links to source messages
- Optional narration text (collapsible)
- Session history

### Search

- Full-text search across email subjects and bodies
- Instant results with sender info and timestamps
- Click results to navigate to the message

### Mobile Experience

- Collapsible drawer for thread list
- Responsive layouts adapting to screen size
- Touch-friendly controls

## API Integration

The UI communicates with these backend endpoints:

- `GET /threads` - List threads
- `GET /threads/{id}/messages` - Get messages in a thread
- `PATCH /messages/{id}` - Update message (mark read/unread)
- `GET /search` - Search messages
- `POST /ask` - AI assistant queries

All endpoints automatically include the current `user_email` from the URL.

## Development

### Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run preview` - Preview production build
- `npm run lint` - Run ESLint
- `npm run format` - Format code with Prettier

### Code Style

- Use functional React components with hooks
- TypeScript strict mode enabled
- Prettier for formatting
- ESLint for linting

## Troubleshooting

### API Connection Issues

If the UI can't connect to the API:

1. Verify the API is running on the expected port
2. Check `VITE_API_BASE` in `.env`
3. Check browser console for CORS errors
4. Ensure the backend allows requests from `http://localhost:5173`

### Build Errors

If you encounter build errors:

1. Delete `node_modules` and `package-lock.json`
2. Run `npm install` again
3. Clear the Vite cache: `rm -rf node_modules/.vite`

## License

MIT
