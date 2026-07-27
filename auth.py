"""
Disaster Response Command Centre (DRCC)
Module: auth.py
Description: Role-based authentication system with SHA-256 password hashing,
             user session tracking, role permissions management, and admin user creation.
"""

import hashlib
import os
import secrets
from typing import Dict, List, Optional, Tuple

from utils import (
    JSONDataManager, USER_DATA_FILE, audit_log, get_current_timestamp,
    logger, print_header, print_msg, prompt_choice, prompt_string
)


# ==========================================
# ROLE CONSTANTS
# ==========================================
class Roles:
    ADMIN = "Admin"
    INCIDENT_OFFICER = "Incident Officer"
    VOLUNTEER_COORDINATOR = "Volunteer Coordinator"

    ALL_ROLES = [ADMIN, INCIDENT_OFFICER, VOLUNTEER_COORDINATOR]


# ==========================================
# USER MODEL
# ==========================================
class User:
    """Represents a system user with role credentials."""

    def __init__(
        self,
        username: str,
        password_hash: str,
        salt: str,
        role: str,
        full_name: str,
        email: str,
        created_at: Optional[str] = None,
        last_login: Optional[str] = None
    ):
        self.username = username
        self.password_hash = password_hash
        self.salt = salt
        self.role = role
        self.full_name = full_name
        self.email = email
        self.created_at = created_at or get_current_timestamp()
        self.last_login = last_login or "Never"

    def to_dict(self) -> Dict[str, str]:
        """Serialize user object to dictionary."""
        return {
            "username": self.username,
            "password_hash": self.password_hash,
            "salt": self.salt,
            "role": self.role,
            "full_name": self.full_name,
            "email": self.email,
            "created_at": self.created_at,
            "last_login": self.last_login
        }

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "User":
        """Instantiate user object from dictionary."""
        return cls(
            username=data.get("username", ""),
            password_hash=data.get("password_hash", ""),
            salt=data.get("salt", ""),
            role=data.get("role", Roles.INCIDENT_OFFICER),
            full_name=data.get("full_name", ""),
            email=data.get("email", ""),
            created_at=data.get("created_at"),
            last_login=data.get("last_login")
        )


