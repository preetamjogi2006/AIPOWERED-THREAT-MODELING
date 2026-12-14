# SecuraEmbed — Installation & Setup Guide

## SecuraEmbed – AI-Powered CCTV Security Monitoring System

---

## Prerequisites

| Tool | Version | Download |
|------|---------|----------|
| Python | 3.11+ | python.org |
| Node.js | 20+ | nodejs.org |
| XAMPP | Latest | apachefriends.org |
| Git | Any | git-scm.com |

---

## Step 1 — Start MySQL (XAMPP)

1. Open **XAMPP Control Panel**
2. Start **Apache** and **MySQL**
3. Click **Admin** next to MySQL (opens phpMyAdmin)
4. Click **SQL** tab, paste and run the contents of `database/schema.sql`

> The schema creates the `securaembed_cctv` database with all 13 tables and default detection rules.

---

## Step 2 — Backend Setup

```bat
cd C:\Users\Preetam A Jogi\Downloads\mini_project\backend

REM Create virtual environment
python -m venv venv
venv\Scripts\activate

REM Install packages
pip install -r requirements.txt

REM Create .env from template
copy .env.example .env
```

**Edit `.env` with your settings:**

```ini
DB_HOST=localhost
DB_PORT=3306
DB_NAME=securaembed_cctv
DB_USER=root
DB_PASSWORD=          ← your XAMPP MySQL password (blank by default)

SECRET_KEY=your-32-char-secret-key-change-this

OPENAI_API_KEY=sk-...  ← your OpenAI key (optional, AI page shows placeholder without it)

SMTP_USER=your@gmail.com
SMTP_PASSWORD=your-gmail-app-password  ← email alerts (optional)

ADMIN_EMAIL=admin@securaembed.local
REPORTS_DIR=../reports
FRONTEND_URL=http://localhost:5173
```

**Start the backend:**

```bat
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

✅ Backend running at: http://localhost:8000  
✅ API Docs: http://localhost:8000/docs

The first run automatically:
- Creates all database tables via SQLAlchemy
- Seeds the default admin user: `admin` / `Admin@SecuraEmbed1`
- Seeds 5 default detection rules

---

## Step 3 — Frontend Setup

```bat
cd C:\Users\Preetam A Jogi\Downloads\mini_project\frontend

npm install
npm run dev
```

✅ Frontend running at: http://localhost:5173

---

## Step 4 — Quick Start (Both at Once)

Double-click: `mini_project\start_all.bat`

This opens backend and frontend in separate terminal windows.

---

## Default Login

| Username | Password | Role |
|----------|----------|------|
| `admin` | `Admin@SecuraEmbed1` | Central Authority Admin |

Create additional users (CCTV Owners) via the Register API or add to `users` table.

---

## Full Demo Workflow

Follow these steps to demonstrate all 6 features end-to-end:

### 1. Login
- Open http://localhost:5173
- Login as `admin` / `Admin@SecuraEmbed1`

### 2. Register a Camera (Feature 1)
- Go to **CCTV Registration** → **Add Camera**
- Fill in any IP (e.g. `192.168.1.100`), name, and location
- Click **Register Camera**

### 3. Test Connection (Feature 2 — Direct)
- Go to **Hybrid Connection**
- Click **Test** next to your camera
- See real TCP/HTTP/RTSP/ONVIF results

### 4. Register Monitoring Gateway (Feature 2 — Gateway)
- Go to **Hybrid Connection** → **Register Gateway**
- Save the generated API key
- Start the gateway: `cd gateway && python gateway.py --server http://localhost:8000 --key YOUR_KEY`

### 5. Run Intrusion Detection Simulation (Feature 3)
- Go to **Intrusion Detection**
- Select your camera, choose `failed_login`, set count to `6`
- Click **Run Simulation**
- The IDS engine runs against the simulated events
- An incident is created if threshold is exceeded

### 6. View Real-Time Alert (Feature 4)
- The bell icon in the top bar shows the new alert
- Go to **Instant Alerts** to see notification history

### 7. AI Analysis (Feature 5)
- Go to **AI Threat Analysis**
- Select the incident from the dropdown
- Click **Analyze with AI**
- View the structured analysis (requires OPENAI_API_KEY)

### 8. Generate PDF Report (Feature 6)
- Go to **Security Reports**
- Select the incident → Generate PDF
- Click **Download PDF**

---

