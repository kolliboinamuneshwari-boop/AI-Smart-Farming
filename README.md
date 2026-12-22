# AgriSmart AI — AI Smart Farming (Django)

A complete, full-stack **AI Smart Farming** web application built with **Python Django**, **HTML/CSS/JavaScript**, **Bootstrap 5**, **Chart.js**, **Pillow**, and **SQLite**.

## Features Included
- **User Registration, Login & Logout** (username or email sign-in, session persistence, demo account helper)
- **User Dashboard** with KPI cards, 7-day weather chart, soil health radar chart, quick actions, recent activity, and robot fleet status
- **Smart Crop Recommendation** across 15+ crops (NPK, pH, temperature, humidity, rainfall, soil, season)
- **Fertilizer Recommendation** with NPK target comparison chart, Urea/DAP/MOP & Organic plans, and pH lime/gypsum amendments
- **Plant Disease Detection** with leaf image upload, Pillow-based color/lesion screening, sample tomato blight test photo, treatment, organic remedy & prevention guide
- **Weather Information** using live Open-Meteo API with graceful local fallback, 7-day forecast, rain probability chart, and farming advisories
- **Soil Analysis** computing overall Soil Health Score (0–100), radar breakdown & improvement plan
- **Irrigation Recommendations** using simplified FAO ETc water calculation, pump runtime, and water-saving percentage
- **Autonomous Smart Farm Robot Hub** (`AgriBot-X1` & `DroneScout-A2`) with interactive live field grid map, Start/Pause/Return Dock/Charge/Refill/E-Stop/Mode controls, and mission task scheduler
- **Multilingual Language Selection** (English, తెలుగు Telugu, हिन्दी Hindi)
- **Bonus Tools:** Yield & Profit Estimator, Unified History & CSV Exports, Farm Profile Settings, Django Admin

## Demo Credentials
- **Farmer Account:** `demo` / `SmartFarm@123`
- **Admin Panel (`/admin/`):** `admin` / `Admin@123`

## How to Run Locally (PowerShell)
```powershell
cd "C:\Users\kolliboina muneswari\.gemini\antigravity\scratch\ai-smart-farming-django"
python -m pip install -r requirements.txt
python manage.py makemigrations farm
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000
```
Then open: **http://127.0.0.1:8000/**
