# 🚀 Production Deployment Guide

## One-Time Setup (for IT Administrator only)

### Step 1: Initial Setup
1. Open PowerShell or Command Prompt
2. Navigate to the project folder
3. Run **`launcher\SETUP_PRODUCTION.bat`**
   - This creates the virtual environment
   - Installs all dependencies
   - Sets up the database
   - May take 2-5 minutes ⏳

### Step 2: Verify Installation
- If you see "✓ Setup Complete!" → Success ✅
- If you see errors → Contact support with screenshot

---

## Daily Usage (for End Users)

### Starting the Application
Simply **double-click**: `launcher\RUN_PRODUCTION.bat`

That's it! The application will:
- ✅ Start automatically
- ✅ Open your web browser
- ✅ Be ready to use in ~10 seconds

### Stopping the Application
- Press **`Ctrl + C`** in the black window
- Or just close the black window

---

## System Requirements

- **Windows 7+** (64-bit)
- **1GB RAM minimum** (2GB+ recommended)
- **100MB free disk space**
- **Python 3.9+** (if running from source)

---

## If It Won't Start

### Problem 1: "Virtual Environment Missing"
**Solution:** IT Admin needs to run `SETUP_PRODUCTION.bat` first

### Problem 2: Port Already in Use
**Solution:** 
```powershell
# Find and stop the process using port 8000
netstat -ano | findstr :8000
taskkill /PID <pid_number> /F
```

### Problem 3: Slow Loading
- Wait 10-15 seconds on first startup
- Normal if first time loading database

### Problem 4: Database Errors
- Delete `database/gym.db`
- Run `SETUP_PRODUCTION.bat` again to rebuild

---

## For IT Administrators

### Customizing Workers (Performance)

Edit `launcher/production_launcher.py`:
```python
WORKERS = 4  # Change to CPU count for your PC
```

For reference:
- Single core → 2 workers
- Dual core → 4 workers  
- Quad core → 8 workers
- More workers = faster but uses more RAM

### Running Multiple Instances

Each instance needs a different port. Edit production_launcher.py:
```python
PORT = 8001  # Change to 8002, 8003, etc.
```

### Monitoring Logs

Logs print directly to console. To save logs:
```powershell
python launcher/production_launcher.py > logfile.txt 2>&1
```

---

## Technical Details

### What Changed from Dev to Production?

| Feature | Dev | Production |
|---------|-----|------------|
| Server | Django dev server | Gunicorn (4 workers) |
| Static Files | Served by Django | Cached & compressed by WhiteNoise |
| Debug Mode | ✅ ON | ❌ OFF |
| Database | SQLite (local) | SQLite (local) |
| Port | 8000 | 8000 |

### Security Settings

When `DJANGO_DEBUG=0` (production mode):
- ✅ Debug errors are hidden
- ✅ CSRF protection enabled
- ✅ Session cookies are secure
- ✅ Static files are cache-optimized

---

## Updating the Application

1. Replace the `gym/`, `templates/`, and `static/` folders
2. Optionally run `SETUP_PRODUCTION.bat` to refresh database
3. Restart the application

---

## Support

If issues persist:
1. Take a screenshot of any error messages
2. Check `database/gym.db` exists
3. Ensure no other app is using port 8000
4. Verify Python 3.9+ is installed

---

**Last Updated:** April 16, 2026
