# Production Launcher - Quick Fix

## What I Fixed

1. ✅ **Gunicorn Installation** - Now auto-installs if missing
2. ✅ **HTTPS Errors** - Disabled HTTPS redirect for localhost
3. ✅ **Better Error Messages** - Clearer output about HTTP vs HTTPS
4. ✅ **Browser Fallback** - Console message if browser won't auto-open

---

## How to Use Now

### Step 1: Run Setup (ONE TIME ONLY)
```powershell
# Open PowerShell in the project folder
cd "c:\Users\MO\Desktop\Gym Ota\ota_power_gym"
.\launcher\SETUP_PRODUCTION.bat
```
Wait for "✓ Setup Complete!"

### Step 2: Run Production (DAILY)
**Double-click:** `launcher\RUN_PRODUCTION.bat`

Server will start with clear output:
```
🏋️ OTA Power Gym Management System - PRODUCTION SERVER
📍 Server URL: http://127.0.0.1:8000 (HTTP, not HTTPS)
⚙️ Workers: 4
⏹️ Press Ctrl+C to stop the server

⚠️ If browser won't open: manually visit http://127.0.0.1:8000/
```

---

## If Browser Shows HTTPS Error

**Important:** The server uses **HTTP only** (not HTTPS)

### Fix:
1. **Close the browser tab** that shows the error
2. **Manually type in address bar:** `http://127.0.0.1:8000/` (with `http://`, not `https://`)
3. Or visit: `http://localhost:8000/`

### Why HTTP Only?
- This is local deployment (single PC, no internet exposure)
- HTTP is **perfectly safe** for localhost
- No SSL certificate needed
- Absolutely normal for local applications

---

## If Port 8000 is Already in Use

Kill the process using port 8000:
```powershell
netstat -ano | findstr :8000
taskkill /PID <number> /F
```

Then run `RUN_PRODUCTION.bat` again.

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "Virtual Environment Missing" | Run `SETUP_PRODUCTION.bat` first |
| HTTPS security warning | Use `http://` not `https://` |
| Browser won't open | Manually visit `http://127.0.0.1:8000/` |
| Server crashes immediately | Run `SETUP_PRODUCTION.bat` to reinstall deps |

---

## Need More Help?

If code/error appears in console window:
1. Take a **screenshot** of the full error
2. Check if Gunicorn is being used (not Django dev server)
3. Verify HTTP (not HTTPS) in address bar
