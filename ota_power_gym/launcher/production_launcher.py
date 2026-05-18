"""
Production launcher for OTA Power Gym Management System.
User-friendly single-click launcher for non-technical users.
Uses Waitress WSGI server (Windows-compatible).
"""
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

HOST = '127.0.0.1'
PORT = 8000
URL = f'http://{HOST}:{PORT}'

# Use 4 workers for production, adjust if needed
WORKERS = 4


def copy_if_missing(src: Path, dst: Path):
    """Copy files/directories if destination doesn't exist."""
    if dst.exists() or not src.exists():
        return
    if src.is_dir():
        shutil.copytree(src, dst)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def ensure_runtime_project() -> Path:
    """Ensure project files are in the runtime location."""
    script_path = Path(__file__).resolve()
    source_project = script_path.parents[1]

    if not getattr(sys, 'frozen', False):
        return source_project

    bundled_root = Path(getattr(sys, '_MEIPASS', str(source_project)))
    runtime_base = Path(os.getenv('LOCALAPPDATA', str(Path.home()))) / 'OTA_Power_Gym'
    runtime_project = runtime_base / 'ota_power_gym'
    runtime_project.mkdir(parents=True, exist_ok=True)

    copy_if_missing(bundled_root / 'manage.py', runtime_project / 'manage.py')
    copy_if_missing(bundled_root / 'ota_power_gym', runtime_project / 'ota_power_gym')
    copy_if_missing(bundled_root / 'gym', runtime_project / 'gym')
    copy_if_missing(bundled_root / 'templates', runtime_project / 'templates')
    copy_if_missing(bundled_root / 'static', runtime_project / 'static')
    copy_if_missing(bundled_root / 'database', runtime_project / 'database')
    copy_if_missing(bundled_root / 'backups', runtime_project / 'backups')

    (runtime_project / 'database').mkdir(parents=True, exist_ok=True)
    (runtime_project / 'backups').mkdir(parents=True, exist_ok=True)
    if not (runtime_project / 'database' / 'gym.db').exists():
        (runtime_project / 'database' / 'gym.db').touch()

    return runtime_project


def run_migrations_and_seed():
    """Initialize database with migrations and seed data."""
    from django.core.management import call_command

    try:
        call_command('migrate', interactive=False, verbosity=0)
        call_command('seed_plans', verbosity=0)
        call_command('collectstatic', interactive=False, verbosity=0)
    except Exception as e:
        print(f"⚠️  Warning: {e}")


def is_server_up(host: str, port: int) -> bool:
    """Check if server is responding."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(0.5)
    try:
        sock.connect((host, port))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def try_open_chrome_app(url: str) -> bool:
    """Try to open URL in Chrome app mode (frameless window)."""
    app_arg = f'--app={url}'
    chrome_paths = [
        Path(os.getenv('PROGRAMFILES', '')) / 'Google/Chrome/Application/chrome.exe',
        Path(os.getenv('PROGRAMFILES(X86)', '')) / 'Google/Chrome/Application/chrome.exe',
        Path(os.getenv('LOCALAPPDATA', '')) / 'Google/Chrome/Application/chrome.exe',
        Path(os.getenv('PROGRAMFILES', '')) / 'Microsoft/Edge/Application/msedge.exe',
        Path(os.getenv('PROGRAMFILES(X86)', '')) / 'Microsoft/Edge/Application/msedge.exe',
    ]

    for chrome_path in chrome_paths:
        if chrome_path.exists():
            try:
                subprocess.Popen([str(chrome_path), app_arg], shell=False)
                print(f"[INFO] Opened in {chrome_path.name} app mode")
                return True
            except Exception as e:
                print(f"[WARNING] Failed to open {chrome_path.name}: {e}")
                continue

    # Try system default browser
    try:
        subprocess.Popen(['start', url], shell=True)
        print("[INFO] Opened in default browser")
        return True
    except Exception as e:
        print(f"[WARNING] Failed to open default browser: {e}")
        return False


def open_browser_with_delay():
    """Wait for server to be ready, then open browser."""
    print("[INFO] Waiting for server to start...")
    time.sleep(2)  # Give server more time to start

    for attempt in range(30):
        if is_server_up(HOST, PORT):
            print(f"[INFO] Server is ready! Opening browser...")
            if try_open_chrome_app(URL):
                print("[SUCCESS] Browser opened successfully")
            else:
                print(f"[WARNING] Browser auto-open failed. Please manually visit: {URL}")
            return
        time.sleep(0.5)

    print(f"[ERROR] Server didn't start within 15 seconds. Please check for errors above.")
    print(f"[INFO] You can try manually visiting: {URL}")


def main():
    """Main production launcher."""
    project_dir = ensure_runtime_project()

    os.chdir(project_dir)
    if str(project_dir) not in sys.path:
        sys.path.insert(0, str(project_dir))
    
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ota_power_gym.settings')
    # Keep DEBUG=0 for production, but localhost will auto-disable HTTPS via IS_LOCALHOST check
    os.environ.setdefault('DJANGO_DEBUG', '0')
    os.environ.setdefault('DJANGO_ALLOWED_HOSTS', '127.0.0.1,localhost')

    import django
    django.setup()

    run_migrations_and_seed()

    # Open browser in background thread
    browser_thread = threading.Thread(target=open_browser_with_delay, daemon=True)
    browser_thread.start()

    print("=" * 70)
    print("OTA Power Gym Management System - PRODUCTION SERVER")
    print("=" * 70)
    print(f"Server URL: {URL} (HTTP, not HTTPS)")
    print(f"Workers: {WORKERS}")
    print(f"Press Ctrl+C to stop the server")
    print()
    print("If browser won't open automatically:")
    print("  1. Run: launcher/OPEN_BROWSER.bat")
    print("  2. Or manually visit: http://127.0.0.1:8000/")
    print("=" * 70)

    try:
        # Try to import and use Waitress (Windows-compatible WSGI server)
        try:
            import waitress
        except ImportError:
            print("[INFO] Waitress not found. Installing...")
            subprocess.run([sys.executable, '-m', 'pip', 'install', 'waitress>=2.1', '--quiet'], check=False)
            import waitress

        from ota_power_gym.wsgi import application

        print("...Starting Waitress WSGI server...\n")
        print(f"Application URL: {URL}\n")

        # Start server
        waitress.serve(
            application,
            host=HOST,
            port=PORT,
            threads=WORKERS,
            _quiet=False
        )

    except KeyboardInterrupt:
        print("\n[OK] Server stopped gracefully")
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
