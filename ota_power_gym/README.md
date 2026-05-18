# OTA Power Gym Management System

Offline Django-based Gym Management System for **OTA Power Gym**.

## Features

- Dashboard with key KPIs and charts
- Members CRUD + member profile + QR code
- Subscription plans and subscription management
- Payments linked to subscriptions
- Expiry and pending balance alerts
- Reports + CSV export
- Database backup from settings page
- Arabic/English UI toggle from the top navigation bar
- Local launcher script for desktop-like usage

## Project Structure

```text
ota_power_gym/
  manage.py
  ota_power_gym/
    settings.py
    urls.py
    wsgi.py
  gym/
    models.py
    views.py
    forms.py
    urls.py
    admin.py
  templates/
  static/
  database/
    gym.db
  backups/
  launcher/
    start_server.py
  requirements.txt
```

## 1) Create Virtual Environment

```powershell
cd "c:\Users\MO\Desktop\Gym Ota\ota_power_gym"
python -m venv venv
.\venv\Scripts\activate
```

## 2) Install Dependencies

```powershell
pip install -r requirements.txt
```

## 3) Run Migrations

```powershell
python manage.py makemigrations gym
python manage.py migrate
```

## 4) Seed Default Plans

```powershell
python manage.py seed_plans
```

## 5) Run Development Server

```powershell
$env:DJANGO_DEBUG="1"
python manage.py runserver 127.0.0.1:8000
```

Open:

```text
http://127.0.0.1:8000
```

Use the language toggle button in the top bar to switch between English and Arabic.

## 5.1) Run Automated Tests

```powershell
python manage.py test
```

## 6) Run Desktop Launcher (Python)

```powershell
$env:DJANGO_DEBUG="1"
python launcher\start_server.py
```

Behavior:

1. Runs migrations automatically
2. Starts local Django server
3. Waits ~2 seconds
4. Opens Chrome App Mode when available
5. Falls back to default browser

## 7) Build Windows EXE (PyInstaller)

From project root (`ota_power_gym`):

```powershell
pyinstaller --noconfirm --onefile --windowed --name OTA_Power_Gym --add-data "manage.py;." --add-data "ota_power_gym;ota_power_gym" --add-data "gym;gym" --add-data "templates;templates" --add-data "static;static" --add-data "database;database" --add-data "backups;backups" launcher\start_server.py
```

Result:

```text
dist\OTA_Power_Gym.exe
```

Double click `OTA_Power_Gym.exe` to launch the system.

## Notes

- Database file: `database\gym.db`
- Backups folder: `backups\`
- For offline use, keep all files on the same machine.
- If Chrome is not installed, the app opens in the default browser.
- Production hardening env vars: `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY=<long-random-secret>`, `DJANGO_ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com`
