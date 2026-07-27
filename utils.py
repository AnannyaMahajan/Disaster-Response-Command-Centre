"""
Disaster Response Command Centre (DRCC)
Module: utils.py
Description: Core utilities for DRCC including ANSI formatting, logging, 
             Generic BaseRepository, atomic JSON persistence, backup/restore, 
             input validators, and table renderers.
"""

import os
import sys
import json
import shutil
import logging
import datetime
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, TypeVar, Generic, Callable, Type

# Attempt colorama import, fallback to standard ANSI sequences
try:
    import colorama
    colorama.init(autoreset=True)
    HAS_COLORAMA = True
except ImportError:
    HAS_COLORAMA = False

# Attempt tabulate import, fallback to custom ASCII table formatter
try:
    from tabulate import tabulate
    HAS_TABULATE = True
except ImportError:
    HAS_TABULATE = False


# ==========================================
# TERMINAL COLORS & ANSI STYLING
# ==========================================
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    ITALIC = "\033[3m"
    UNDERLINE = "\033[4m"

    # Foreground Colors
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"

    # Background Colors
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    BG_CYAN = "\033[46m"
    BG_DARK = "\033[100m"

    @classmethod
    def colorize(cls, text: str, color_code: str) -> str:
        """Wrap text with specified ANSI color code."""
        return f"{color_code}{text}{cls.RESET}"

    @classmethod
    def badge(cls, text: str, bg_code: str, fg_code: str = WHITE) -> str:
        """Create a colored badge block."""
        return f" {cls.BOLD}{fg_code}{bg_code} {text} {cls.RESET} "


# ==========================================
# PATH CONSTANTS & DIRECTORY CONFIG
# ==========================================
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
LOGS_DIR = BASE_DIR / "logs"
BACKUP_DIR = BASE_DIR / "backups"

USER_DATA_FILE = DATA_DIR / "users.json"
INCIDENTS_FILE = DATA_DIR / "incidents.json"
RESCUE_TEAMS_FILE = DATA_DIR / "rescue_teams.json"
SHELTERS_FILE = DATA_DIR / "shelters.json"
INVENTORY_FILE = DATA_DIR / "inventory.json"
VOLUNTEERS_FILE = DATA_DIR / "volunteers.json"
MISSING_PEOPLE_FILE = DATA_DIR / "missing_people.json"


