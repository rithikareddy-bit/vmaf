# 🚀 How to Start VMAF API in Future

## Quick Start (One Command)

```bash
cd /Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api && ./start_api.sh
```

That's it! The API will start and you'll see:
```
📍 API URL: http://localhost:8000
📚 Documentation: http://localhost:8000/docs
🌐 Frontend: Open frontend_example.html in your browser
```

---

## Step-by-Step (If Quick Start Doesn't Work)

### 1. Open Terminal

### 2. Navigate to Directory
```bash
cd /Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api
```

### 3. Start the API

**Option A: Using the start script (Recommended)**
```bash
./start_api.sh
```

**Option B: Direct Python command**
```bash
python3 main.py
```

**Option C: Using uvicorn**
```bash
python3 -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Verify API is Running

Open in browser: http://localhost:8000

You should see:
```json
{
  "status": "online",
  "message": "VMAF Testing API is running",
  "docs": "/docs",
  "version": "1.0.0"
}
```

Or test with curl:
```bash
curl http://localhost:8000/
```

### 5. Open Frontend

**Option A: Double-click the file**
- Go to `/Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api/`
- Double-click `frontend_example.html`

**Option B: Terminal command**
```bash
open /Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api/frontend_example.html
```

**Option C: Browser**
- Open browser
- Press Cmd+O (or File → Open File)
- Navigate to: `/Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api/frontend_example.html`

---

## Troubleshooting

### Problem: "Port 8000 already in use"

**Solution:**
```bash
# Find what's using port 8000
lsof -ti:8000

# Kill the process
kill $(lsof -ti:8000)

# Try starting again
./start_api.sh
```

### Problem: "Module not found" errors

**Solution:** Install dependencies
```bash
cd /Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api
pip3 install --break-system-packages -r requirements.txt
```

### Problem: "Permission denied" on start_api.sh

**Solution:** Make it executable
```bash
chmod +x /Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api/start_api.sh
./start_api.sh
```

### Problem: Frontend shows "Error loading shows"

**Checklist:**
1. ✅ Is API running? → Check http://localhost:8000/
2. ✅ Can you access /api/shows? → Check http://localhost:8000/api/shows
3. ✅ Is MongoDB connected? → Check API logs for connection errors

### Problem: Can't find the files

**File locations:**
```
/Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api/
├── main.py                    ← API server
├── start_api.sh              ← Start script
├── frontend_example.html     ← Web UI
├── config.py                 ← Settings
└── README.md                 ← Full docs
```

---

## Stop the API

**Option A: Press Ctrl+C** in the terminal where it's running

**Option B: Kill the process**
```bash
kill $(lsof -ti:8000)
```

**Option C: Find and kill**
```bash
# Find the process
ps aux | grep "main.py"

# Kill it (replace PID with actual process ID)
kill <PID>
```

---

## What to Access

Once API is running:

| What | URL/Path |
|------|----------|
| **API Health Check** | http://localhost:8000/ |
| **Interactive Docs** | http://localhost:8000/docs |
| **Get Shows** | http://localhost:8000/api/shows |
| **Get Episodes** | http://localhost:8000/api/shows/{show_id}/episodes |
| **Frontend** | file:///Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api/frontend_example.html |

---

## Configuration Changes

### Change Test Bitrates

Edit: `/Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api/config.py`

```python
BITRATES = {
    "1080p": [5.0, 3.5, 2.0],  # Change these values
    "720p": [2.0, 1.6, 1.0],
    "480p": [1.0, 0.5, 0.4]
}
```

Then restart API.

### Change MongoDB Connection

Create `.env` file in `/Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api/`:
```bash
MONGO_URI=mongodb+srv://your-new-connection-string
```

Or edit `config.py` directly.

---

## Background Mode (Optional)

To run API in background so you can close terminal:

```bash
cd /Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api
nohup python3 main.py > api.log 2>&1 &
```

View logs:
```bash
tail -f /Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api/api.log
```

Stop background API:
```bash
kill $(lsof -ti:8000)
```

---

## Complete Workflow

```bash
# 1. Start API
cd /Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api
./start_api.sh

# 2. In another terminal window or open frontend in browser
open frontend_example.html

# 3. Use the system
# - Select show
# - Select episode
# - See S3 URL
# - Run VMAF tests

# 4. When done, stop API
# Press Ctrl+C in API terminal
# Or: kill $(lsof -ti:8000)
```

---

## Need Help?

- **Full Documentation**: `/Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api/README.md`
- **Session Summary**: `/Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api/SESSION_SUMMARY.md`
- **Interactive API Docs**: http://localhost:8000/docs (when running)

---

## Quick Checklist Before Starting

- [ ] Terminal open
- [ ] In correct directory (`vmaf/vmaf-api`)
- [ ] Port 8000 is free
- [ ] Dependencies installed (`pip3 install -r requirements.txt`)
- [ ] MongoDB URI configured (in `config.py` or `.env`)

Then just run: `./start_api.sh`

**That's it!** 🚀