## Project Structure

```
mini_project/
├── start_all.bat              ← Start everything
├── database/
│   └── schema.sql             ← MySQL schema (13 tables)
├── backend/
│   ├── main.py                ← FastAPI entry point
│   ├── requirements.txt
│   ├── .env.example           ← Copy to .env
│   ├── start.bat
│   └── app/
│       ├── api/               ← 8 route modules
│       │   ├── auth.py        ← Login, register, JWT
│       │   ├── devices.py     ← CCTV registration
│       │   ├── gateways.py    ← Monitoring gateway
│       │   ├── incidents.py   ← Intrusion detection + simulation
│       │   ├── notifications.py
│       │   ├── ai_analysis.py ← OpenAI integration
│       │   ├── reports.py     ← PDF generation
│       │   └── websocket.py   ← Real-time alerts
│       ├── core/
│       │   ├── config.py      ← Settings (pydantic)
│       │   ├── database.py    ← SQLAlchemy engine
│       │   ├── security.py    ← JWT, bcrypt, auth deps
│       │   ├── encryption.py  ← Camera credential encryption
│       │   └── websocket_manager.py
│       ├── models/            ← SQLAlchemy ORM models
│       ├── services/
│       │   ├── ai_service.py        ← OpenAI calls
│       │   ├── camera_service.py    ← ONVIF/RTSP/TCP tests
│       │   ├── notification_service.py ← WS/Email/SMS
│       │   └── report_service.py    ← ReportLab PDF
│       └── detection/
│           └── engine.py      ← Intrusion detection rules engine
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── start.bat
│   └── src/
│       ├── App.jsx            ← Router
│       ├── context/AuthContext.jsx  ← JWT + WebSocket
│       ├── services/api.js    ← Axios client
│       ├── components/Layout.jsx   ← Sidebar + header
│       └── pages/
│           ├── Login.jsx
│           ├── Dashboard.jsx
│           ├── CCTVRegistration.jsx
│           ├── HybridConnection.jsx
│           ├── IntrusionDetection.jsx
│           ├── InstantAlerts.jsx
│           ├── AIThreatAnalysis.jsx
│           └── SecurityReports.jsx
├── gateway/
│   ├── gateway.py             ← Network monitoring gateway
│   └── requirements-gateway.txt
└── reports/                   ← Generated PDF reports stored here
```

---

## API Endpoints Summary

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/token` | Login |
| POST | `/api/auth/register` | Register user |
| GET | `/api/devices` | List cameras |
| POST | `/api/devices` | Register camera |
| POST | `/api/devices/{id}/test-connection` | Test camera |
| GET | `/api/gateways` | List gateways |
| POST | `/api/gateways` | Register gateway |
| POST | `/api/gateways/heartbeat` | Gateway heartbeat |
| POST | `/api/gateways/events` | Submit events |
| GET | `/api/incidents` | List incidents |
| POST | `/api/incidents/simulate` | Demo simulation |
| POST | `/api/ai/analyze/{id}` | Run AI analysis |
| GET | `/api/ai/{id}` | Get AI analysis |
| POST | `/api/reports` | Generate PDF report |
| GET | `/api/reports/{id}/download` | Download PDF |
| GET | `/api/notifications` | List notifications |
| PATCH | `/api/notifications/{id}/acknowledge` | Acknowledge |
| GET | `/api/dashboard/stats` | Dashboard stats |
| WS | `/ws/{user_id}?token=...` | Real-time alerts |

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `pymysql.err.OperationalError` | Check XAMPP MySQL is running; verify `.env` DB credentials |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` in activated venv |
| Frontend blank page | Check `npm install` ran; check Vite proxy to port 8000 |
| AI returns placeholder | Add `OPENAI_API_KEY` to `.env`; restart backend |
| PDF not generating | Ensure `reports/` folder exists (created automatically) |
| Email not sending | Check Gmail app password; enable 2FA and create app password |
| WebSocket disconnects | Token may be expired; re-login |

---

## Security Notes

- Camera ONVIF passwords are **encrypted at rest** using Fernet symmetric encryption
- JWT tokens expire after **8 hours** (configurable via `ACCESS_TOKEN_EXPIRE_MINUTES`)
- All simulated events are clearly tagged `is_simulated=1` throughout the database and UI
- The OpenAI API key is **never exposed** to the frontend
- Role-based authorization enforced on every endpoint
