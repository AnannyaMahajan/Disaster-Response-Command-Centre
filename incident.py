"""
Disaster Response Command Centre (DRCC)
Module: incident.py
Description: Module 1 - Incident Management System for reporting, tracking,
             priority scoring, team assignment, searching, and status updates using BaseRepository.
"""

from typing import Dict, List, Optional, Any

from utils import (
    Colors, BaseRepository, INCIDENTS_FILE, audit_log, generate_id,
    get_current_date, get_current_timestamp, format_table, print_header,
    print_msg, prompt_choice, prompt_int, prompt_string
)


# ==========================================
# CONSTANTS & ENUMS
# ==========================================
class DisasterTypes:
    FLOOD = "Flood"
    CYCLONE = "Cyclone"
    EARTHQUAKE = "Earthquake"
    FIRE = "Fire"
    LANDSLIDE = "Landslide"
    INDUSTRIAL_ACCIDENT = "Industrial Accident"
    HEATWAVE = "Heatwave"

    ALL_TYPES = [FLOOD, CYCLONE, EARTHQUAKE, FIRE, LANDSLIDE, INDUSTRIAL_ACCIDENT, HEATWAVE]


class SeverityLevels:
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"

    ALL_SEVERITIES = [LOW, MEDIUM, HIGH, CRITICAL]


class IncidentStatus:
    REPORTED = "Reported"
    IN_PROGRESS = "In Progress"
    RESOLVED = "Resolved"
    CLOSED = "Closed"

    ALL_STATUSES = [REPORTED, IN_PROGRESS, RESOLVED, CLOSED]


