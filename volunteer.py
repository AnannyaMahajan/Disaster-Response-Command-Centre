"""
Disaster Response Command Centre (DRCC)
Module: volunteer.py
Description: Module 5 - Volunteer Management System for volunteer registration,
             skill indexing, duty assignments, and availability tracking using BaseRepository.
"""

from typing import Dict, List, Optional, Any

from utils import (
    Colors, BaseRepository, VOLUNTEERS_FILE, audit_log, generate_id,
    format_table, print_header, print_msg, prompt_choice, prompt_phone,
    prompt_string
)


class BloodGroups:
    A_POS = "A+"
    A_NEG = "A-"
    B_POS = "B+"
    B_NEG = "B-"
    AB_POS = "AB+"
    AB_NEG = "AB-"
    O_POS = "O+"
    O_NEG = "O-"

    ALL_GROUPS = [A_POS, A_NEG, B_POS, B_NEG, AB_POS, AB_NEG, O_POS, O_NEG]


class VolunteerAvailability:
    AVAILABLE = "Available"
    ASSIGNED = "Assigned"
    UNAVAILABLE = "Unavailable"

    ALL_AVAILABILITIES = [AVAILABLE, ASSIGNED, UNAVAILABLE]


class DutyStatus:
    UNASSIGNED = "Unassigned"
    ON_DUTY = "On Duty"
    STANDBY = "Standby"

    ALL_DUTIES = [UNASSIGNED, ON_DUTY, STANDBY]


