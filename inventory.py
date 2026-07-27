"""
Disaster Response Command Centre (DRCC)
Module: inventory.py
Description: Module 4 - Relief Inventory Management System for tracking critical supplies,
             stock intake, issuance history, and automated low-stock warnings using BaseRepository.
"""

from typing import Dict, List, Optional, Any

from utils import (
    Colors, BaseRepository, INVENTORY_FILE, audit_log, generate_id,
    get_current_timestamp, format_table, print_header, print_msg,
    prompt_choice, prompt_int, prompt_string
)


class InventoryCategories:
    MEDICINES = "Medicines"
    BLANKETS = "Blankets"
    FOOD_PACKETS = "Food Packets"
    WATER_BOTTLES = "Water Bottles"
    BABY_KITS = "Baby Kits"
    TENTS = "Tents"
    SANITARY_KITS = "Sanitary Kits"
    FUEL = "Fuel"

    ALL_CATEGORIES = [
        MEDICINES, BLANKETS, FOOD_PACKETS, WATER_BOTTLES,
        BABY_KITS, TENTS, SANITARY_KITS, FUEL
    ]


class InventoryItem:
    """Represents a relief inventory stock line."""

    def __init__(
        self,
        item_id: str,
        category: str,
        unit: str,
        quantity: int,
        low_stock_threshold: int = 100,
        history: Optional[List[Dict[str, Any]]] = None
    ):
        self.item_id = item_id
        self.category = category
        self.unit = unit
        self.quantity = max(0, quantity)
        self.low_stock_threshold = max(0, low_stock_threshold)
        self.history = history or []

    @property
    def is_low_stock(self) -> bool:
        """Return True if quantity is below threshold."""
        return self.quantity <= self.low_stock_threshold

    def to_dict(self) -> Dict[str, Any]:
        """Serialize inventory item to dictionary."""
        return {
            "item_id": self.item_id,
            "category": self.category,
            "unit": self.unit,
            "quantity": self.quantity,
            "low_stock_threshold": self.low_stock_threshold,
            "history": self.history
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InventoryItem":
        """Instantiate inventory item from dictionary."""
        return cls(
            item_id=data.get("item_id", ""),
            category=data.get("category", InventoryCategories.FOOD_PACKETS),
            unit=data.get("unit", "Units"),
            quantity=data.get("quantity", 0),
            low_stock_threshold=data.get("low_stock_threshold", 50),
            history=data.get("history", [])
        )


class InventoryManager:
    """Manages Relief Supply Depot, intake, issue logs, and low stock notifications."""

    def __init__(self):
        self.repo = BaseRepository(INVENTORY_FILE, InventoryItem)
        self._seed_sample_inventory()

    def _load_all(self) -> List[InventoryItem]:
        return self.repo.get_all()

    def _seed_sample_inventory(self) -> None:
        """Seed initial inventory categories if empty."""
        if not self.repo.get_all():
            sample_items = [
                InventoryItem("INV-101", InventoryCategories.MEDICINES, "Kits", 250, low_stock_threshold=50),
                InventoryItem("INV-102", InventoryCategories.BLANKETS, "Pieces", 1200, low_stock_threshold=200),
                InventoryItem("INV-103", InventoryCategories.FOOD_PACKETS, "Ration Boxes", 3500, low_stock_threshold=500),
                InventoryItem("INV-104", InventoryCategories.WATER_BOTTLES, "Liters", 8500, low_stock_threshold=1000),
                InventoryItem("INV-105", InventoryCategories.BABY_KITS, "Packs", 40, low_stock_threshold=100),
                InventoryItem("INV-106", InventoryCategories.TENTS, "Units", 300, low_stock_threshold=50),
                InventoryItem("INV-107", InventoryCategories.SANITARY_KITS, "Packs", 800, low_stock_threshold=150),
                InventoryItem("INV-108", InventoryCategories.FUEL, "Liters", 2500, low_stock_threshold=500)
            ]
            self.repo.save_all(sample_items)

    def add_inventory(self, current_user: str) -> bool:
        """Intake new relief inventory stock."""
        print_header("Add / Restock Relief Inventory")
        category = prompt_choice("Select Category", InventoryCategories.ALL_CATEGORIES)

        target = self.repo.find_by_id("category", category)

        qty_to_add = prompt_int(f"Enter Quantity to Add", min_value=1)
        source_note = prompt_string("Enter Source / Vendor / Donor Details", min_length=2)

        if not target:
            unit = prompt_string("Enter Unit of Measurement (e.g. Kits, Liters, Boxes)", min_length=1)
            threshold = prompt_int("Enter Low Stock Alert Threshold", min_value=1, default=100)
            item_id = generate_id("INV")
            target = InventoryItem(
                item_id=item_id,
                category=category,
                unit=unit,
                quantity=qty_to_add,
                low_stock_threshold=threshold
            )
            self.repo.add(target)
        else:
            target.quantity += qty_to_add

        # Log transaction
        target.history.append({
            "type": "ADD",
            "quantity": qty_to_add,
            "details": source_note,
            "timestamp": get_current_timestamp(),
            "handled_by": current_user
        })

        if self.repo.update("item_id", target.item_id, target):
            print_msg(f"Added {qty_to_add} {target.unit} of '{category}'. Total Stock: {target.quantity}", "success")
            audit_log("INVENTORY_ADD", current_user, f"Category: {category} | Added: {qty_to_add}")
            return True
        return False

    def issue_inventory(self, current_user: str) -> bool:
        """Dispatch relief supplies to a shelter or incident site."""
        print_header("Issue Relief Inventory")
        category = prompt_choice("Select Category to Issue", InventoryCategories.ALL_CATEGORIES)

        target = self.repo.find_by_id("category", category)

        if not target or target.quantity == 0:
            print_msg(f"Stock for '{category}' is completely exhausted (0 available).", "error")
            return False

        print(f"\n{Colors.BOLD}Current Stock Level for {category}:{Colors.RESET} {target.quantity} {target.unit}")
        qty_to_issue = prompt_int(f"Enter Quantity to Issue", min_value=1, max_value=target.quantity)
        destination = prompt_string("Enter Destination (Shelter ID / Incident Location / Rescue Unit)", min_length=3)

        target.quantity -= qty_to_issue

        target.history.append({
            "type": "ISSUE",
            "quantity": qty_to_issue,
            "details": f"Dispatched to: {destination}",
            "timestamp": get_current_timestamp(),
            "handled_by": current_user
        })

        if self.repo.update("item_id", target.item_id, target):
            print_msg(f"Issued {qty_to_issue} {target.unit} of '{category}' to '{destination}'. Remaining: {target.quantity}", "success")
            audit_log("INVENTORY_ISSUE", current_user, f"Category: {category} | Issued: {qty_to_issue} to {destination}")

            if target.is_low_stock:
                print_msg(f"LOW STOCK WARNING: Stock for '{category}' ({target.quantity} {target.unit}) is below alert threshold ({target.low_stock_threshold})!", "warning")
            return True
        return False

    def view_current_stock(self) -> None:
        """Display current stock balance for all inventory categories."""
        items = self.repo.get_all()
        if not items:
            print_msg("No inventory records found.", "warning")
            return

        headers = ["Item ID", "Category", "Quantity Balance", "Unit", "Alert Threshold", "Stock Status"]
        rows = []
        for item in items:
            status_badge = Colors.colorize("HEALTHY", Colors.GREEN)
            if item.is_low_stock:
                status_badge = Colors.colorize("CRITICAL LOW", Colors.RED)

            rows.append([
                item.item_id,
                item.category,
                str(item.quantity),
                item.unit,
                str(item.low_stock_threshold),
                status_badge
            ])

        format_table(headers, rows, "MASTER RELIEF INVENTORY STOCK LEVEL")

    def view_low_stock_alerts(self) -> None:
        """Display low stock warning alerts."""
        items = self.repo.get_all()
        low_items = [i for i in items if i.is_low_stock]

        if not low_items:
            print_msg("All inventory items are currently above safety threshold limits.", "success")
            return

        headers = ["Item ID", "Category", "Current Stock", "Unit", "Threshold Deficit"]
        rows = [
            [i.item_id, i.category, Colors.colorize(str(i.quantity), Colors.RED), i.unit, f"Short by {i.low_stock_threshold - i.quantity}"]
            for i in low_items
        ]
        format_table(headers, rows, "CRITICAL LOW STOCK WARNING ALERTS")

    def view_inventory_history(self) -> None:
        """Display audit transaction history for a category."""
        print_header("View Stock Movement History")
        category = prompt_choice("Select Category", InventoryCategories.ALL_CATEGORIES)

        target = self.repo.find_by_id("category", category)

        if not target or not target.history:
            print_msg(f"No transaction history recorded for '{category}'.", "info")
            return

        headers = ["Type", "Quantity", "Details", "Timestamp", "Handled By"]
        rows = [
            [
                Colors.colorize(h.get("type"), Colors.GREEN if h.get("type") == "ADD" else Colors.YELLOW),
                str(h.get("quantity")),
                h.get("details"),
                h.get("timestamp"),
                h.get("handled_by")
            ]
            for h in target.history
        ]
        format_table(headers, rows, f"STOCK MOVEMENT AUDIT LOG: {category.upper()}")