# ==========================================
# CENTRALIZED LOGGER SETUP
# ==========================================
def setup_logger() -> logging.Logger:
    """Initialize DRCC logging framework writing to logs/drcc.log."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOGS_DIR / "drcc.log"

    logger = logging.getLogger("DRCC")
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] [%(filename)s:%(lineno)d] - %(message)s"
        )
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    return logger


logger = setup_logger()


def audit_log(action: str, user: str, details: str = "") -> None:
    """Record audit trail entry into system log."""
    msg = f"AUDIT | User: '{user}' | Action: '{action}' | Details: {details}"
    logger.info(msg)


# ==========================================
# JSON PERSISTENCE MANAGER
# ==========================================
class JSONDataManager:
    """Thread-safe and atomic JSON storage manager for DRCC data files."""

    @staticmethod
    def ensure_directories() -> None:
        """Create all required project directories if missing."""
        for directory in [DATA_DIR, REPORTS_DIR, LOGS_DIR, BACKUP_DIR]:
            directory.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def read_json(file_path: Path, default_factory: Any = list) -> Any:
        """Read data from JSON file with error handling."""
        JSONDataManager.ensure_directories()
        if not file_path.exists():
            default_val = default_factory()
            JSONDataManager.write_json(file_path, default_val)
            return default_val

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if not content:
                    return default_factory()
                return json.loads(content)
        except (json.JSONDecodeError, OSError) as e:
            logger.error(f"Failed to read JSON from {file_path}: {e}")
            return default_factory()

    @staticmethod
    def write_json(file_path: Path, data: Any) -> bool:
        """Atomically write data to JSON file via a temp file."""
        JSONDataManager.ensure_directories()
        temp_path = file_path.with_suffix(".tmp")
        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            os.replace(temp_path, file_path)
            return True
        except OSError as e:
            logger.error(f"Failed to write JSON to {file_path}: {e}")
            if temp_path.exists():
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
            return False

    @staticmethod
    def create_backup() -> Tuple[bool, str]:
        """Create a timestamped ZIP archive backup of all data files."""
        JSONDataManager.ensure_directories()
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"drcc_backup_{timestamp}"
        target_zip = BACKUP_DIR / backup_filename

        try:
            archive_path = shutil.make_archive(
                base_name=str(target_zip),
                format="zip",
                root_dir=str(DATA_DIR)
            )
            logger.info(f"Created system backup at: {archive_path}")
            return True, archive_path
        except Exception as e:
            logger.error(f"Backup creation failed: {e}")
            return False, str(e)

    @staticmethod
    def restore_backup(zip_filepath: str) -> Tuple[bool, str]:
        """Restore JSON data files from a specified ZIP backup archive."""
        zip_path = Path(zip_filepath)
        if not zip_path.exists():
            return False, f"Backup file '{zip_filepath}' not found."

        try:
            shutil.unpack_archive(filename=str(zip_path), extract_dir=str(DATA_DIR))
            logger.info(f"Restored system data from: {zip_path}")
            return True, "Data successfully restored from backup."
        except Exception as e:
            logger.error(f"Restore failed: {e}")
            return False, f"Restore failed: {str(e)}"


# ==========================================
# GENERIC BASE REPOSITORY PATTERN
# ==========================================
T = TypeVar("T")

class BaseRepository(Generic[T]):
    """Generic repository providing unified CRUD & persistence for domain models."""

    def __init__(self, file_path: Path, model_class: Type[T]):
        self.file_path = file_path
        self.model_class = model_class

    def get_all(self) -> List[T]:
        """Fetch all entity instances from storage."""
        raw_list = JSONDataManager.read_json(self.file_path, list)
        items = []
        for raw in raw_list:
            try:
                items.append(self.model_class.from_dict(raw))  # type: ignore
            except Exception as e:
                logger.error(f"Failed to deserialize object from {self.file_path}: {e}")
        return items

    def save_all(self, items: List[T]) -> bool:
        """Persist list of entity instances to storage."""
        dict_list = [item.to_dict() for item in items]  # type: ignore
        return JSONDataManager.write_json(self.file_path, dict_list)

    def find_by_id(self, id_field: str, target_id: str) -> Optional[T]:
        """Find single entity by identifier (case-insensitive)."""
        target_clean = str(target_id).strip().upper()
        for item in self.get_all():
            val = getattr(item, id_field, "")
            if str(val).strip().upper() == target_clean:
                return item
        return None

    def add(self, item: T) -> bool:
        """Add new entity instance."""
        items = self.get_all()
        items.append(item)
        return self.save_all(items)

    def update(self, id_field: str, target_id: str, updated_item: T) -> bool:
        """Update existing entity matching identifier."""
        target_clean = str(target_id).strip().upper()
        items = self.get_all()
        updated = False
        for idx, item in enumerate(items):
            if str(getattr(item, id_field, "")).strip().upper() == target_clean:
                items[idx] = updated_item
                updated = True
                break
        return self.save_all(items) if updated else False

    def delete(self, id_field: str, target_id: str) -> bool:
        """Delete entity matching identifier."""
        target_clean = str(target_id).strip().upper()
        items = self.get_all()
        filtered = [item for item in items if str(getattr(item, id_field, "")).strip().upper() != target_clean]
        if len(filtered) < len(items):
            return self.save_all(filtered)
        return False


# ==========================================
# DISPLAY & FORMATTING HELPERS
# ==========================================
def clear_screen() -> None:
    """Clear terminal console screen."""
    os.system("cls" if os.name == "nt" else "clear")


def print_banner() -> None:
    """Display modern high-impact DRCC header banner."""
    title_text = "DISASTER RESPONSE COMMAND CENTRE (DRCC)"
    sub_text = "National Emergency Management & Tactical Coordination Platform"
    
    border = "=" * 70
    print(f"\n{Colors.CYAN}{Colors.BOLD}{border}{Colors.RESET}")
    print(f"{Colors.YELLOW}{Colors.BOLD} {title_text.center(68)} {Colors.RESET}")
    print(f"{Colors.WHITE}{Colors.DIM} {sub_text.center(68)} {Colors.RESET}")
    print(f"{Colors.CYAN}{Colors.BOLD}{border}{Colors.RESET}\n")


def print_header(title: str) -> None:
    """Print section header banner."""
    print(f"\n{Colors.BLUE}{Colors.BOLD}=== {title.upper()} ==={Colors.RESET}\n")


def print_msg(msg: str, msg_type: str = "info") -> None:
    """Print formatted and color-coded status message."""
    prefixes = {
        "info": f"{Colors.CYAN}{Colors.BOLD}[INFO]{Colors.RESET}",
        "success": f"{Colors.GREEN}{Colors.BOLD}[SUCCESS]{Colors.RESET}",
        "warning": f"{Colors.YELLOW}{Colors.BOLD}[WARNING]{Colors.RESET}",
        "error": f"{Colors.RED}{Colors.BOLD}[ERROR]{Colors.RESET}",
        "audit": f"{Colors.MAGENTA}{Colors.BOLD}[AUDIT]{Colors.RESET}"
    }
    prefix = prefixes.get(msg_type.lower(), prefixes["info"])
    print(f"{prefix} {msg}")


def format_table(headers: List[str], rows: List[List[Any]], title: str = "") -> None:
    """Display data table using tabulate or custom ASCII renderer fallback."""
    if title:
        print(f"\n{Colors.BOLD}{Colors.YELLOW}--- {title} ---{Colors.RESET}")

    if not rows:
        print(f"{Colors.DIM}No records found.{Colors.RESET}\n")
        return

    if HAS_TABULATE:
        table_output = tabulate(rows, headers=headers, tablefmt="fancy_grid")
        print(f"{Colors.CYAN}{table_output}{Colors.RESET}\n")
    else:
        # Custom ASCII Table Formatter fallback
        col_widths = [len(h) for h in headers]
        for row in rows:
            for i, cell in enumerate(row):
                cell_str = str(cell)
                col_widths[i] = max(col_widths[i], len(cell_str))

        sep_line = "+" + "+".join(["-" * (w + 2) for w in col_widths]) + "+"
        header_line = "|" + "|".join([f" {headers[i].ljust(col_widths[i])} " for i in range(len(headers))]) + "|"

        print(f"{Colors.CYAN}{sep_line}")
        print(f"{Colors.BOLD}{Colors.WHITE}{header_line}")
        print(f"{Colors.CYAN}{sep_line}{Colors.RESET}")

        for row in rows:
            row_line = "|" + "|".join([f" {str(row[i]).ljust(col_widths[i])} " for i in range(len(row))]) + "|"
            print(f"{Colors.WHITE}{row_line}{Colors.RESET}")

        print(f"{Colors.CYAN}{sep_line}{Colors.RESET}\n")


def print_progress_bar(current: int, total: int, prefix: str = "Processing", bar_length: int = 30) -> None:
    """Render inline terminal progress bar."""
    if total <= 0:
        total = 1
    fraction = current / total
    arrow = int(fraction * bar_length) * "█"
    padding = (bar_length - len(arrow)) * "░"
    percent = f"{int(fraction * 100)}%"
    sys.stdout.write(f"\r{Colors.CYAN}{prefix}: [{arrow}{padding}] {percent}{Colors.RESET}")
    sys.stdout.flush()
    if current >= total:
        print()


# ==========================================
# ID & TIMESTAMP GENERATORS
# ==========================================
def generate_id(prefix: str) -> str:
    """Generate unique 6-digit random code ID with specified prefix (e.g. INC-849201)."""
    import random
    rand_digits = random.randint(100000, 999999)
    return f"{prefix.upper()}-{rand_digits}"


def get_current_timestamp() -> str:
    """Return formatted timestamp string (YYYY-MM-DD HH:MM:SS)."""
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_current_date() -> str:
    """Return formatted date string (YYYY-MM-DD)."""
    return datetime.datetime.now().strftime("%Y-%m-%d")


# ==========================================
# INPUT VALIDATION & PROMPTS
# ==========================================
def prompt_string(
    prompt: str,
    allow_empty: bool = False,
    min_length: int = 1,
    default: Optional[str] = None
) -> str:
    """Prompt user for validated non-empty string."""
    default_str = f" [{default}]" if default is not None else ""
    while True:
        try:
            val = input(f"{Colors.BOLD}{prompt}{default_str}: {Colors.RESET}").strip()
            if not val:
                if default is not None:
                    return default
                if allow_empty:
                    return ""
                print_msg("Input cannot be empty. Please enter a valid text.", "error")
                continue
            if len(val) < min_length:
                print_msg(f"Input must be at least {min_length} character(s) long.", "error")
                continue
            return val
        except (KeyboardInterrupt, EOFError):
            print("\n")
            print_msg("Input cancelled.", "warning")
            return ""


def prompt_int(
    prompt: str,
    min_value: Optional[int] = None,
    max_value: Optional[int] = None,
    default: Optional[int] = None
) -> int:
    """Prompt user for integer input within optional range."""
    default_str = f" [{default}]" if default is not None else ""
    while True:
        try:
            raw = input(f"{Colors.BOLD}{prompt}{default_str}: {Colors.RESET}").strip()
            if not raw and default is not None:
                return default
            val = int(raw)
            if min_value is not None and val < min_value:
                print_msg(f"Value must be at least {min_value}.", "error")
                continue
            if max_value is not None and val > max_value:
                print_msg(f"Value cannot exceed {max_value}.", "error")
                continue
            return val
        except ValueError:
            print_msg("Invalid input. Please enter a valid integer.", "error")
        except (KeyboardInterrupt, EOFError):
            print("\n")
            return default if default is not None else 0


def prompt_float(
    prompt: str,
    min_value: Optional[float] = None,
    max_value: Optional[float] = None,
    default: Optional[float] = None
) -> float:
    """Prompt user for floating-point number within optional range."""
    default_str = f" [{default}]" if default is not None else ""
    while True:
        try:
            raw = input(f"{Colors.BOLD}{prompt}{default_str}: {Colors.RESET}").strip()
            if not raw and default is not None:
                return default
            val = float(raw)
            if min_value is not None and val < min_value:
                print_msg(f"Value must be at least {min_value}.", "error")
                continue
            if max_value is not None and val > max_value:
                print_msg(f"Value cannot exceed {max_value}.", "error")
                continue
            return val
        except ValueError:
            print_msg("Invalid input. Please enter a valid number.", "error")
        except (KeyboardInterrupt, EOFError):
            print("\n")
            return default if default is not None else 0.0


def prompt_choice(
    prompt: str,
    options: List[str],
    default: Optional[str] = None
) -> str:
    """Prompt user to select from a numbered list of options."""
    print(f"\n{Colors.BOLD}{prompt}:{Colors.RESET}")
    for idx, opt in enumerate(options, 1):
        print(f"  {Colors.CYAN}{idx}.{Colors.RESET} {opt}")

    default_idx = None
    if default and default in options:
        default_idx = options.index(default) + 1

    default_str = f" [{default_idx}]" if default_idx else ""

    while True:
        try:
            choice_raw = input(f"{Colors.BOLD}Select option (1-{len(options)}){default_str}: {Colors.RESET}").strip()
            if not choice_raw and default_idx is not None:
                return options[default_idx - 1]
            
            choice_num = int(choice_raw)
            if 1 <= choice_num <= len(options):
                return options[choice_num - 1]
            print_msg(f"Choice must be between 1 and {len(options)}.", "error")
        except ValueError:
            print_msg("Please enter a valid option number.", "error")
        except (KeyboardInterrupt, EOFError):
            print("\n")
            return options[0]


def prompt_phone(prompt: str = "Enter Contact Phone Number", default: Optional[str] = None) -> str:
    """Prompt for a valid phone number (10-15 digits, optional + prefix)."""
    pattern = re.compile(r"^\+?[0-9]{10,15}$")
    default_str = f" [{default}]" if default else ""
    while True:
        val = input(f"{Colors.BOLD}{prompt}{default_str}: {Colors.RESET}").strip()
        if not val and default:
            return default
        if pattern.match(val):
            return val
        print_msg("Invalid phone number format. Provide 10-15 digits (e.g. +919876543210 or 9876543210).", "error")
