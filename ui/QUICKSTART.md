# Quick Start Guide

## Installation & Running

### Option 1: Local Development (Recommended for Development)

1. **Navigate to the UI directory**:
   ```powershell
   cd ui
   ```

2. **Install dependencies**:
   ```powershell
   npm install
   ```
   This will install all required packages including React, TypeScript, Tailwind CSS, etc.

3. **Start the development server**:
   ```powershell
   npm run dev
   ```

4. **Open in browser**:
   - Navigate to: `http://localhost:5173?user_email=you@example.com`
   - Or any email address you want to test with

5. **Make sure your API is running**:
   - The backend should be accessible at `http://localhost:8000`
   - If it's on a different URL, create a `.env` file in the `ui/` folder:
     ```
     VITE_API_BASE=http://your-api-url:port
     ```

### Option 2: Docker (Production-like Environment)

1. **Navigate to the UI directory**:
   ```powershell
   cd ui
   ```

2. **Build and start the container**:
   ```powershell
   docker compose up --build
   ```

3. **Access the application**:
   - Navigate to: `http://localhost:5173?user_email=you@example.com`

4. **Stop the container**:
   ```powershell
   docker compose down
   ```

## First-Time Setup

### If you don't have Node.js installed:

1. Download Node.js 18 or higher from https://nodejs.org/
2. Install it
3. Verify installation:
   ```powershell
   node --version
   npm --version
   ```

### If npm install fails:

Try using npm clean install:
```powershell
npm ci
```

Or delete node_modules and try again:
```powershell
Remove-Item -Recurse -Force node_modules
Remove-Item package-lock.json
npm install
```

## Testing the Application

### 1. Test Thread List
- You should see email threads on the left sidebar
- Try clicking the "Unread" filter button
- Click on a thread to view its messages

### 2. Test Messages
- Click on a thread
- Messages should appear in the center panel
- Click on a message to see its preview at the bottom
- Try marking a message as read/unread

### 3. Test AI Assistant
- Look at the right panel (or bottom on mobile)
- Type a question like "any mails related to the hackathon?"
- Click send or press Enter
- You should see a response with citations (if any)

### 4. Test Search
- Click on the "Search" tab in the right panel
- Type a search query (e.g., "hackathon")
- Press Enter or click the search button
- Click on a result to navigate to that message

### 5. Test User Email
- Look at the header input with your email address
- Change it to another email
- Press Enter
- The page should reload with the new user's emails

## Common Issues & Solutions

### Issue: "Cannot connect to API"
**Solution**: 
- Make sure your FastAPI backend is running on port 8000
- Check the browser console (F12) for CORS errors
- Verify `VITE_API_BASE` in your `.env` file

### Issue: TypeScript errors in editor
**Solution**: 
- These are expected before `npm install` is run
- After installation, VS Code should recognize all types
- Try restarting VS Code if errors persist

### Issue: Port 5173 already in use
**Solution**:
```powershell
# For local dev, Vite will automatically use next available port

# For Docker:
docker compose down
# Or change the port in docker-compose.yml
```

### Issue: Blank page or white screen
**Solution**:
- Check browser console (F12) for errors
- Verify the API is running and accessible
- Check if .env file has correct API URL
- Try clearing browser cache (Ctrl+Shift+R)

### Issue: Styles not loading
**Solution**:
- Stop the dev server (Ctrl+C)
- Delete node_modules/.vite folder
- Restart: `npm run dev`

## Development Workflow

1. **Start backend API** (in one terminal):
   ```powershell
   cd ..
   docker compose up
   ```

2. **Start UI dev server** (in another terminal):
   ```powershell
   cd ui
   npm run dev
   ```

3. **Make changes**:
   - Edit files in `src/`
   - Changes auto-reload in browser
   - Check console for any errors

4. **Test your changes**:
   - Use different email addresses
   - Test all features
   - Check responsive design (resize browser)

## Production Build

To create a production build:

```powershell
cd ui
npm run build
```

The built files will be in `dist/` folder.

To preview the production build:

```powershell
npm run preview
```

## Next Steps

- Read `README.md` for full documentation
- Read `IMPLEMENTATION.md` for technical details
- Explore the code in `src/components/` to understand the structure
- Customize the theme in `tailwind.config.ts` if desired
- Add new features by following the existing patterns

## Support

If you encounter any issues not covered here:

1. Check the browser console (F12) for error messages
2. Check the backend API logs
3. Review the TypeScript compiler errors
4. Ensure all dependencies are installed correctly

## Features to Try

- [x] Browse email threads
- [x] Read individual messages
- [x] Mark messages as read/unread
- [x] Filter unread messages
- [x] Search emails
- [x] Ask AI assistant questions
- [x] Click citations to navigate to source
- [x] Change user email
- [x] Mobile responsive view (resize browser)
