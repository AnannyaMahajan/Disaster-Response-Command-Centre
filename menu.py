"""
Disaster Response Command Centre (DRCC)
Module: menu.py
Description: Interactive CLI menu navigation, Dashboard renderer, and module menu handlers.
"""

import sys
from typing import Optional

from utils import (
    Colors, clear_screen, format_table, print_banner, print_header,
    print_msg, prompt_choice, prompt_int, prompt_string
)

from auth import AuthManager, Roles
from incident import IncidentManager, IncidentStatus
from rescue_team import RescueTeamManager, TeamAvailability
from shelter import ShelterManager
from inventory import InventoryManager
from volunteer import VolunteerManager, VolunteerAvailability
from missing_person import MissingPersonManager, PersonStatus
from reports import ReportGenerator


class CommandCenterCLI:
    """Main Command Line Interface orchestrator for DRCC."""

    def __init__(self):
        self.auth_mgr = AuthManager()
        self.incident_mgr = IncidentManager()
        self.rescue_mgr = RescueTeamManager()
        self.shelter_mgr = ShelterManager()
        self.inventory_mgr = InventoryManager()
        self.volunteer_mgr = VolunteerManager()
        self.missing_mgr = MissingPersonManager()
        self.report_gen = ReportGenerator(
            self.incident_mgr,
            self.rescue_mgr,
            self.shelter_mgr,
            self.inventory_mgr,
            self.volunteer_mgr,
            self.missing_mgr
        )

    # ==========================================
    # MAIN EVENT LOOP
    # ==========================================
    def run(self) -> None:
        """Main application lifecycle controller."""
        while True:
            clear_screen()
            print_banner()

            if not self.auth_mgr.is_authenticated():
                if not self._handle_auth_menu():
                    break
                continue

            self._render_main_menu()

    def _handle_auth_menu(self) -> bool:
        """Render authentication screen."""
        print(f"{Colors.BOLD}{Colors.CYAN}--- COMMAND CENTER OPERATOR AUTHENTICATION ---{Colors.RESET}")
        print("1. Login to DRCC System")
        print("0. Exit Application\n")

        choice = prompt_string("Select option (0-1)", default="1")
        if choice == "1":
            username = prompt_string("Username", min_length=1)
            password = prompt_string("Password", min_length=1)
            self.auth_mgr.login(username, password)
            input(f"\n{Colors.DIM}Press Enter to continue...{Colors.RESET}")
            return True
        elif choice == "0":
            print_msg("Terminating Command Center operations. Stay safe!", "info")
            return False
        else:
            print_msg("Invalid option.", "error")
            return True

    def _render_main_menu(self) -> None:
        """Render main menu based on authenticated user session."""
        user = self.auth_mgr.current_user
        print(f"{Colors.BOLD}{Colors.WHITE}Active Session:{Colors.RESET} {user.full_name} | {Colors.YELLOW}Role: {user.role}{Colors.RESET}\n")

        print(f"{Colors.BOLD}{Colors.CYAN}========================================{Colors.RESET}")
        print(f"{Colors.BOLD}{Colors.YELLOW}   DISASTER RESPONSE COMMAND CENTRE     {Colors.RESET}")
        print(f"{Colors.BOLD}{Colors.CYAN}========================================{Colors.RESET}")
        print("1. Incident Management")
        print("2. Rescue Team Management")
        print("3. Shelter Management")
        print("4. Relief Inventory")
        print("5. Volunteer Management")
        print("6. Missing Person Registry")
        print("7. Situation Reports")
        print("8. Dashboard")
        print("9. Logout")
        print("0. Exit")
        print(f"{Colors.BOLD}{Colors.CYAN}----------------------------------------{Colors.RESET}")

        if self.auth_mgr.is_admin():
            print(f"{Colors.MAGENTA}[Admin Tools]: 10. Staff User Directory | 11. Create Staff Account | 12. Backup/Restore Data{Colors.RESET}")

        choice = prompt_string("Select Option", default="8")

        if choice == "1":
            self._menu_incident_management()
        elif choice == "2":
            self._menu_rescue_team_management()
        elif choice == "3":
            self._menu_shelter_management()
        elif choice == "4":
            self._menu_relief_inventory()
        elif choice == "5":
            self._menu_volunteer_management()
        elif choice == "6":
            self._menu_missing_person_registry()
        elif choice == "7":
            self._menu_situation_reports()
        elif choice == "8":
            self._menu_dashboard()
        elif choice == "9":
            self.auth_mgr.logout()
        elif choice == "0":
            print_msg("Shutting down Disaster Response Command Centre. Operational session ended.", "info")
            sys.exit(0)
        elif choice == "10" and self.auth_mgr.is_admin():
            self.auth_mgr.list_users()
        elif choice == "11" and self.auth_mgr.is_admin():
            self.auth_mgr.create_user()
        elif choice == "12" and self.auth_mgr.is_admin():
            self._menu_backup_restore()
        else:
            print_msg("Invalid menu selection.", "error")

        input(f"\n{Colors.DIM}Press Enter to return to main menu...{Colors.RESET}")

    # ==========================================
    # MODULE SUBMENUS
    # ==========================================
    def _menu_incident_management(self) -> None:
        """Module 1 Submenu."""
        clear_screen()
        print_header("Module 1: Incident Management")
        print("1. Report New Incident")
        print("2. View All Incidents")
        print("3. Search Incident Database")
        print("4. Update Incident Status")
        print("5. Close Incident")
        if self.auth_mgr.is_admin():
            print("6. Delete Incident (Admin)")
        print("0. Back to Main Menu")

        opt = prompt_string("Select option", default="2")
        username = self.auth_mgr.current_user.username

        if opt == "1":
            self.incident_mgr.report_incident(username)
        elif opt == "2":
            self.incident_mgr.view_all_incidents()
        elif opt == "3":
            self.incident_mgr.search_incidents()
        elif opt == "4":
            self.incident_mgr.update_status(username)
        elif opt == "5":
            self.incident_mgr.close_incident(username)
        elif opt == "6" and self.auth_mgr.is_admin():
            self.incident_mgr.delete_incident(username)

    def _menu_rescue_team_management(self) -> None:
        """Module 2 Submenu."""
        clear_screen()
        print_header("Module 2: Rescue Team Management")
        print("1. Register New Rescue Team")
        print("2. View All Rescue Teams")
        print("3. Assign Team to Incident")
        print("4. Release Team from Deployment")
        print("5. Search Rescue Teams")
        print("6. View Team Mission History")
        print("0. Back to Main Menu")

        opt = prompt_string("Select option", default="2")
        username = self.auth_mgr.current_user.username

        if opt == "1":
            self.rescue_mgr.register_team(username)
        elif opt == "2":
            self.rescue_mgr.view_all_teams()
        elif opt == "3":
            self.rescue_mgr.assign_team(username, self.incident_mgr)
        elif opt == "4":
            self.rescue_mgr.release_team(username, self.incident_mgr)
        elif opt == "5":
            self.rescue_mgr.search_teams()
        elif opt == "6":
            self.rescue_mgr.view_mission_history()

    def _menu_shelter_management(self) -> None:
        """Module 3 Submenu."""
        clear_screen()
        print_header("Module 3: Shelter Management")
        print("1. Register New Relief Shelter")
        print("2. View Shelter Status Summary")
        print("3. Update Shelter Occupancy")
        print("4. Update Supplies & Power Utilities")
        print("0. Back to Main Menu")

        opt = prompt_string("Select option", default="2")
        username = self.auth_mgr.current_user.username

        if opt == "1":
            self.shelter_mgr.register_shelter(username)
        elif opt == "2":
            self.shelter_mgr.generate_shelter_status()
        elif opt == "3":
            self.shelter_mgr.update_occupancy(username)
        elif opt == "4":
            self.shelter_mgr.update_supplies(username)

    def _menu_relief_inventory(self) -> None:
        """Module 4 Submenu."""
        clear_screen()
        print_header("Module 4: Relief Inventory Management")
        print("1. View Current Stock Balances")
        print("2. Add / Restock Inventory")
        print("3. Issue Relief Supplies")
        print("4. View Low Stock Alerts")
        print("5. View Inventory Movement History")
        print("0. Back to Main Menu")

        opt = prompt_string("Select option", default="1")
        username = self.auth_mgr.current_user.username

        if opt == "1":
            self.inventory_mgr.view_current_stock()
        elif opt == "2":
            self.inventory_mgr.add_inventory(username)
        elif opt == "3":
            self.inventory_mgr.issue_inventory(username)
        elif opt == "4":
            self.inventory_mgr.view_low_stock_alerts()
        elif opt == "5":
            self.inventory_mgr.view_inventory_history()

    def _menu_volunteer_management(self) -> None:
        """Module 5 Submenu."""
        clear_screen()
        print_header("Module 5: Volunteer Management")
        print("1. Register New Volunteer")
        print("2. View All Volunteers")
        print("3. Search Volunteer Directory")
        print("4. Assign Duty to Volunteer")
        print("5. Update Duty & Availability Status")
        print("0. Back to Main Menu")

        opt = prompt_string("Select option", default="2")
        username = self.auth_mgr.current_user.username

        if opt == "1":
            self.volunteer_mgr.register_volunteer(username)
        elif opt == "2":
            self.volunteer_mgr.view_all_volunteers()
        elif opt == "3":
            self.volunteer_mgr.search_volunteers()
        elif opt == "4":
            self.volunteer_mgr.assign_duty(username)
        elif opt == "5":
            self.volunteer_mgr.update_duty_status(username)

    def _menu_missing_person_registry(self) -> None:
        """Module 6 Submenu."""
        clear_screen()
        print_header("Module 6: Missing Person Registry")
        print("1. Register Missing Person Report")
        print("2. View All Registered Cases")
        print("3. Search Missing Person Registry")
        print("4. Update Case Tracing Status")
        print("5. Mark Person Found & Reunited")
        print("0. Back to Main Menu")

        opt = prompt_string("Select option", default="2")
        username = self.auth_mgr.current_user.username

        if opt == "1":
            self.missing_mgr.register_missing_person(username)
        elif opt == "2":
            self.missing_mgr.view_all()
        elif opt == "3":
            self.missing_mgr.search_person()
        elif opt == "4":
            self.missing_mgr.update_status(username)
        elif opt == "5":
            self.missing_mgr.mark_found(username)

    def _menu_situation_reports(self) -> None:
        """Module 7 Submenu."""
        clear_screen()
        print_header("Module 7: Situation Reports & Analytics")
        print("1. Generate & Export Daily Tactical SitRep")
        print("0. Back to Main Menu")

        opt = prompt_string("Select option", default="1")
        username = self.auth_mgr.current_user.username

        if opt == "1":
            self.report_gen.generate_daily_sitrep(username)

    def _menu_backup_restore(self) -> None:
        """Admin Backup & Restore Submenu."""
        clear_screen()
        print_header("Data Maintenance: Backup & Restore")
        print("1. Create Full ZIP Backup")
        print("2. Restore Data from ZIP File")
        print("0. Back to Main Menu")

        opt = prompt_string("Select option", default="1")
        username = self.auth_mgr.current_user.username

        if opt == "1":
            self.report_gen.run_backup(username)
        elif opt == "2":
            self.report_gen.run_restore(username)

    # ==========================================
    # MODULE 8: DASHBOARD RENDERER
    # ==========================================
    def _menu_dashboard(self) -> None:
        """Module 8: Command Center Real-Time Dashboard."""
        clear_screen()
        print_header("MODULE 8: DRCC COMMAND DASHBOARD")

        incidents = self.incident_mgr._load_all()
        teams = self.rescue_mgr._load_all()
        shelters = self.shelter_mgr._load_all()
        inventory = self.inventory_mgr._load_all()
        volunteers = self.volunteer_mgr._load_all()
        missing = self.missing_mgr._load_all()

        # Operational Statistics Summary Table
        summary_headers = ["Metric Area", "Total Count", "Active / Deployed", "Resolved / Free / Reunited"]
        summary_rows = [
            [
                "Incidents",
                str(len(incidents)),
                Colors.colorize(str(len([i for i in incidents if i.status in [IncidentStatus.REPORTED, IncidentStatus.IN_PROGRESS]])), Colors.YELLOW),
                Colors.colorize(str(len([i for i in incidents if i.status in [IncidentStatus.RESOLVED, IncidentStatus.CLOSED]])), Colors.GREEN)
            ],
            [
                "Rescue Squads",
                str(len(teams)),
                Colors.colorize(str(len([t for t in teams if t.availability == TeamAvailability.DEPLOYED])), Colors.CYAN),
                Colors.colorize(str(len([t for t in teams if t.availability == TeamAvailability.AVAILABLE])), Colors.GREEN)
            ],
            [
                "Relief Shelters",
                str(len(shelters)),
                f"{sum(s.occupancy for s in shelters):,} Occupied",
                Colors.colorize(f"{sum(s.available_beds for s in shelters):,} Free Beds", Colors.GREEN)
            ],
            [
                "Missing Persons",
                str(len(missing)),
                Colors.colorize(str(len([p for p in missing if p.status == PersonStatus.MISSING])), Colors.RED),
                Colors.colorize(str(len([p for p in missing if p.status in [PersonStatus.FOUND, PersonStatus.REUNITED]])), Colors.GREEN)
            ],
            [
                "Volunteers",
                str(len(volunteers)),
                Colors.colorize(str(len([v for v in volunteers if v.availability == VolunteerAvailability.ASSIGNED])), Colors.YELLOW),
                Colors.colorize(str(len([v for v in volunteers if v.availability == VolunteerAvailability.AVAILABLE])), Colors.GREEN)
            ]
        ]
        format_table(summary_headers, summary_rows, "OPERATIONAL METRICS OVERVIEW")

        # Active Incidents Snapshot Table
        active_inc = [i for i in incidents if i.status in [IncidentStatus.REPORTED, IncidentStatus.IN_PROGRESS]]
        inc_headers = ["ID", "Disaster Type", "Location", "Priority", "Status", "Team"]
        inc_rows = [
            [i.incident_id, i.disaster_type, i.location[:25], i.priority, i.status, i.assigned_team]
            for i in active_inc[:5]  # Show top 5 active
        ]
        format_table(inc_headers, inc_rows, f"ACTIVE INCIDENTS SNAPSHOT (Showing {len(inc_rows)} of {len(active_inc)})")

        # Inventory Low Stock Alerts Table
        low_stock = [item for item in inventory if item.is_low_stock]
        if low_stock:
            alert_headers = ["Item ID", "Category", "Current Quantity", "Threshold"]
            alert_rows = [
                [item.item_id, item.category, Colors.colorize(str(item.quantity), Colors.RED), str(item.low_stock_threshold)]
                for item in low_stock
            ]
            format_table(alert_headers, alert_rows, "DEPOT LOW-STOCK WARNING ALERTS")
        else:
            print_msg("Relief Inventory Stock Levels: ALL HEALTHY", "success")
