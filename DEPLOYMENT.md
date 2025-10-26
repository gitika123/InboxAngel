# Email Voice Assistant - Deployment Guide

## Architecture

The application consists of 3 Docker containers running on the same network:

1. **PostgreSQL** (`eva_postgres`) - Database on port 5432
2. **FastAPI Backend** (`eva_api`) - REST API on port 8000  
3. **React Frontend** (`eva_ui`) - Nginx serving UI on port 5173 (mapped to internal port 80)

## Network Configuration

All services run on the same Docker network (`calhacks_default`), allowing them to communicate using service names:

- UI → API: Requests to `/api/*` are proxied by nginx to `http://api:8000/*`
- API → Database: Uses `postgresql://inbox:inbox@postgres:5432/inbox`
- Browser → UI: Access at `http://localhost:5173`

## API Routing

The UI uses **nginx as a reverse proxy** to avoid CORS issues:

1. Browser makes request to `http://localhost:5173/api/threads`
2. Nginx proxies to `http://api:8000/threads` (internal Docker network)
3. API responds, nginx returns to browser

This eliminates CORS preflight issues since browser sees same-origin requests.

## Environment Variables

Create a `.env` file in the root directory:

```bash
# Required
LETTA_API_KEY=your_letta_api_key_here
GROQ_API_KEY=your_groq_api_key_here

# Optional
# LETTA_PROJECT=your_project_name
```

## Quick Start

```bash
# From the root directory
docker compose up --build
```

Then access the UI at: **http://localhost:5173?user_email=you@example.com**

## Ports

- **5173**: UI (Nginx)
- **8000**: API (FastAPI) - accessible directly for testing
- **5432**: PostgreSQL

## Common Issues

### CORS Errors / 405 Method Not Allowed

**Symptom**: Browser shows CORS errors or 405 responses  
**Cause**: Browser hitting API directly instead of through nginx proxy  
**Solution**: 
- Clear browser cache (Ctrl+Shift+Delete)
- Hard refresh (Ctrl+F5)
- Ensure you're accessing `http://localhost:5173` not `http://localhost:8000`

### API Not Responding

**Check**: `docker compose logs eva_api`  
**Common cause**: Missing API keys in `.env` file

### Database Connection Issues

**Check**: `docker compose logs eva_postgres`  
**Solution**: Wait 5-10 seconds for PostgreSQL health check to pass

## Development

### Local API Testing

```powershell
# Test threads endpoint
Invoke-RestMethod -Uri "http://localhost:8000/threads?user_email=you@example.com&unread_only=false&limit=50"

# Test ask endpoint  
Invoke-RestMethod -Method POST http://localhost:8000/ask `
  -ContentType application/json `
  -Body (@{ user_email="you@example.com"; query="any recent emails?" } | ConvertTo-Json)
```

### Rebuild Without Cache

```bash
docker compose build --no-cache
docker compose up
```

### View Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f eva_ui
docker compose logs -f eva_api
docker compose logs -f eva_postgres
```

## File Structure

```
CalHacks/
├── docker-compose.yml          # Orchestrates all 3 services
├── .env                        # API keys (create from .env.example)
├── api/
│   ├── Dockerfile             # FastAPI container
│   ├── main.py                # API endpoints
│   ├── requirements.txt
│   └── ...
├── ui/
│   ├── Dockerfile             # Multi-stage: Node build → Nginx serve
│   ├── nginx.conf             # Proxy /api/* to backend
│   ├── src/lib/api.ts         # API client (uses /api prefix)
│   └── ...
└── db/
    └── schema.sql             # Database schema
```

## Production Checklist

- [ ] Set specific CORS origins in `api/main.py` (not `*`)
- [ ] Use secrets manager for API keys
- [ ] Enable HTTPS with SSL certificates
- [ ] Configure nginx rate limiting
- [ ] Set up log aggregation
- [ ] Configure database backups
- [ ] Use health check endpoints
- [ ] Set resource limits in docker-compose.yml
