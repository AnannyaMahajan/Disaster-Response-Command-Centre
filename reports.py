"""
Disaster Response Command Centre (DRCC)
Module: reports.py
Description: Module 7 - Situation Reports (SitRep) generator & System Backup/Restore operations.
             Exports tactical emergency summaries into reports/ directory.
"""

import os
from pathlib import Path
from typing import Dict, Any

from utils import (
    Colors, JSONDataManager, REPORTS_DIR, audit_log, get_current_timestamp,
    format_table, print_header, print_msg, prompt_string
)

from incident import IncidentManager, IncidentStatus
from rescue_team import RescueTeamManager, TeamAvailability
from shelter import ShelterManager
from inventory import InventoryManager
from volunteer import VolunteerManager, VolunteerAvailability
from missing_person import MissingPersonManager, PersonStatus


class ReportGenerator:
    """Generates situational reports and handles data maintenance backups."""

    def __init__(
        self,
        incident_mgr: IncidentManager,
        rescue_mgr: RescueTeamManager,
        shelter_mgr: ShelterManager,
        inventory_mgr: InventoryManager,
        volunteer_mgr: VolunteerManager,
        missing_mgr: MissingPersonManager
    ):
        self.incident_mgr = incident_mgr
        self.rescue_mgr = rescue_mgr
        self.shelter_mgr = shelter_mgr
        self.inventory_mgr = inventory_mgr
        self.volunteer_mgr = volunteer_mgr
        self.missing_mgr = missing_mgr

    def generate_daily_sitrep(self, current_user: str) -> str:
        """Generate and save Daily Situation Report (SitRep)."""
        print_header("Generating Daily Tactical Situation Report (SitRep)")

        incidents = self.incident_mgr._load_all()
        teams = self.rescue_mgr._load_all()
        shelters = self.shelter_mgr._load_all()
        inventory = self.inventory_mgr._load_all()
        volunteers = self.volunteer_mgr._load_all()
        missing_people = self.missing_mgr._load_all()

        # Compute Metrics
        total_incidents = len(incidents)
        active_incidents = len([i for i in incidents if i.status in [IncidentStatus.REPORTED, IncidentStatus.IN_PROGRESS]])
        closed_incidents = len([i for i in incidents if i.status in [IncidentStatus.RESOLVED, IncidentStatus.CLOSED]])
        total_affected = sum(i.people_affected for i in incidents)

        active_teams = len([t for t in teams if t.availability == TeamAvailability.DEPLOYED])
        total_teams = len(teams)

        total_shelters = len(shelters)
        total_capacity = sum(s.capacity for s in shelters)
        total_occupancy = sum(s.occupancy for s in shelters)
        free_beds = sum(s.available_beds for s in shelters)

        missing_count = len([p for p in missing_people if p.status == PersonStatus.MISSING])
        found_count = len([p for p in missing_people if p.status in [PersonStatus.FOUND, PersonStatus.REUNITED]])

        available_volunteers = len([v for v in volunteers if v.availability == VolunteerAvailability.AVAILABLE])
        active_volunteers = len([v for v in volunteers if v.availability == VolunteerAvailability.ASSIGNED])

        low_stock_count = len([i for i in inventory if i.is_low_stock])

        timestamp_str = get_current_timestamp()
        file_timestamp = timestamp_str.replace("-", "").replace(" ", "_").replace(":", "")
        report_filename = f"sitrep_{file_timestamp}.txt"
        report_path = REPORTS_DIR / report_filename

        sitrep_content = f"""======================================================================
DISASTER RESPONSE COMMAND CENTRE (DRCC)
NATIONAL TACTICAL SITUATION REPORT (SITREP)
Generated At: {timestamp_str}
Reporting Officer: {current_user}
======================================================================

1. INCIDENT MANAGEMENT OVERVIEW
----------------------------------------------------------------------
Total Incidents Logged   : {total_incidents}
Active Incidents         : {active_incidents}
Resolved/Closed Incidents: {closed_incidents}
Estimated Affected Pop.  : {total_affected:,}

2. RESCUE & FIELD DEPLOYMENT
----------------------------------------------------------------------
Total Rescue Teams       : {total_teams}
Active Deployed Squads   : {active_teams}
Standby / Available      : {total_teams - active_teams}

3. RELIEF SHELTER & OCCUPANCY
----------------------------------------------------------------------
Total Shelters Operating : {total_shelters}
Total Camp Capacity      : {total_capacity:,} Beds
Current Occupancy        : {total_occupancy:,} People
Available Free Beds      : {free_beds:,} Beds

4. MISSING PERSON TRACING REGISTRY
----------------------------------------------------------------------
Total Cases Reported     : {len(missing_people)}
Currently Missing        : {missing_count}
Traced / Reunited        : {found_count}

5. VOLUNTEER CORPS STATUS
----------------------------------------------------------------------
Total Registered         : {len(volunteers)}
Available for Duty       : {available_volunteers}
On Active Duty           : {active_volunteers}

6. RELIEF INVENTORY DEPOT
----------------------------------------------------------------------
Inventory Line Items     : {len(inventory)}
Critical Low-Stock Alerts: {low_stock_count}

======================================================================
END OF SITUATION REPORT
======================================================================
"""

        try:
            REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(sitrep_content)

            print(f"\n{Colors.CYAN}{sitrep_content}{Colors.RESET}")
            print_msg(f"Report successfully saved to: {report_path}", "success")
            audit_log("REPORT_GENERATED", current_user, f"SitRep: {report_filename}")
            return str(report_path)
        except OSError as e:
            print_msg(f"Failed to save sitrep file: {e}", "error")
            return ""

    def run_backup(self, current_user: str) -> None:
        """Create full ZIP archive backup of all JSON data files."""
        print_header("Create System Data Backup")
        success, backup_path = JSONDataManager.create_backup()
        if success:
            print_msg(f"Backup created successfully: {backup_path}", "success")
            audit_log("SYSTEM_BACKUP_CREATED", current_user, f"Path: {backup_path}")
        else:
            print_msg(f"Backup failed: {backup_path}", "error")

    def run_restore(self, current_user: str) -> None:
        """Restore JSON data files from a backup ZIP archive."""
        print_header("Restore System Data from Backup Archive")
        backup_file = prompt_string("Enter full path or filename of backup ZIP file", min_length=3)

        success, msg = JSONDataManager.restore_backup(backup_file)
        if success:
            print_msg(msg, "success")
            audit_log("SYSTEM_DATA_RESTORED", current_user, f"File: {backup_file}")
        else:
            print_msg(msg, "error")
