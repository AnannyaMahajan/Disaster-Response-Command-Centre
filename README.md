# Disaster Response Command Centre (DRCC)

![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)
![Architecture](https://img.shields.io/badge/Architecture-Object--Oriented-brightgreen.svg)
![Docker](https://img.shields.io/badge/Dockerized-Yes-blue.svg)
![Storage](https://img.shields.io/badge/Storage-JSON-orange.svg)

A production-grade, enterprise console application built for national and regional emergency management agencies (**NDRF, SDRF, DDMA, NGOs**) to coordinate emergency incidents, field rescue operations, relief shelters, supply logistics, volunteer rosters, missing person tracing, and daily tactical situation reporting during severe natural and industrial disasters.

---

## 📌 Features Overview

### 🔐 1. Role-Based Access Control (RBAC) & Security
- **Authentication**: SHA-256 password hashing with 16-byte random salts.
- **Roles**:
  - `Admin`: Full system control, user registration, data backup/restore, incident deletion.
  - `Incident Officer`: Incident reporting, status workflow, rescue team assignment, shelter oversight.
  - `Volunteer Coordinator`: Volunteer corps management, missing person tracing, relief inventory.
- **Audit Logging**: Every action logged to `logs/drcc.log` with user attribution and timestamp.

### 🚨 2. Incident Management (Module 1)
- **Supported Disasters**: Flood, Cyclone, Earthquake, Fire, Landslide, Industrial Accident, Heatwave.
- **Priority Engine**: Auto-computes priority scores (`P1-Critical`, `P2-High`, `P3-Medium`, `P4-Low`) based on casualty scale and severity level.
- **Status Workflow**: Reported → In Progress → Resolved → Closed.
- **Search & Filter**: Search by location, disaster type, ID, or status.

### 🚁 3. Rescue Team Management (Module 2)
- Register squads with team leader, personnel, assigned vehicles, and specialized equipment (e.g., diver gear, hydraulic cutters, inflatable boats).
- Manage availability: `Available`, `Deployed`, `On Standby`, `Maintenance`.
- Mission history audit log per team.

### 🏕️ 4. Shelter Management (Module 3)
- Monitor capacity, occupancy, and calculate real-time free bed availability.
- Track critical stocks: Food rations, water (liters), medical kits.
- Monitor power utilities (Grid, Generator, No Power) and on-site medical staff.

### 📦 5. Relief Inventory (Module 4)
- Track 8 key categories: Medicines, Blankets, Food Packets, Water Bottles, Baby Kits, Tents, Sanitary Kits, Fuel.
- Automated low-stock warning alerts when supplies fall below threshold limits.
- Complete audit trail of intake (`ADD`) and dispatch (`ISSUE`) transactions.

### 🤝 6. Volunteer Management (Module 5)
- Volunteer registration with blood group, contact phone, base district, and skills list.
- Search volunteers by skill (e.g. First Aid, Driving, Swimming, Cooking).
- Duty assignment and status tracking (`Unassigned`, `On Duty`, `Standby`).

### 🔍 7. Missing Person Registry (Module 6)
- Register missing person reports with age, gender, address, last seen details, and guardian contacts.
- Tracing lifecycle: `Missing` → `Found` → `Reunited`.
- Exportable missing person directory.

### 📋 8. Tactical Situation Reports (Module 7)
- Export Daily Situation Reports (SitRep) saved as text artifacts inside `reports/`.
- Aggregates multi-module statistics into a single executive briefing.

### 📊 9. Real-Time Command Dashboard (Module 8)
- High-impact terminal tables rendering operational metrics across all 8 modules.
- Active incident snapshots and low-stock alerts highlighted with ANSI colors.

### 💾 10. Data Maintenance & Backup/Restore
- Atomic JSON persistence via temporary file replacement to prevent data corruption.
- One-click ZIP backup archive creation and restore mechanism.

---

## 🔑 Default Operational User Credentials

Upon first launch, DRCC automatically seeds default accounts:

| Username | Password | Role | Designation |
| :--- | :--- | :--- | :--- |
| `admin` | `Admin@123` | **Admin** | System Administrator |
| `officer1` | `Officer@123` | **Incident Officer** | Tactical Officer R. Sharma |
| `coord1` | `Coord@123` | **Volunteer Coordinator** | Coordination Lead A. Verma |

---

## 📂 Project Folder Structure

```
DRCC/
├── data/                    # JSON Persistence Storage
│   ├── incidents.json
│   ├── shelters.json
│   ├── rescue_teams.json
│   ├── inventory.json
│   ├── volunteers.json
│   ├── missing_people.json
│   └── users.json
├── reports/                 # Generated Situation Reports
├── logs/                    # Audit Logs (drcc.log)
├── backups/                 # Zipped System Backups
├── utils.py                 # Core Utilities, ANSI styling, JSONDataManager, Logger
├── auth.py                  # SHA-256 Auth, Session & Role Permissions
├── incident.py              # Module 1: Incident Management
├── rescue_team.py           # Module 2: Rescue Team Management
├── shelter.py               # Module 3: Shelter Management
├── inventory.py             # Module 4: Relief Inventory
├── volunteer.py             # Module 5: Volunteer Management
├── missing_person.py        # Module 6: Missing Person Registry
├── reports.py               # Module 7: SitRep Generator & Backup/Restore
├── menu.py                  # Module 8: Dashboard & Interactive Menus
├── main.py                  # Application Entry Point
├── Dockerfile               # Production Docker Container Config
├── .dockerignore            # Docker Build Exclusions
├── requirements.txt         # Dependencies (colorama, tabulate)
└── README.md                # Technical Documentation
```

---

## 🚀 Quick Start (Local Execution)

### Prerequisites
- Python 3.12 or higher installed.

### Steps
1. **Clone Repository**:
   ```bash
   git clone https://github.com/your-org/disaster-response-command-center.git
   cd disaster-response-command-center
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run Application**:
   ```bash
   python main.py
   ```

---

## 🐳 Docker Deployment

### Build Container Image
```bash
docker build -t disaster-response .
```

### Run Container Interactively
```bash
docker run -it disaster-response
```

### Run Container with Persistent Data Mount
To persist JSON data across container restarts:
```bash
docker run -it -v $(pwd)/data:/app/data -v $(pwd)/reports:/app/reports disaster-response
```

---

## ☁️ AWS EC2 Deployment Guide

1. **Launch EC2 Instance**:
   - AMI: Ubuntu Server 22.04 LTS / 24.04 LTS (t2.micro / t3.micro).
   - Configure Security Group: SSH (Port 22).

2. **Connect to Instance**:
   ```bash
   ssh -i your-key.pem ubuntu@<your-ec2-public-ip>
   ```

3. **Install Docker on EC2**:
   ```bash
   sudo apt update && sudo apt install -y docker.io git
   sudo systemctl enable --now docker
   sudo usermod -aG docker $USER
   newgrp docker
   ```

4. **Deploy DRCC**:
   ```bash
   git clone https://github.com/your-org/disaster-response-command-center.git
   cd disaster-response-command-center
   docker build -t disaster-response .
   docker run -it disaster-response
   ```

---

## 🛠️ Git Commands & Workflow

```bash
# Initialize & Commit
git init
git add .
git commit -m "feat: complete production-grade disaster response command centre"

# Branching & Push
git branch -M main
git remote add origin https://github.com/your-org/disaster-response-command-center.git
git push -u origin main
```

---

## 🔮 Future Scope & Roadmap

1. **GIS Location Mapping**: Integration with offline Mapbox/OpenStreetMap terminal ASCII mapping for coordinate tracking.
2. **SMS & Emergency Radio Gateway**: Automated SMS broadcasts to volunteers via Twilio or satellite radio interface.
3. **Database Migration**: Seamless transition adapter to PostgreSQL for enterprise multi-node deployment.
