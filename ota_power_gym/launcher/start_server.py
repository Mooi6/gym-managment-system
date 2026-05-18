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


def copy_if_missing(src: Path, dst: Path):
    if dst.exists() or not src.exists():
        return
    if src.is_dir():
        shutil.copytree(src, dst)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def ensure_runtime_project() -> Path:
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
    from django.core.management import call_command

    call_command('migrate', interactive=False, verbosity=0)
    call_command('seed_plans', verbosity=0)


def is_server_up(host: str, port: int) -> bool:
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
    app_arg = f'--app={url}'
    chrome_paths = [
        Path(os.getenv('PROGRAMFILES', '')) / 'Google/Chrome/Application/chrome.exe',
        Path(os.getenv('PROGRAMFILES(X86)', '')) / 'Google/Chrome/Application/chrome.exe',
        Path(os.getenv('LOCALAPPDATA', '')) / 'Google/Chrome/Application/chrome.exe',
    ]

    for chrome_path in chrome_paths:
        if chrome_path.exists():
            subprocess.Popen([str(chrome_path), app_arg])
            return True

    try:
        subprocess.Popen(['chrome', app_arg])
        return True
    except Exception:
        return False


def open_ui_with_delay():
    time.sleep(2)
    for _ in range(15):
        if is_server_up(HOST, PORT):
            break
        time.sleep(0.2)

    if not try_open_chrome_app(URL):
        webbrowser.open(URL)


def main():
    project_dir = ensure_runtime_project()

    os.chdir(project_dir)
    if str(project_dir) not in sys.path:
        sys.path.insert(0, str(project_dir))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ota_power_gym.settings')

    import django
    from django.core.management import call_command

    django.setup()
    run_migrations_and_seed()

    threading.Thread(target=open_ui_with_delay, daemon=True).start()
    call_command('runserver', f'{HOST}:{PORT}', use_reloader=False)


if __name__ == '__main__':
    main()
