# Lagos State Residential Waste Management Platform

Web-based Final Year Project connecting Lagos estate residents, Private Sector Participant (PSP) waste operators, collection drivers, and administrators using **Django + DRF**, **React (TypeScript + Vite)**, **MySQL**, and **Leaflet + OpenStreetMap + OSRM**.

## Architecture Highlights
- **Backend (`backend/`)**: Modular monolith organized by domain (`accounts`, `zones`, `psp`, `pickups`, `dispatch`, `audit`).
- **Frontend (`frontend/`)**: Role-scoped SPA (`/resident`, `/psp`, `/driver`, `/admin`) with interactive Leaflet maps and browser GPS tracking.
- **Database**: MySQL 8 (`DB_ENGINE=mysql` in `.env`) with SQLite fallback (`DB_ENGINE=sqlite` or automated tests).

## Quick Start

### 1. Database (MySQL)
Create `lagos_waste_db` in your local MySQL / XAMPP instance or run:
```bash
docker compose up -d
```
Copy `.env.example` to `.env` and update `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` as needed.

### 2. Backend (Django + DRF)
```powershell
backend\.venv\Scripts\python.exe backend\manage.py migrate
backend\.venv\Scripts\python.exe backend\manage.py seed_lagos
backend\.venv\Scripts\python.exe backend\manage.py runserver
```
API docs are available at `http://127.0.0.1:8000/api/docs/`.

### 3. Frontend (React + Vite)
```powershell
npm --prefix frontend run dev
```
Open `http://localhost:5173`.

## Demo Accounts (after `seed_lagos`)
Password for all seeded accounts: `Password123!`
- **Resident**: `resident@lekki.ng`
- **PSP Manager**: `manager@ekoclean.ng`
- **Driver**: `driver@ekoclean.ng`
- **Admin**: `admin@lagoswaste.ng`