class Volunteer:
    """Represents a registered relief volunteer."""

    def __init__(
        self,
        volunteer_id: str,
        name: str,
        phone: str,
        skills: List[str],
        blood_group: str,
        location: str,
        availability: str = VolunteerAvailability.AVAILABLE,
        duty_status: str = DutyStatus.UNASSIGNED,
        assigned_duty: str = "None"
    ):
        self.volunteer_id = volunteer_id
        self.name = name
        self.phone = phone
        self.skills = skills
        self.blood_group = blood_group
        self.location = location
        self.availability = availability
        self.duty_status = duty_status
        self.assigned_duty = assigned_duty

    def to_dict(self) -> Dict[str, Any]:
        """Serialize volunteer object to dictionary."""
        return {
            "volunteer_id": self.volunteer_id,
            "name": self.name,
            "phone": self.phone,
            "skills": self.skills,
            "blood_group": self.blood_group,
            "location": self.location,
            "availability": self.availability,
            "duty_status": self.duty_status,
            "assigned_duty": self.assigned_duty
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Volunteer":
        """Instantiate volunteer object from dictionary."""
        return cls(
            volunteer_id=data.get("volunteer_id", ""),
            name=data.get("name", ""),
            phone=data.get("phone", ""),
            skills=data.get("skills", []),
            blood_group=data.get("blood_group", BloodGroups.O_POS),
            location=data.get("location", ""),
            availability=data.get("availability", VolunteerAvailability.AVAILABLE),
            duty_status=data.get("duty_status", DutyStatus.UNASSIGNED),
            assigned_duty=data.get("assigned_duty", "None")
        )


class VolunteerManager:
    """Manages Volunteer registration, duty deployment, skill matching, and roster search."""

    def __init__(self):
        self.repo = BaseRepository(VOLUNTEERS_FILE, Volunteer)
        self._seed_sample_volunteers()

    def _load_all(self) -> List[Volunteer]:
        return self.repo.get_all()

    def _seed_sample_volunteers(self) -> None:
        """Seed sample volunteer registry if empty."""
        if not self.repo.get_all():
            sample_vols = [
                Volunteer(
                    volunteer_id="VOL-904120",
                    name="Dr. Ananya Sen",
                    phone="+919876501234",
                    skills=["First Aid", "Trauma Nursing", "Triage"],
                    blood_group=BloodGroups.O_POS,
                    location="North Sector Relief Zone",
                    availability=VolunteerAvailability.ASSIGNED,
                    duty_status=DutyStatus.ON_DUTY,
                    assigned_duty="Medical Triage Officer at SHL-409121"
                ),
                Volunteer(
                    volunteer_id="VOL-330192",
                    name="Rohan Verma",
                    phone="+919812345678",
                    skills=["Heavy Driving", "Cooking", "Logistics"],
                    blood_group=BloodGroups.B_POS,
                    location="Central Supply Depot",
                    availability=VolunteerAvailability.AVAILABLE,
                    duty_status=DutyStatus.STANDBY,
                    assigned_duty="Relief Truck Driver"
                )
            ]
            self.repo.save_all(sample_vols)

    def register_volunteer(self, current_user: str) -> Optional[Volunteer]:
        """Register a new volunteer in the disaster command system."""
        print_header("Register New Relief Volunteer")

        name = prompt_string("Enter Volunteer Full Name", min_length=2)
        phone = prompt_phone("Enter Contact Phone Number")
        skills_raw = prompt_string("Enter Skills (e.g. First Aid, Driving, Swimming, Cooking)", min_length=2)
        skills = [s.strip() for s in skills_raw.split(",") if s.strip()]
        blood_group = prompt_choice("Select Blood Group", BloodGroups.ALL_GROUPS)
        location = prompt_string("Enter Current Base Location / District", min_length=2)

        vol_id = generate_id("VOL")

        new_vol = Volunteer(
            volunteer_id=vol_id,
            name=name,
            phone=phone,
            skills=skills,
            blood_group=blood_group,
            location=location,
            availability=VolunteerAvailability.AVAILABLE,
            duty_status=DutyStatus.UNASSIGNED,
            assigned_duty="None"
        )

        if self.repo.add(new_vol):
            print_msg(f"Volunteer '{name}' ({vol_id}) registered successfully!", "success")
            audit_log("VOLUNTEER_REGISTERED", current_user, f"ID: {vol_id} | Name: {name}")
            return new_vol
        else:
            print_msg("Failed to register volunteer.", "error")
            return None

    def view_all_volunteers(self) -> None:
        """Display list of all registered volunteers."""
        volunteers = self.repo.get_all()
        if not volunteers:
            print_msg("No volunteers registered.", "warning")
            return

        headers = ["ID", "Name", "Phone", "Skills", "Blood", "Location", "Availability", "Duty Status"]
        rows = []
        for v in volunteers:
            avail_badge = v.availability
            if v.availability == VolunteerAvailability.AVAILABLE:
                avail_badge = Colors.colorize(v.availability, Colors.GREEN)
            elif v.availability == VolunteerAvailability.ASSIGNED:
                avail_badge = Colors.colorize(v.availability, Colors.YELLOW)

            rows.append([
                v.volunteer_id,
                v.name,
                v.phone,
                ", ".join(v.skills[:2]) + ("..." if len(v.skills) > 2 else ""),
                v.blood_group,
                v.location,
                avail_badge,
                v.duty_status
            ])

        format_table(headers, rows, "COMMAND CENTER VOLUNTEER DIRECTORY")

    def search_volunteers(self) -> None:
        """Search volunteers by name, skill, location, or blood group."""
        print_header("Search Volunteer Directory")
        keyword = prompt_string("Enter search term (Skill, Name, Location, or Blood Group)").lower()

        volunteers = self.repo.get_all()
        matches = [
            v for v in volunteers
            if keyword in v.name.lower()
            or keyword in v.location.lower()
            or keyword in v.blood_group.lower()
            or keyword in v.volunteer_id.lower()
            or any(keyword in s.lower() for s in v.skills)
        ]

        if not matches:
            print_msg("No matching volunteers found.", "warning")
            return

        headers = ["ID", "Name", "Phone", "Skills", "Blood", "Location", "Status", "Duty"]
        rows = [
            [v.volunteer_id, v.name, v.phone, ", ".join(v.skills), v.blood_group, v.location, v.availability, v.assigned_duty]
            for v in matches
        ]
        format_table(headers, rows, f"SEARCH RESULTS ({len(matches)} matches)")

    def assign_duty(self, current_user: str) -> bool:
        """Assign specific duty and location to a volunteer."""
        print_header("Assign Duty to Volunteer")
        vol_id = prompt_string("Enter Volunteer ID").upper()

        target = self.repo.find_by_id("volunteer_id", vol_id)
        if not target:
            print_msg(f"Volunteer '{vol_id}' not found.", "error")
            return False

        print(f"\n{Colors.BOLD}Volunteer Info:{Colors.RESET} {target.name} ({target.volunteer_id}) | Skills: {', '.join(target.skills)}")
        duty_desc = prompt_string("Enter Duty Description & Assignment Location", min_length=3)

        target.assigned_duty = duty_desc
        target.duty_status = DutyStatus.ON_DUTY
        target.availability = VolunteerAvailability.ASSIGNED

        if self.repo.update("volunteer_id", vol_id, target):
            print_msg(f"Duty assigned to Volunteer '{target.name}'. Status: ON DUTY.", "success")
            audit_log("VOLUNTEER_DUTY_ASSIGNED", current_user, f"ID: {vol_id} | Duty: {duty_desc}")
            return True
        return False

    def update_duty_status(self, current_user: str) -> bool:
        """Update duty status and availability of a volunteer."""
        print_header("Update Volunteer Duty Status")
        vol_id = prompt_string("Enter Volunteer ID").upper()

        target = self.repo.find_by_id("volunteer_id", vol_id)
        if not target:
            print_msg(f"Volunteer '{vol_id}' not found.", "error")
            return False

        new_duty = prompt_choice("Select New Duty Status", DutyStatus.ALL_DUTIES, default=target.duty_status)
        new_avail = prompt_choice("Select Availability", VolunteerAvailability.ALL_AVAILABILITIES, default=target.availability)

        target.duty_status = new_duty
        target.availability = new_avail
        if new_duty == DutyStatus.UNASSIGNED:
            target.assigned_duty = "None"

        if self.repo.update("volunteer_id", vol_id, target):
            print_msg(f"Status updated for Volunteer '{target.name}'.", "success")
            audit_log("VOLUNTEER_STATUS_UPDATE", current_user, f"ID: {vol_id} -> {new_duty}")
            return True
        return False
