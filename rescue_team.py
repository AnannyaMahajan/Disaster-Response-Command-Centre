"""
Disaster Response Command Centre (DRCC)
Module: rescue_team.py
Description: Module 2 - Rescue Team Management System for team registration,
             deployment assignment with referential integrity validation, vehicle & equipment tracking, and mission logs.
"""

from typing import Dict, List, Optional, Any

from utils import (
    Colors, BaseRepository, RESCUE_TEAMS_FILE, audit_log, generate_id,
    get_current_timestamp, format_table, print_header, print_msg,
    prompt_choice, prompt_string
)


# ==========================================
# CONSTANTS & ENUMS
# ==========================================
class TeamAvailability:
    AVAILABLE = "Available"
    DEPLOYED = "Deployed"
    ON_STANDBY = "On Standby"
    MAINTENANCE = "Maintenance"

    ALL_STATUSES = [AVAILABLE, DEPLOYED, ON_STANDBY, MAINTENANCE]


# ==========================================
# RESCUE TEAM DATA MODEL
# ==========================================
class RescueTeam:
    """Represents an emergency rescue squad."""

    def __init__(
        self,
        team_id: str,
        leader: str,
        members: List[str],
        vehicle: str,
        equipment: List[str],
        availability: str = TeamAvailability.AVAILABLE,
        current_incident: str = "None",
        mission_history: Optional[List[Dict[str, str]]] = None
    ):
        self.team_id = team_id
        self.leader = leader
        self.members = members
        self.vehicle = vehicle
        self.equipment = equipment
        self.availability = availability
        self.current_incident = current_incident
        self.mission_history = mission_history or []

    def to_dict(self) -> Dict[str, Any]:
        """Serialize rescue team object to dictionary."""
        return {
            "team_id": self.team_id,
            "leader": self.leader,
            "members": self.members,
            "vehicle": self.vehicle,
            "equipment": self.equipment,
            "availability": self.availability,
            "current_incident": self.current_incident,
            "mission_history": self.mission_history
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RescueTeam":
        """Instantiate rescue team object from dictionary."""
        return cls(
            team_id=data.get("team_id", ""),
            leader=data.get("leader", ""),
            members=data.get("members", []),
            vehicle=data.get("vehicle", "Standard Rescue Van"),
            equipment=data.get("equipment", []),
            availability=data.get("availability", TeamAvailability.AVAILABLE),
            current_incident=data.get("current_incident", "None"),
            mission_history=data.get("mission_history", [])
        )


# ==========================================
# RESCUE TEAM MANAGER
# ==========================================
class RescueTeamManager:
    """Manages Rescue Team registration, deployment, mission tracking, and availability."""

    def __init__(self):
        self.repo = BaseRepository(RESCUE_TEAMS_FILE, RescueTeam)
        self._seed_sample_teams()

    def _load_all(self) -> List[RescueTeam]:
        """Helper to return all rescue teams."""
        return self.repo.get_all()

    def get_all(self) -> List[RescueTeam]:
        """Public getter to return all rescue teams."""
        return self.repo.get_all()

    def _seed_sample_teams(self) -> None:
        """Seed initial rescue teams if data file is empty."""
        if not self.repo.get_all():
            sample_teams = [
                RescueTeam(
                    team_id="TEAM-883102",
                    leader="Cmdr. Rajesh Kumar",
                    members=["A. Singh", "V. Patel", "M. Das", "S. Roy"],
                    vehicle="NDRF Heavy Amphibious Truck #4",
                    equipment=["Inflatable Boats", "Life Jackets", "Diver Gear", "Satellite Comms"],
                    availability=TeamAvailability.DEPLOYED,
                    current_incident="INC-104921",
                    mission_history=[
                        {"incident_id": "INC-104921", "assigned_at": get_current_timestamp(), "status": "Active"}
                    ]
                ),
                RescueTeam(
                    team_id="TEAM-552019",
                    leader="Capt. Meera Nair",
                    members=["P. Joshi", "K. Reddy", "R. Gupta"],
                    vehicle="Tactical Fire Tender & Rescue Rig",
                    equipment=["Hydraulic Cutters", "Thermal Cameras", "HAZMAT Suits"],
                    availability=TeamAvailability.AVAILABLE,
                    current_incident="None",
                    mission_history=[]
                )
            ]
            self.repo.save_all(sample_teams)

    def register_team(self, current_user: str) -> Optional[RescueTeam]:
        """Register a new rescue team in the system."""
        print_header("Register New Emergency Rescue Team")

        leader = prompt_string("Enter Team Leader Name", min_length=3)
        members_raw = prompt_string("Enter Team Members (comma separated)", min_length=3)
        members = [m.strip() for m in members_raw.split(",") if m.strip()]

        vehicle = prompt_string("Enter Assigned Vehicle Details", min_length=3)
        equip_raw = prompt_string("Enter Equipment Carried (comma separated)", min_length=3)
        equipment = [e.strip() for e in equip_raw.split(",") if e.strip()]

        team_id = generate_id("TEAM")

        new_team = RescueTeam(
            team_id=team_id,
            leader=leader,
            members=members,
            vehicle=vehicle,
            equipment=equipment,
            availability=TeamAvailability.AVAILABLE,
            current_incident="None"
        )

        if self.repo.add(new_team):
            print_msg(f"Rescue Team '{team_id}' ({leader}) registered successfully!", "success")
            audit_log("TEAM_REGISTERED", current_user, f"ID: {team_id} | Leader: {leader}")
            return new_team
        else:
            print_msg("Failed to register team.", "error")
            return None

    def view_all_teams(self) -> None:
        """Display list of all rescue teams."""
        teams = self.repo.get_all()
        if not teams:
            print_msg("No rescue teams registered.", "warning")
            return

        headers = ["Team ID", "Leader", "Members Count", "Vehicle", "Availability", "Active Mission"]
        rows = []
        for team in teams:
            avail_str = team.availability
            if team.availability == TeamAvailability.AVAILABLE:
                avail_str = Colors.colorize(team.availability, Colors.GREEN)
            elif team.availability == TeamAvailability.DEPLOYED:
                avail_str = Colors.colorize(team.availability, Colors.YELLOW)
            elif team.availability == TeamAvailability.MAINTENANCE:
                avail_str = Colors.colorize(team.availability, Colors.RED)

            rows.append([
                team.team_id,
                team.leader,
                str(len(team.members)),
                team.vehicle,
                avail_str,
                team.current_incident
            ])

        format_table(headers, rows, "MASTER RESCUE TEAM DIRECTORY")

    def assign_team(self, current_user: str, incident_manager: Any) -> bool:
        """Assign an available rescue team to a specific incident with referential integrity validation."""
        print_header("Deploy Rescue Team to Incident")
        team_id = prompt_string("Enter Rescue Team ID to Deploy").upper()

        team = self.repo.find_by_id("team_id", team_id)
        if not team:
            print_msg(f"Rescue Team '{team_id}' not found.", "error")
            return False

        if team.availability == TeamAvailability.DEPLOYED:
            print_msg(f"Team '{team_id}' is ALREADY deployed to incident '{team.current_incident}'.", "error")
            return False

        incident_id = prompt_string("Enter Target Incident ID (e.g. INC-XXXXXX)").upper()

        # REFERENTIAL INTEGRITY CHECK: Verify target incident exists
        target_incident = incident_manager.get_incident_by_id(incident_id)
        if not target_incident:
            print_msg(f"Referential Error: Target Incident ID '{incident_id}' does NOT exist in Incident Register.", "error")
            return False

        team.availability = TeamAvailability.DEPLOYED
        team.current_incident = incident_id
        team.mission_history.append({
            "incident_id": incident_id,
            "assigned_at": get_current_timestamp(),
            "status": "Active"
        })

        if self.repo.update("team_id", team_id, team):
            # Also update incident record
            incident_manager.assign_team_to_incident(incident_id, team_id)
            print_msg(f"Team '{team_id}' deployed to Incident '{incident_id}'!", "success")
            audit_log("TEAM_DEPLOYED", current_user, f"Team: {team_id} -> Incident: {incident_id}")
            return True
        return False

    def release_team(self, current_user: str, incident_manager: Any) -> bool:
        """Release a deployed team back to Available status."""
        print_header("Release Rescue Team from Deployment")
        team_id = prompt_string("Enter Rescue Team ID to Release").upper()

        team = self.repo.find_by_id("team_id", team_id)
        if not team:
            print_msg(f"Rescue Team '{team_id}' not found.", "error")
            return False

        if team.availability != TeamAvailability.DEPLOYED:
            print_msg(f"Team '{team_id}' is not currently deployed (Status: {team.availability}).", "warning")

        old_incident = team.current_incident
        team.availability = TeamAvailability.AVAILABLE
        team.current_incident = "None"

        # Update last mission record
        if team.mission_history:
            team.mission_history[-1]["released_at"] = get_current_timestamp()
            team.mission_history[-1]["status"] = "Completed"

        if self.repo.update("team_id", team_id, team):
            if old_incident != "None":
                incident_manager.release_team_from_incident(old_incident)
            print_msg(f"Team '{team_id}' released and marked AVAILABLE.", "success")
            audit_log("TEAM_RELEASED", current_user, f"Team: {team_id} released from {old_incident}")
            return True
        return False

    def release_team_by_incident(self, incident_id: str) -> None:
        """Cascading helper: Auto-release any team deployed to a closed incident."""
        teams = self.repo.get_all()
        for team in teams:
            if team.current_incident.upper() == incident_id.upper() and team.availability == TeamAvailability.DEPLOYED:
                team.availability = TeamAvailability.AVAILABLE
                team.current_incident = "None"
                if team.mission_history:
                    team.mission_history[-1]["released_at"] = get_current_timestamp()
                    team.mission_history[-1]["status"] = "Auto-Released (Incident Closed)"
                self.repo.update("team_id", team.team_id, team)

    def search_teams(self) -> None:
        """Search rescue teams by Leader, Vehicle, Equipment, or ID."""
        print_header("Search Rescue Teams")
        keyword = prompt_string("Enter search term").lower()

        teams = self.repo.get_all()
        matches = [
            t for t in teams
            if keyword in t.team_id.lower()
            or keyword in t.leader.lower()
            or keyword in t.vehicle.lower()
            or any(keyword in m.lower() for m in t.members)
            or any(keyword in e.lower() for e in t.equipment)
        ]

        if not matches:
            print_msg("No matching rescue teams found.", "warning")
            return

        headers = ["Team ID", "Leader", "Members", "Vehicle", "Status", "Active Incident"]
        rows = [
            [t.team_id, t.leader, ", ".join(t.members), t.vehicle, t.availability, t.current_incident]
            for t in matches
        ]
        format_table(headers, rows, f"SEARCH RESULTS ({len(matches)} matches)")

    def view_mission_history(self) -> None:
        """Display mission logs for a specific rescue team."""
        print_header("View Team Mission History")
        team_id = prompt_string("Enter Rescue Team ID").upper()

        team = self.repo.find_by_id("team_id", team_id)
        if not team:
            print_msg(f"Team '{team_id}' not found.", "error")
            return

        print(f"\n{Colors.BOLD}Rescue Team Summary:{Colors.RESET} {team.team_id} | Leader: {team.leader}")
        print(f"Vehicle: {team.vehicle} | Status: {team.availability}")
        print(f"Equipment: {', '.join(team.equipment)}")

        if not team.mission_history:
            print_msg("No mission history recorded for this team.", "info")
            return

        headers = ["Incident ID", "Assigned At", "Released At", "Status"]
        rows = [
            [m.get("incident_id"), m.get("assigned_at"), m.get("released_at", "Ongoing"), m.get("status")]
            for m in team.mission_history
        ]
        format_table(headers, rows, f"MISSION HISTORY FOR {team_id}")
