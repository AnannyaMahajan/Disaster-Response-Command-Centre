"""
Disaster Response Command Centre (DRCC)
Module: shelter.py
Description: Module 3 - Shelter Management System for tracking relief camps,
             capacity, occupancy, bed availability, food/water/medicine stocks, and utilities.
"""

from typing import Dict, List, Optional, Any

from utils import (
    Colors, BaseRepository, SHELTERS_FILE, audit_log, generate_id,
    format_table, print_header, print_msg, prompt_choice, prompt_int, prompt_string
)


class ElectricityStatus:
    GRID = "Grid Powered"
    GENERATOR = "Generator Backup"
    NO_POWER = "No Power"

    ALL_UTILITIES = [GRID, GENERATOR, NO_POWER]


class Shelter:
    """Represents a relief camp or emergency shelter facility."""

    def __init__(
        self,
        shelter_id: str,
        name: str,
        location: str,
        capacity: int,
        occupancy: int,
        food_stock: int,
        water_stock: int,
        medicine_stock: int,
        electricity: str = ElectricityStatus.GRID,
        medical_staff: int = 2
    ):
        self.shelter_id = shelter_id
        self.name = name
        self.location = location
        self.capacity = max(1, capacity)
        self.occupancy = max(0, min(occupancy, self.capacity))
        self.food_stock = max(0, food_stock)
        self.water_stock = max(0, water_stock)
        self.medicine_stock = max(0, medicine_stock)
        self.electricity = electricity
        self.medical_staff = max(0, medical_staff)

    @property
    def available_beds(self) -> int:
        """Calculate remaining bed capacity."""
        return max(0, self.capacity - self.occupancy)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize shelter object to dictionary."""
        return {
            "shelter_id": self.shelter_id,
            "name": self.name,
            "location": self.location,
            "capacity": self.capacity,
            "occupancy": self.occupancy,
            "food_stock": self.food_stock,
            "water_stock": self.water_stock,
            "medicine_stock": self.medicine_stock,
            "electricity": self.electricity,
            "medical_staff": self.medical_staff
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Shelter":
        """Instantiate shelter object from dictionary."""
        return cls(
            shelter_id=data.get("shelter_id", ""),
            name=data.get("name", ""),
            location=data.get("location", ""),
            capacity=data.get("capacity", 100),
            occupancy=data.get("occupancy", 0),
            food_stock=data.get("food_stock", 0),
            water_stock=data.get("water_stock", 0),
            medicine_stock=data.get("medicine_stock", 0),
            electricity=data.get("electricity", ElectricityStatus.GRID),
            medical_staff=data.get("medical_staff", 0)
        )


class ShelterManager:
    """Manages Relief Shelter registration, occupancy tracking, resource updates, and summaries."""

    def __init__(self):
        self.repo = BaseRepository(SHELTERS_FILE, Shelter)
        self._seed_sample_shelters()

    def _load_all(self) -> List[Shelter]:
        return self.repo.get_all()

    def _seed_sample_shelters(self) -> None:
        """Seed initial shelters if data store is empty."""
        if not self.repo.get_all():
            sample_shelters = [
                Shelter(
                    shelter_id="SHL-409121",
                    name="Central Model School Relief Camp",
                    location="North Sector Road 12",
                    capacity=500,
                    occupancy=320,
                    food_stock=1200,
                    water_stock=4500,
                    medicine_stock=150,
                    electricity=ElectricityStatus.GENERATOR,
                    medical_staff=5
                ),
                Shelter(
                    shelter_id="SHL-772901",
                    name="District Indoor Sports Complex",
                    location="South Bypass Highway",
                    capacity=1000,
                    occupancy=180,
                    food_stock=2500,
                    water_stock=8000,
                    medicine_stock=300,
                    electricity=ElectricityStatus.GRID,
                    medical_staff=8
                )
            ]
            self.repo.save_all(sample_shelters)

    def register_shelter(self, current_user: str) -> Optional[Shelter]:
        """Register a new relief shelter facility."""
        print_header("Register New Relief Shelter")

        name = prompt_string("Enter Shelter / Camp Name", min_length=3)
        location = prompt_string("Enter Shelter Location", min_length=3)
        capacity = prompt_int("Enter Maximum Bed Capacity", min_value=1, default=100)
        occupancy = prompt_int("Enter Initial Occupancy Count", min_value=0, max_value=capacity, default=0)
        food_stock = prompt_int("Enter Food Stock (Packets/Rations)", min_value=0, default=0)
        water_stock = prompt_int("Enter Water Stock (Liters)", min_value=0, default=0)
        medicine_stock = prompt_int("Enter Medical Kits Stock", min_value=0, default=0)
        electricity = prompt_choice("Select Power Facility", ElectricityStatus.ALL_UTILITIES)
        medical_staff = prompt_int("Enter Number of On-site Medical Staff", min_value=0, default=2)

        shelter_id = generate_id("SHL")

        new_shelter = Shelter(
            shelter_id=shelter_id,
            name=name,
            location=location,
            capacity=capacity,
            occupancy=occupancy,
            food_stock=food_stock,
            water_stock=water_stock,
            medicine_stock=medicine_stock,
            electricity=electricity,
            medical_staff=medical_staff
        )

        if self.repo.add(new_shelter):
            print_msg(f"Shelter '{name}' ({shelter_id}) registered successfully!", "success")
            audit_log("SHELTER_REGISTERED", current_user, f"ID: {shelter_id} | Name: {name} | Cap: {capacity}")
            return new_shelter
        else:
            print_msg("Failed to register shelter.", "error")
            return None

    def update_occupancy(self, current_user: str) -> bool:
        """Update occupancy numbers for a shelter."""
        print_header("Update Shelter Occupancy")
        shl_id = prompt_string("Enter Shelter ID").upper()

        shelter = self.repo.find_by_id("shelter_id", shl_id)
        if not shelter:
            print_msg(f"Shelter '{shl_id}' not found.", "error")
            return False

        print(f"\n{Colors.BOLD}Current Status for {shelter.name} ({shelter.shelter_id}):{Colors.RESET}")
        print(f"Capacity: {shelter.capacity} | Current Occupancy: {shelter.occupancy} | Available Beds: {shelter.available_beds}")

        new_occ = prompt_int("Enter New Occupancy Count", min_value=0, max_value=shelter.capacity)
        shelter.occupancy = new_occ

        if self.repo.update("shelter_id", shl_id, shelter):
            print_msg(f"Occupancy for '{shl_id}' updated to {new_occ}. Available Beds: {shelter.available_beds}", "success")
            audit_log("SHELTER_OCCUPANCY_UPDATE", current_user, f"ID: {shl_id} -> Occupancy: {new_occ}")
            return True
        return False

    def update_supplies(self, current_user: str) -> bool:
        """Update food, water, medicine, and power status for a shelter."""
        print_header("Update Shelter Relief Supplies & Utilities")
        shl_id = prompt_string("Enter Shelter ID").upper()

        shelter = self.repo.find_by_id("shelter_id", shl_id)
        if not shelter:
            print_msg(f"Shelter '{shl_id}' not found.", "error")
            return False

        print(f"\n{Colors.BOLD}Current Resource Levels for {shelter.name}:{Colors.RESET}")
        print(f"Food: {shelter.food_stock} | Water: {shelter.water_stock}L | Med Kits: {shelter.medicine_stock}")
        print(f"Electricity: {shelter.electricity} | Medical Staff: {shelter.medical_staff}")

        shelter.food_stock = prompt_int("Enter Food Stock", min_value=0, default=shelter.food_stock)
        shelter.water_stock = prompt_int("Enter Water Stock (Liters)", min_value=0, default=shelter.water_stock)
        shelter.medicine_stock = prompt_int("Enter Medicine Kits", min_value=0, default=shelter.medicine_stock)
        shelter.electricity = prompt_choice("Select Power Status", ElectricityStatus.ALL_UTILITIES, default=shelter.electricity)
        shelter.medical_staff = prompt_int("Enter Medical Staff Count", min_value=0, default=shelter.medical_staff)

        if self.repo.update("shelter_id", shl_id, shelter):
            print_msg(f"Supplies updated for Shelter '{shl_id}'.", "success")
            audit_log("SHELTER_SUPPLIES_UPDATE", current_user, f"ID: {shl_id}")
            return True
        return False

    def generate_shelter_status(self) -> None:
        """Display comprehensive formatted overview of all shelter facilities."""
        shelters = self.repo.get_all()
        if not shelters:
            print_msg("No shelters registered.", "warning")
            return

        headers = ["ID", "Name", "Capacity", "Occupied", "Free Beds", "Food", "Water (L)", "Med Kits", "Power", "Med Staff"]
        rows = []
        for s in shelters:
            free_beds_str = str(s.available_beds)
            if s.available_beds == 0:
                free_beds_str = Colors.colorize(free_beds_str, Colors.RED)
            elif s.available_beds < 50:
                free_beds_str = Colors.colorize(free_beds_str, Colors.YELLOW)

            rows.append([
                s.shelter_id,
                s.name[:22] + "..." if len(s.name) > 22 else s.name,
                str(s.capacity),
                str(s.occupancy),
                free_beds_str,
                str(s.food_stock),
                str(s.water_stock),
                str(s.medicine_stock),
                s.electricity,
                str(s.medical_staff)
            ])

        format_table(headers, rows, "COMMAND CENTER RELIEF SHELTER MONITOR")