# ==========================================
# AUTHENTICATION MANAGER
# ==========================================
class AuthManager:
    """Manages user authentication, session, and role permissions."""

    def __init__(self):
        self.current_user: Optional[User] = None
        self._seed_default_users()

    @staticmethod
    def hash_password(password: str, salt: Optional[str] = None) -> Tuple[str, str]:
        """Hash password using SHA-256 with a secure random salt."""
        if not salt:
            salt = secrets.token_hex(16)
        salted_password = f"{password}{salt}".encode("utf-8")
        password_hash = hashlib.sha256(salted_password).hexdigest()
        return password_hash, salt

    @staticmethod
    def verify_password(password: str, password_hash: str, salt: str) -> bool:
        """Verify input password against stored SHA-256 hash."""
        computed_hash, _ = AuthManager.hash_password(password, salt)
        return secrets.compare_digest(computed_hash, password_hash)

    def _seed_default_users(self) -> None:
        """Seed default admin and operational users if user database is empty."""
        users_data = JSONDataManager.read_json(USER_DATA_FILE, list)
        if not users_data:
            logger.info("No users found. Seeding default operational accounts...")
            
            default_accounts = [
                ("admin", "Admin@123", Roles.ADMIN, "System Administrator", "admin@drcc.gov.in"),
                ("officer1", "Officer@123", Roles.INCIDENT_OFFICER, "Tactical Officer R. Sharma", "officer1@drcc.gov.in"),
                ("coord1", "Coord@123", Roles.VOLUNTEER_COORDINATOR, "Coordination Lead A. Verma", "coord1@drcc.gov.in")
            ]

            seeded_users = []
            for username, pass_plain, role, full_name, email in default_accounts:
                p_hash, salt = self.hash_password(pass_plain)
                user = User(
                    username=username,
                    password_hash=p_hash,
                    salt=salt,
                    role=role,
                    full_name=full_name,
                    email=email
                )
                seeded_users.append(user.to_dict())

            JSONDataManager.write_json(USER_DATA_FILE, seeded_users)
            logger.info("Successfully seeded default accounts.")

    def login(self, username: str, password_plain: str) -> bool:
        """Authenticate user and initialize active session."""
        users_data = JSONDataManager.read_json(USER_DATA_FILE, list)
        user_dict = next((u for u in users_data if u.get("username").lower() == username.lower()), None)

        if not user_dict:
            print_msg("Authentication failed: User not found.", "error")
            audit_log("LOGIN_FAILED", username, "Invalid Username")
            return False

        stored_user = User.from_dict(user_dict)
        if self.verify_password(password_plain, stored_user.password_hash, stored_user.salt):
            stored_user.last_login = get_current_timestamp()
            self.current_user = stored_user

            # Update last_login timestamp in storage
            for idx, u in enumerate(users_data):
                if u.get("username").lower() == username.lower():
                    users_data[idx] = stored_user.to_dict()
                    break
            JSONDataManager.write_json(USER_DATA_FILE, users_data)

            print_msg(f"Welcome back, {stored_user.full_name} ({stored_user.role})!", "success")
            audit_log("LOGIN_SUCCESS", stored_user.username, f"Role: {stored_user.role}")
            return True
        else:
            print_msg("Authentication failed: Incorrect password.", "error")
            audit_log("LOGIN_FAILED", username, "Invalid Password")
            return False

    def logout(self) -> None:
        """Terminate current user session."""
        if self.current_user:
            audit_log("LOGOUT", self.current_user.username)
            print_msg(f"User '{self.current_user.username}' logged out successfully.", "info")
            self.current_user = None

    def is_authenticated(self) -> bool:
        """Check if user is logged in."""
        return self.current_user is not None

    def get_role(self) -> str:
        """Return current user's role."""
        return self.current_user.role if self.current_user else ""

    def is_admin(self) -> bool:
        """Return True if logged in user is an Admin."""
        return self.current_user is not None and self.current_user.role == Roles.ADMIN

    def is_incident_officer(self) -> bool:
        """Return True if logged in user is an Incident Officer or Admin."""
        if not self.current_user:
            return False
        return self.current_user.role in [Roles.ADMIN, Roles.INCIDENT_OFFICER]

    def is_volunteer_coordinator(self) -> bool:
        """Return True if logged in user is a Volunteer Coordinator or Admin."""
        if not self.current_user:
            return False
        return self.current_user.role in [Roles.ADMIN, Roles.VOLUNTEER_COORDINATOR]

    # ==========================================
    # USER MANAGEMENT (ADMIN ONLY)
    # ==========================================
    def create_user(self) -> bool:
        """Register a new command center staff account."""
        if not self.is_admin():
            print_msg("Permission Denied: Only Admins can register new users.", "error")
            return False

        print_header("Register New Command Center Staff Account")

        username = prompt_string("Enter New Username", min_length=3).lower()

        users_data = JSONDataManager.read_json(USER_DATA_FILE, list)
        if any(u.get("username").lower() == username for u in users_data):
            print_msg(f"User '{username}' already exists.", "error")
            return False

        password = prompt_string("Enter Password", min_length=6)
        role = prompt_choice("Assign Staff Role", Roles.ALL_ROLES)
        full_name = prompt_string("Enter Staff Full Name", min_length=2)
        email = prompt_string("Enter Staff Email Address", min_length=5)

        p_hash, salt = self.hash_password(password)
        new_user = User(
            username=username,
            password_hash=p_hash,
            salt=salt,
            role=role,
            full_name=full_name,
            email=email
        )

        users_data.append(new_user.to_dict())
        if JSONDataManager.write_json(USER_DATA_FILE, users_data):
            print_msg(f"Account for '{full_name}' ({role}) created successfully!", "success")
            audit_log("USER_CREATED", self.current_user.username, f"Created: {username} ({role})")
            return True
        else:
            print_msg("Failed to save new user account.", "error")
            return False

    def list_users(self) -> None:
        """Display list of registered command center users."""
        if not self.is_admin():
            print_msg("Permission Denied: Only Admins can view user directory.", "error")
            return

        users_data = JSONDataManager.read_json(USER_DATA_FILE, list)
        if not users_data:
            print_msg("No registered users found.", "warning")
            return

        from utils import format_table
        headers = ["Username", "Full Name", "Role", "Email", "Last Login"]
        rows = [
            [u.get("username"), u.get("full_name"), u.get("role"), u.get("email"), u.get("last_login")]
            for u in users_data
        ]
        format_table(headers, rows, "DRCC AUTHORIZED USER DIRECTORY")

    def change_password(self) -> bool:
        """Allow current user to update password."""
        if not self.current_user:
            return False

        print_header("Change Account Password")
        old_pass = prompt_string("Enter Current Password", min_length=1)

        if not self.verify_password(old_pass, self.current_user.password_hash, self.current_user.salt):
            print_msg("Incorrect current password.", "error")
            return False

        new_pass = prompt_string("Enter New Password", min_length=6)
        confirm_pass = prompt_string("Confirm New Password", min_length=6)

        if new_pass != confirm_pass:
            print_msg("Passwords do not match.", "error")
            return False

        p_hash, salt = self.hash_password(new_pass)
        self.current_user.password_hash = p_hash
        self.current_user.salt = salt

        users_data = JSONDataManager.read_json(USER_DATA_FILE, list)
        for idx, u in enumerate(users_data):
            if u.get("username").lower() == self.current_user.username.lower():
                users_data[idx] = self.current_user.to_dict()
                break

        if JSONDataManager.write_json(USER_DATA_FILE, users_data):
            print_msg("Password updated successfully!", "success")
            audit_log("PASSWORD_CHANGED", self.current_user.username)
            return True
        return False
