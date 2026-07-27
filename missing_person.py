"""
Disaster Response Command Centre (DRCC)
Module: missing_person.py
Description: Module 6 - Missing Person Registry for recording reported missing individuals,
             tracking status updates, marking found/reunited, and generating search reports using BaseRepository.
"""

from typing import Dict, List, Optional, Any

from utils import (
    Colors, BaseRepository, MISSING_PEOPLE_FILE, audit_log, generate_id,
    get_current_timestamp, format_table, print_header, print_msg,
    prompt_choice, prompt_int, prompt_phone, prompt_string
)


class PersonStatus:
    MISSING = "Missing"
    FOUND = "Found"
    REUNITED = "Reunited"

    ALL_STATUSES = [MISSING, FOUND, REUNITED]


class GenderOptions:
    MALE = "Male"
    FEMALE = "Female"
    OTHER = "Other"

    ALL_GENDERS = [MALE, FEMALE, OTHER]


class MissingPerson:
    """Represents a person reported missing during a disaster."""

    def __init__(
        self,
        person_id: str,
        name: str,
        age: int,
        gender: str,
        address: str,
        last_seen: str,
        status: str = PersonStatus.MISSING,
        guardian_contact: str = "",
        reported_date: Optional[str] = None
    ):
        self.person_id = person_id
        self.name = name
        self.age = max(0, age)
        self.gender = gender
        self.address = address
        self.last_seen = last_seen
        self.status = status
        self.guardian_contact = guardian_contact
        self.reported_date = reported_date or get_current_timestamp()

    def to_dict(self) -> Dict[str, Any]:
        """Serialize missing person object to dictionary."""
        return {
            "person_id": self.person_id,
            "name": self.name,
            "age": self.age,
            "gender": self.gender,
            "address": self.address,
            "last_seen": self.last_seen,
            "status": self.status,
            "guardian_contact": self.guardian_contact,
            "reported_date": self.reported_date
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MissingPerson":
        """Instantiate missing person object from dictionary."""
        return cls(
            person_id=data.get("person_id", ""),
            name=data.get("name", ""),
            age=data.get("age", 0),
            gender=data.get("gender", GenderOptions.MALE),
            address=data.get("address", ""),
            last_seen=data.get("last_seen", ""),
            status=data.get("status", PersonStatus.MISSING),
            guardian_contact=data.get("guardian_contact", ""),
            reported_date=data.get("reported_date")
        )


class MissingPersonManager:
    """Manages Missing Person registry, searches, status transitions, and report generation."""

    def __init__(self):
        self.repo = BaseRepository(MISSING_PEOPLE_FILE, MissingPerson)
        self._seed_sample_missing_people()

    def _load_all(self) -> List[MissingPerson]:
        return self.repo.get_all()

    def _seed_sample_missing_people(self) -> None:
        """Seed sample missing person database if empty."""
        if not self.repo.get_all():
            sample_people = [
                MissingPerson(
                    person_id="MIS-704910",
                    name="Aarav Sharma",
                    age=8,
                    gender=GenderOptions.MALE,
                    address="House #42, Brahmaputra Riverside Colony",
                    last_seen="Last seen near Sector 4 relief embankment wearing blue raincoat",
                    status=PersonStatus.MISSING,
                    guardian_contact="+919876543210 (Father: Rajesh Sharma)"
                ),
                MissingPerson(
                    person_id="MIS-883019",
                    name="Sunita Devi",
                    age=62,
                    gender=GenderOptions.FEMALE,
                    address="Village Rampur, Ward 3",
                    last_seen="Evacuated during flood wave towards Central High School",
                    status=PersonStatus.FOUND,
                    guardian_contact="+919811223344 (Son: Amit)"
                )
            ]
            self.repo.save_all(sample_people)

    def register_missing_person(self, current_user: str) -> Optional[MissingPerson]:
        """Register a missing person report."""
        print_header("Register Missing Person Report")

        name = prompt_string("Enter Full Name of Missing Person", min_length=2)
        age = prompt_int("Enter Age", min_value=0, max_value=120)
        gender = prompt_choice("Select Gender", GenderOptions.ALL_GENDERS)
        address = prompt_string("Enter Home Address / Hometown", min_length=3)
        last_seen = prompt_string("Enter Last Seen Details (Date, Location, Clothing, Identifiers)", min_length=5)
        guardian = prompt_phone("Enter Primary Guardian / Kin Contact Number")

        person_id = generate_id("MIS")

        new_person = MissingPerson(
            person_id=person_id,
            name=name,
            age=age,
            gender=gender,
            address=address,
            last_seen=last_seen,
            status=PersonStatus.MISSING,
            guardian_contact=guardian
        )

        if self.repo.add(new_person):
            print_msg(f"Missing person report logged for '{name}' ({person_id}).", "success")
            audit_log("MISSING_PERSON_REGISTERED", current_user, f"ID: {person_id} | Name: {name}")
            return new_person
        else:
            print_msg("Failed to register missing person report.", "error")
            return None

    def view_all(self) -> None:
        """Display table of all missing person records."""
        people = self.repo.get_all()
        if not people:
            print_msg("No missing person records logged.", "warning")
            return

        headers = ["ID", "Name", "Age", "Gender", "Last Seen Info", "Status", "Guardian Contact"]
        rows = []
        for p in people:
            status_badge = p.status
            if p.status == PersonStatus.MISSING:
                status_badge = Colors.colorize(p.status, Colors.RED)
            elif p.status == PersonStatus.FOUND:
                status_badge = Colors.colorize(p.status, Colors.YELLOW)
            elif p.status == PersonStatus.REUNITED:
                status_badge = Colors.colorize(p.status, Colors.GREEN)

            rows.append([
                p.person_id,
                p.name,
                str(p.age),
                p.gender,
                p.last_seen[:30] + "..." if len(p.last_seen) > 30 else p.last_seen,
                status_badge,
                p.guardian_contact
            ])

        format_table(headers, rows, "MISSING PERSON NATIONAL REGISTRY")

    def search_person(self) -> None:
        """Search missing person registry by name, ID, address, or guardian contact."""
        print_header("Search Missing Person Registry")
        keyword = prompt_string("Enter search term (Name, ID, Address, or Contact)").lower()

        people = self.repo.get_all()
        matches = [
            p for p in people
            if keyword in p.name.lower()
            or keyword in p.person_id.lower()
            or keyword in p.address.lower()
            or keyword in p.last_seen.lower()
            or keyword in p.guardian_contact.lower()
        ]

        if not matches:
            print_msg("No matching records found.", "warning")
            return

        headers = ["ID", "Name", "Age", "Gender", "Address", "Status", "Contact"]
        rows = [
            [p.person_id, p.name, str(p.age), p.gender, p.address, p.status, p.guardian_contact]
            for p in matches
        ]
        format_table(headers, rows, f"SEARCH RESULTS ({len(matches)} matches)")

    def update_status(self, current_user: str) -> bool:
        """Update tracing status of a missing person."""
        print_header("Update Missing Person Status")
        person_id = prompt_string("Enter Person ID (e.g. MIS-XXXXXX)").upper()

        target = self.repo.find_by_id("person_id", person_id)
        if not target:
            print_msg(f"Record '{person_id}' not found.", "error")
            return False

        print(f"\n{Colors.BOLD}Current Details:{Colors.RESET} {target.name} ({target.person_id}) | Current Status: {target.status}")

        new_status = prompt_choice("Select New Status", PersonStatus.ALL_STATUSES, default=target.status)
        target.status = new_status

        if self.repo.update("person_id", person_id, target):
            print_msg(f"Status for '{target.name}' updated to '{new_status}'.", "success")
            audit_log("MISSING_PERSON_STATUS_UPDATE", current_user, f"ID: {person_id} -> {new_status}")
            return True
        return False

    def mark_found(self, current_user: str) -> bool:
        """Quick shortcut to mark a person as Found and Reunited."""
        print_header("Mark Missing Person as Found & Reunited")
        person_id = prompt_string("Enter Person ID").upper()

        target = self.repo.find_by_id("person_id", person_id)
        if not target:
            print_msg(f"Record '{person_id}' not found.", "error")
            return False

        target.status = PersonStatus.REUNITED
        if self.repo.update("person_id", person_id, target):
            print_msg(f"Person '{target.name}' marked as FOUND & REUNITED!", "success")
            audit_log("MISSING_PERSON_REUNITED", current_user, f"ID: {person_id}")
            return True
        return False