# ==========================================
# INCIDENT DATA MODEL
# ==========================================
class Incident:
    """Represents a disaster incident record."""

    def __init__(
        self,
        incident_id: str,
        disaster_type: str,
        location: str,
        severity: str,
        description: str,
        people_affected: int,
        date: str,
        time: str,
        assigned_team: str = "Unassigned",
        status: str = IncidentStatus.REPORTED,
        priority: str = "P3-Medium",
        reported_by: str = "System"
    ):
        self.incident_id = incident_id
        self.disaster_type = disaster_type
        self.location = location
        self.severity = severity
        self.description = description
        self.people_affected = max(0, people_affected)
        self.date = date
        self.time = time
        self.assigned_team = assigned_team
        self.status = status
        self.priority = priority or self.calculate_priority(severity, people_affected)
        self.reported_by = reported_by

    @staticmethod
    def calculate_priority(severity: str, people_affected: int) -> str:
        """Automatically compute operational priority score based on severity and casualty metrics."""
        if severity == SeverityLevels.CRITICAL or people_affected >= 500:
            return "P1-Critical"
        elif severity == SeverityLevels.HIGH or people_affected >= 100:
            return "P2-High"
        elif severity == SeverityLevels.MEDIUM or people_affected >= 20:
            return "P3-Medium"
        else:
            return "P4-Low"

    def to_dict(self) -> Dict[str, Any]:
        """Serialize incident object to dictionary."""
        return {
            "incident_id": self.incident_id,
            "disaster_type": self.disaster_type,
            "location": self.location,
            "severity": self.severity,
            "description": self.description,
            "people_affected": self.people_affected,
            "date": self.date,
            "time": self.time,
            "assigned_team": self.assigned_team,
            "status": self.status,
            "priority": self.priority,
            "reported_by": self.reported_by
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Incident":
        """Instantiate incident object from dictionary."""
        return cls(
            incident_id=data.get("incident_id", ""),
            disaster_type=data.get("disaster_type", DisasterTypes.FLOOD),
            location=data.get("location", ""),
            severity=data.get("severity", SeverityLevels.MEDIUM),
            description=data.get("description", ""),
            people_affected=data.get("people_affected", 0),
            date=data.get("date", get_current_date()),
            time=data.get("time", "00:00:00"),
            assigned_team=data.get("assigned_team", "Unassigned"),
            status=data.get("status", IncidentStatus.REPORTED),
            priority=data.get("priority", "P3-Medium"),
            reported_by=data.get("reported_by", "System")
        )


# ==========================================
# INCIDENT MANAGER
# ==========================================
class IncidentManager:
    """Manages Incident lifecycle, CRUD operations, searching, and status updates."""

    def __init__(self):
        self.repo = BaseRepository(INCIDENTS_FILE, Incident)
        self._seed_sample_incidents()

    def _load_all(self) -> List[Incident]:
        """Helper method exposing repo items for internal modules."""
        return self.repo.get_all()

    def get_incident_by_id(self, incident_id: str) -> Optional[Incident]:
        """Retrieve incident object by ID."""
        return self.repo.find_by_id("incident_id", incident_id)

    def _seed_sample_incidents(self) -> None:
        """Seed initial operational incidents if data store is empty."""
        if not self.repo.get_all():
            sample_data = [
                Incident(
                    incident_id="INC-104921",
                    disaster_type=DisasterTypes.FLOOD,
                    location="Sector 4, Brahmaputra River Basin",
                    severity=SeverityLevels.CRITICAL,
                    description="Flash flood due to cloudburst. 300+ houses submerged.",
                    people_affected=450,
                    date=get_current_date(),
                    time="04:30:00",
                    assigned_team="TEAM-883102",
                    status=IncidentStatus.IN_PROGRESS,
                    priority="P1-Critical",
                    reported_by="officer1"
                ),
                Incident(
                    incident_id="INC-209411",
                    disaster_type=DisasterTypes.FIRE,
                    location="Industrial Zone B, Chemical Depot",
                    severity=SeverityLevels.HIGH,
                    description="Chemical storage tank explosion and structural fire.",
                    people_affected=85,
                    date=get_current_date(),
                    time="07:15:00",
                    assigned_team="Unassigned",
                    status=IncidentStatus.REPORTED,
                    priority="P2-High",
                    reported_by="admin"
                )
            ]
            self.repo.save_all(sample_data)

    def report_incident(self, reporter_username: str) -> Optional[Incident]:
        """Interactive prompt to record a new disaster incident."""
        print_header("Report New Emergency Disaster Incident")

        disaster_type = prompt_choice("Select Disaster Type", DisasterTypes.ALL_TYPES)
        location = prompt_string("Enter Location / Coordinates", min_length=3)
        severity = prompt_choice("Select Severity Level", SeverityLevels.ALL_SEVERITIES)
        description = prompt_string("Enter Incident Description", min_length=5)
        people_affected = prompt_int("Estimated Number of People Affected", min_value=0, default=0)

        incident_id = generate_id("INC")
        now_stamp = get_current_timestamp().split(" ")
        date_str = now_stamp[0]
        time_str = now_stamp[1] if len(now_stamp) > 1 else "00:00:00"

        priority = Incident.calculate_priority(severity, people_affected)

        new_inc = Incident(
            incident_id=incident_id,
            disaster_type=disaster_type,
            location=location,
            severity=severity,
            description=description,
            people_affected=people_affected,
            date=date_str,
            time=time_str,
            assigned_team="Unassigned",
            status=IncidentStatus.REPORTED,
            priority=priority,
            reported_by=reporter_username
        )

        if self.repo.add(new_inc):
            print_msg(f"Incident '{incident_id}' logged successfully! Priority: {priority}", "success")
            audit_log("INCIDENT_REPORTED", reporter_username, f"ID: {incident_id} | Type: {disaster_type} | Location: {location}")
            return new_inc
        else:
            print_msg("Failed to save incident record.", "error")
            return None

    def view_all_incidents(self) -> None:
        """Display formatted table of all recorded incidents."""
        incidents = self.repo.get_all()
        if not incidents:
            print_msg("No incidents registered in system.", "warning")
            return

        headers = ["Incident ID", "Disaster Type", "Location", "Severity", "Affected", "Priority", "Status", "Assigned Team"]
        rows = []
        for inc in incidents:
            status_str = inc.status
            if inc.status == IncidentStatus.REPORTED:
                status_str = Colors.colorize(inc.status, Colors.YELLOW)
            elif inc.status == IncidentStatus.IN_PROGRESS:
                status_str = Colors.colorize(inc.status, Colors.CYAN)
            elif inc.status in [IncidentStatus.RESOLVED, IncidentStatus.CLOSED]:
                status_str = Colors.colorize(inc.status, Colors.GREEN)

            rows.append([
                inc.incident_id,
                inc.disaster_type,
                inc.location[:25] + "..." if len(inc.location) > 25 else inc.location,
                inc.severity,
                str(inc.people_affected),
                inc.priority,
                status_str,
                inc.assigned_team
            ])

        format_table(headers, rows, "MASTER DISASTER INCIDENT REGISTER")

    def search_incidents(self) -> None:
        """Search incidents by ID, Location, Disaster Type, or Status."""
        print_header("Search Incident Database")
        keyword = prompt_string("Enter search term (ID, Location, Disaster Type, or Status)").lower()

        incidents = self.repo.get_all()
        matches = [
            inc for inc in incidents
            if keyword in inc.incident_id.lower()
            or keyword in inc.location.lower()
            or keyword in inc.disaster_type.lower()
            or keyword in inc.status.lower()
            or keyword in inc.severity.lower()
        ]

        if not matches:
            print_msg(f"No incidents matching query '{keyword}'.", "warning")
            return

        headers = ["Incident ID", "Type", "Location", "Severity", "Affected", "Priority", "Status", "Team"]
        rows = [
            [inc.incident_id, inc.disaster_type, inc.location, inc.severity, str(inc.people_affected), inc.priority, inc.status, inc.assigned_team]
            for inc in matches
        ]
        format_table(headers, rows, f"SEARCH RESULTS ({len(matches)} matches)")

    def update_status(self, current_user: str, rescue_mgr: Optional[Any] = None) -> bool:
        """Update operational status of an incident."""
        print_header("Update Incident Status")
        inc_id = prompt_string("Enter Incident ID to update (e.g. INC-XXXXXX)").upper()

        target = self.repo.find_by_id("incident_id", inc_id)
        if not target:
            print_msg(f"Incident ID '{inc_id}' not found.", "error")
            return False

        print(f"\n{Colors.BOLD}Current Incident Details:{Colors.RESET}")
        print(f"  ID: {target.incident_id} | Type: {target.disaster_type} | Status: {target.status}")
        print(f"  Location: {target.location} | Assigned Team: {target.assigned_team}")

        new_status = prompt_choice("Select New Status", IncidentStatus.ALL_STATUSES, default=target.status)
        target.status = new_status

        if new_status in [IncidentStatus.RESOLVED, IncidentStatus.CLOSED] and rescue_mgr:
            rescue_mgr.release_team_by_incident(inc_id)

        if self.repo.update("incident_id", inc_id, target):
            print_msg(f"Incident '{inc_id}' status updated to '{new_status}'.", "success")
            audit_log("INCIDENT_STATUS_UPDATE", current_user, f"ID: {inc_id} -> {new_status}")
            return True
        return False

    def assign_team_to_incident(self, incident_id: str, team_id: str) -> bool:
        """Programmatically set assigned rescue team ID for an incident."""
        target = self.repo.find_by_id("incident_id", incident_id)
        if target:
            target.assigned_team = team_id
            if target.status == IncidentStatus.REPORTED:
                target.status = IncidentStatus.IN_PROGRESS
            return self.repo.update("incident_id", incident_id, target)
        return False

    def release_team_from_incident(self, incident_id: str) -> bool:
        """Programmatically unassign rescue team from an incident."""
        target = self.repo.find_by_id("incident_id", incident_id)
        if target:
            target.assigned_team = "Unassigned"
            return self.repo.update("incident_id", incident_id, target)
        return False

    def close_incident(self, current_user: str, rescue_mgr: Optional[Any] = None) -> bool:
        """Mark incident as officially resolved and closed."""
        print_header("Close Disaster Incident")
        inc_id = prompt_string("Enter Incident ID to Close").upper()

        target = self.repo.find_by_id("incident_id", inc_id)
        if not target:
            print_msg(f"Incident '{inc_id}' not found.", "error")
            return False

        target.status = IncidentStatus.CLOSED
        if rescue_mgr:
            rescue_mgr.release_team_by_incident(inc_id)

        if self.repo.update("incident_id", inc_id, target):
            print_msg(f"Incident '{inc_id}' has been CLOSED.", "success")
            audit_log("INCIDENT_CLOSED", current_user, f"ID: {inc_id}")
            return True
        return False

    def delete_incident(self, current_user: str) -> bool:
        """Delete an incident record (Admin permission required)."""
        print_header("Delete Incident Record (Admin Operation)")
        inc_id = prompt_string("Enter Incident ID to Delete").upper()

        target = self.repo.find_by_id("incident_id", inc_id)
        if not target:
            print_msg(f"Incident '{inc_id}' not found.", "error")
            return False

        confirm = prompt_string(f"Are you sure you want to PERMANENTLY delete incident '{inc_id}'? (yes/no)").lower()
        if confirm != "yes":
            print_msg("Delete operation cancelled.", "info")
            return False

        if self.repo.delete("incident_id", inc_id):
            print_msg(f"Incident '{inc_id}' deleted from database.", "success")
            audit_log("INCIDENT_DELETED", current_user, f"ID: {inc_id}")
            return True
        return False
