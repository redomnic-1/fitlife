# 🏋️ FitLife — Complete Fitness Tracker

Full-stack fitness application with Python Flask backend + HTML/CSS/JS frontend.

## Features
- 🥗 **Food Tracker** — Log meals, search 30+ foods (Indian + global), macro tracking
- 📷 **Food Scanner** — Scan/upload food images to auto-detect and log
- 💪 **Workout Logger** — Log workouts, auto-calculate calories burned, history
- 👟 **Step Counter** — Daily step tracking with visual ring + weekly history
- 📍 **Nearby Places** — Find gyms, healthy restaurants, supplement stores near Salem
- 🤝 **Community** — Share achievements, find local fitness partners
- 🛒 **Gym Market** — Buy/sell fitness equipment locally
- 🎯 **Goals** — Set and track fitness goals

## Setup & Run

### 1. Install Python (3.8+)
### 2. Install Flask
```bash
pip install flask
```

### 3. Start the backend
```bash
cd fitlife/backend
python app.py
```

### 4. Open the app
Visit: http://localhost:5000

## Demo Login
- **Email:** arjun@fit.com
- **Password:** pass123

Or click "click here for instant access" on the login screen.

## Project Structure
```
fitlife/
├── backend/
│   ├── app.py          ← Flask API + database
│   └── fitlife.db      ← SQLite database (auto-created)
├── frontend/
│   └── index.html      ← Complete single-page app
└── requirements.txt
```

## API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/register | Create account |
| POST | /api/login | Sign in |
| GET | /api/food/search?q= | Search foods |
| POST | /api/food/scan | Scan food image |
| POST | /api/food/log | Log food |
| GET | /api/food/logs/:id | Get food logs |
| POST | /api/food/calculate | Calculate meal nutrition |
| POST | /api/workout/log | Log workout |
| GET | /api/workout/logs/:id | Workout history |
| GET | /api/workout/suggestions | Personalized suggestions |
| POST | /api/steps/log | Update step count |
| GET | /api/steps/:id | Step history |
| GET | /api/nearby | Nearby gyms/food |
| GET | /api/community/posts | Community feed |
| POST | /api/community/post | Create post |
| GET | /api/community/people | Find people |
| GET | /api/products | Gym marketplace |
| POST | /api/products/add | List product |
| GET | /api/goals/:id | User goals |
| POST | /api/goals/add | Add goal |
| GET | /api/dashboard/:id | Dashboard stats |
