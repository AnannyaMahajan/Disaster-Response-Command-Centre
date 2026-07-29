"""
Disaster Response Command Centre (DRCC)
Module: server.py
Description: Embedded HTTP REST API Server & Static Web Host.
             Serves the DRCC Enterprise Web Dashboard and connects seamlessly to DRCC backend managers.
"""

import http.server
import json
import os
import socketserver
import urllib.parse
from pathlib import Path
from typing import Any, Dict

from auth import AuthManager, Roles
from incident import IncidentManager, IncidentStatus
from rescue_team import RescueTeamManager, TeamAvailability
from shelter import ShelterManager
from inventory import InventoryManager, InventoryCategories
from volunteer import VolunteerManager, VolunteerAvailability
from missing_person import MissingPersonManager, PersonStatus
from reports import ReportGenerator
from utils import JSONDataManager, logger, DATA_DIR, REPORTS_DIR

PORT = 8080
WEB_DIR = Path(__file__).resolve().parent / "web"


# Instantiate backend managers
auth_mgr = AuthManager()
incident_mgr = IncidentManager()
rescue_mgr = RescueTeamManager()
shelter_mgr = ShelterManager()
inventory_mgr = InventoryManager()
volunteer_mgr = VolunteerManager()
missing_mgr = MissingPersonManager()
report_gen = ReportGenerator(
    incident_mgr, rescue_mgr, shelter_mgr, inventory_mgr, volunteer_mgr, missing_mgr
)


class DRCCRequestHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP Request Handler providing REST APIs and static Web Dashboard hosting."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def log_message(self, format, *args):
        """Redirect HTTP server logs to centralized DRCC logger."""
        logger.info(f"HTTP Server - {format % args}")

    def _send_json(self, data: Any, status_code: int = 200) -> None:
        """Send JSON response with CORS headers."""
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        """Handle CORS pre-flight requests."""
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        """Route GET requests to REST API or static files."""
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        if path == "/api/stats":
            self._handle_get_stats()
        elif path == "/api/incidents":
            incidents = [i.to_dict() for i in incident_mgr.repo.get_all()]
            self._send_json({"success": True, "data": incidents})
        elif path == "/api/rescue-teams":
            teams = [t.to_dict() for t in rescue_mgr.repo.get_all()]
            self._send_json({"success": True, "data": teams})
        elif path == "/api/shelters":
            shelters = [s.to_dict() for s in shelter_mgr.repo.get_all()]
            self._send_json({"success": True, "data": shelters})
        elif path == "/api/inventory":
            items = [i.to_dict() for i in inventory_mgr.repo.get_all()]
            self._send_json({"success": True, "data": items})
        elif path == "/api/volunteers":
            vols = [v.to_dict() for v in volunteer_mgr.repo.get_all()]
            self._send_json({"success": True, "data": vols})
        elif path == "/api/missing-persons":
            people = [p.to_dict() for p in missing_mgr.repo.get_all()]
            self._send_json({"success": True, "data": people})
        elif path == "/api/users":
            users = JSONDataManager.read_json(DATA_DIR / "users.json", list)
            # Remove salt and password hashes for security
            clean_users = [
                {"username": u["username"], "full_name": u["full_name"], "role": u["role"], "email": u["email"], "last_login": u["last_login"]}
                for u in users
            ]
            self._send_json({"success": True, "data": clean_users})
        else:
            # Serve static web files
            if path == "/":
                self.path = "/index.html"
            super().do_GET()

    def do_POST(self):
        """Route POST requests for data creation and authentication."""
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        content_length = int(self.headers.get("Content-Length", 0))
        body_raw = self.rfile.read(content_length).decode("utf-8") if content_length > 0 else "{}"
        try:
            body = json.loads(body_raw)
        except json.JSONDecodeError:
            body = {}

        if path == "/api/auth/login":
            username = body.get("username", "")
            password = body.get("password", "")
            if auth_mgr.login(username, password):
                user = auth_mgr.current_user
                self._send_json({"success": True, "user": user.to_dict()})
            else:
                self._send_json({"success": False, "message": "Invalid credentials."}, status_code=401)

        elif path == "/api/incidents":
            reporter = body.get("reported_by", "Web Operator")
            disaster_type = body.get("disaster_type", "Flood")
            location = body.get("location", "Sector 1")
            severity = body.get("severity", "Medium")
            description = body.get("description", "Disaster reported via dashboard")
            people_affected = int(body.get("people_affected", 0))

            from utils import generate_id, get_current_timestamp
            inc_id = generate_id("INC")
            now_stamp = get_current_timestamp().split(" ")
            
            from incident import Incident
            new_inc = Incident(
                incident_id=inc_id,
                disaster_type=disaster_type,
                location=location,
                severity=severity,
                description=description,
                people_affected=people_affected,
                date=now_stamp[0],
                time=now_stamp[1] if len(now_stamp) > 1 else "00:00:00",
                reported_by=reporter
            )
            incident_mgr.repo.add(new_inc)
            self._send_json({"success": True, "data": new_inc.to_dict()})

        elif path == "/api/reports/sitrep":
            user = body.get("user", "admin")
            filepath = report_gen.generate_daily_sitrep(user)
            self._send_json({"success": True, "filepath": filepath})

        elif path == "/api/reports/backup":
            user = body.get("user", "admin")
            ok, zip_path = JSONDataManager.create_backup()
            self._send_json({"success": ok, "backup_file": zip_path})

        else:
            self._send_json({"success": False, "message": "Endpoint not found."}, status_code=404)

    def do_PUT(self):
        """Route PUT requests for status and item updates."""
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        content_length = int(self.headers.get("Content-Length", 0))
        body_raw = self.rfile.read(content_length).decode("utf-8") if content_length > 0 else "{}"
        try:
            body = json.loads(body_raw)
        except json.JSONDecodeError:
            body = {}

        if path == "/api/incidents/status":
            inc_id = body.get("incident_id")
            new_status = body.get("status")
            target = incident_mgr.get_incident_by_id(inc_id)
            if target:
                target.status = new_status
                if new_status in [IncidentStatus.RESOLVED, IncidentStatus.CLOSED]:
                    rescue_mgr.release_team_by_incident(inc_id)
                incident_mgr.repo.update("incident_id", inc_id, target)
                self._send_json({"success": True, "data": target.to_dict()})
            else:
                self._send_json({"success": False, "message": "Incident not found"}, status_code=404)

        elif path == "/api/rescue-teams/deploy":
            team_id = body.get("team_id")
            inc_id = body.get("incident_id")

            # Validate target incident
            if not incident_mgr.get_incident_by_id(inc_id):
                self._send_json({"success": False, "message": f"Incident '{inc_id}' does not exist."}, status_code=400)
                return

            team = rescue_mgr.repo.find_by_id("team_id", team_id)
            if team:
                team.availability = TeamAvailability.DEPLOYED
                team.current_incident = inc_id
                rescue_mgr.repo.update("team_id", team_id, team)
                incident_mgr.assign_team_to_incident(inc_id, team_id)
                self._send_json({"success": True, "data": team.to_dict()})
            else:
                self._send_json({"success": False, "message": "Team not found"}, status_code=404)

        elif path == "/api/missing-persons/status":
            person_id = body.get("person_id")
            new_status = body.get("status")
            target = missing_mgr.repo.find_by_id("person_id", person_id)
            if target:
                target.status = new_status
                missing_mgr.repo.update("person_id", person_id, target)
                self._send_json({"success": True, "data": target.to_dict()})
            else:
                self._send_json({"success": False, "message": "Person record not found"}, status_code=404)
        else:
            self._send_json({"success": False, "message": "Endpoint not found."}, status_code=404)

    def _handle_get_stats(self):
        """Return aggregated operational metrics for Web Dashboard."""
        incidents = incident_mgr.repo.get_all()
        teams = rescue_mgr.repo.get_all()
        shelters = shelter_mgr.repo.get_all()
        inventory = inventory_mgr.repo.get_all()
        volunteers = volunteer_mgr.repo.get_all()
        missing = missing_mgr.repo.get_all()

        stats = {
            "total_incidents": len(incidents),
            "active_incidents": len([i for i in incidents if i.status in [IncidentStatus.REPORTED, IncidentStatus.IN_PROGRESS]]),
            "critical_incidents": len([i for i in incidents if i.priority == "P1-Critical"]),
            "people_affected": sum(i.people_affected for i in incidents),
            "total_teams": len(teams),
            "deployed_teams": len([t for t in teams if t.availability == TeamAvailability.DEPLOYED]),
            "total_shelters": len(shelters),
            "total_capacity": sum(s.capacity for s in shelters),
            "total_occupancy": sum(s.occupancy for s in shelters),
            "available_beds": sum(s.available_beds for s in shelters),
            "total_volunteers": len(volunteers),
            "active_volunteers": len([v for v in volunteers if v.availability == VolunteerAvailability.ASSIGNED]),
            "total_missing": len(missing),
            "currently_missing": len([p for p in missing if p.status == PersonStatus.MISSING]),
            "found_reunited": len([p for p in missing if p.status in [PersonStatus.FOUND, PersonStatus.REUNITED]]),
            "low_stock_alerts": len([item for item in inventory if item.is_low_stock])
        }
        self._send_json({"success": True, "stats": stats})


def start_server(port: int = PORT):
    """Start HTTP REST API and Static Dashboard web server."""
    WEB_DIR.mkdir(parents=True, exist_ok=True)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("0.0.0.0", port), DRCCRequestHandler) as httpd:
        print(f"\n=======================================================")
        print(f" DRCC ENTERPRISE WEB DASHBOARD SERVER RUNNING")
        print(f" Access Dashboard at: http://localhost:{port}")
        print(f" API Base Endpoint  : http://localhost:{port}/api/stats")
        print(f"=======================================================\n")
        logger.info(f"Started DRCC Web Server on port {port}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down DRCC Web Server...")
            httpd.shutdown()


if __name__ == "__main__":
    start_server()
