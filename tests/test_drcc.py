"""
Disaster Response Command Centre (DRCC)
Test Suite: test_drcc.py
Description: Automated unit tests covering core domain logic, authentication,
             priority scoring, shelter bed math, and inventory boundary conditions.
"""

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from utils import JSONDataManager, generate_id, Colors
from auth import AuthManager, Roles, User
from incident import Incident, DisasterTypes, SeverityLevels, IncidentStatus
from shelter import Shelter, ElectricityStatus
from inventory import InventoryItem, InventoryCategories


class TestDRCCCore(unittest.TestCase):
    """Core unit test cases for DRCC domain models and managers."""

    def setUp(self):
        """Set up temporary test data environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_json_file = Path(self.temp_dir) / "test_data.json"

    def tearDown(self):
        """Clean up temporary test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # ----------------------------------------------------
    # AUTH & SECURITY TESTS
    # ----------------------------------------------------
    def test_password_hashing(self):
        """Verify SHA-256 password hashing and salt verification."""
        p_hash, salt = AuthManager.hash_password("Secret123")
        self.assertTrue(AuthManager.verify_password("Secret123", p_hash, salt))
        self.assertFalse(AuthManager.verify_password("WrongPass", p_hash, salt))

    def test_user_model(self):
        """Verify User model serialization and deserialization."""
        user = User("testuser", "hash", "salt", Roles.INCIDENT_OFFICER, "Test User", "test@drcc.gov.in")
        u_dict = user.to_dict()
        user_restored = User.from_dict(u_dict)
        self.assertEqual(user_restored.username, "testuser")
        self.assertEqual(user_restored.role, Roles.INCIDENT_OFFICER)

    # ----------------------------------------------------
    # INCIDENT PRIORITY SCORING TESTS
    # ----------------------------------------------------
    def test_incident_priority_scoring(self):
        """Verify operational priority scoring rules."""
        self.assertEqual(Incident.calculate_priority(SeverityLevels.CRITICAL, 10), "P1-Critical")
        self.assertEqual(Incident.calculate_priority(SeverityLevels.LOW, 600), "P1-Critical")
        self.assertEqual(Incident.calculate_priority(SeverityLevels.HIGH, 150), "P2-High")
        self.assertEqual(Incident.calculate_priority(SeverityLevels.MEDIUM, 25), "P3-Medium")
        self.assertEqual(Incident.calculate_priority(SeverityLevels.LOW, 5), "P4-Low")

    # ----------------------------------------------------
    # SHELTER BED MATHEMATICS TESTS
    # ----------------------------------------------------
    def test_shelter_available_beds(self):
        """Verify shelter capacity and bed availability calculation."""
        shelter = Shelter("SHL-100", "Camp Alpha", "North Zone", capacity=200, occupancy=140, food_stock=100, water_stock=100, medicine_stock=50)
        self.assertEqual(shelter.available_beds, 60)

        # Test upper boundary cap
        shelter_over = Shelter("SHL-101", "Camp Beta", "South Zone", capacity=100, occupancy=150, food_stock=0, water_stock=0, medicine_stock=0)
        self.assertEqual(shelter_over.occupancy, 100)
        self.assertEqual(shelter_over.available_beds, 0)

    # ----------------------------------------------------
    # INVENTORY BOUNDARY TESTS
    # ----------------------------------------------------
    def test_inventory_low_stock_flag(self):
        """Verify low-stock warning flag triggers correctly."""
        item_healthy = InventoryItem("INV-1", InventoryCategories.MEDICINES, "Kits", quantity=150, low_stock_threshold=50)
        self.assertFalse(item_healthy.is_low_stock)

        item_low = InventoryItem("INV-2", InventoryCategories.MEDICINES, "Kits", quantity=30, low_stock_threshold=50)
        self.assertTrue(item_low.is_low_stock)

    # ----------------------------------------------------
    # JSON ATOMIC PERSISTENCE TESTS
    # ----------------------------------------------------
    def test_json_atomic_write_read(self):
        """Verify atomic JSON reading and writing integrity."""
        data = [{"id": "INC-001", "val": "test"}]
        self.assertTrue(JSONDataManager.write_json(self.test_json_file, data))
        read_data = JSONDataManager.read_json(self.test_json_file, list)
        self.assertEqual(len(read_data), 1)
        self.assertEqual(read_data[0]["id"], "INC-001")


if __name__ == "__main__":
    unittest.main()
