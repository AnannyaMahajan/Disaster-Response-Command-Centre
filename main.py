"""
Disaster Response Command Centre (DRCC)
Main Entry Point
Author: Senior System Engineer & Architect
Language: Python 3.12
"""

import sys
import argparse
from utils import JSONDataManager, logger, print_msg
from menu import CommandCenterCLI


def main() -> None:
    """Initialize system resources and start Command Center lifecycle."""
    parser = argparse.ArgumentParser(description="Disaster Response Command Centre (DRCC)")
    parser.add_argument("--web", action="store_true", help="Launch Web Dashboard Server on port 8080")
    parser.add_argument("--port", type=int, default=8080, help="Web server port (default 8080)")
    args = parser.parse_args()

    try:
        # Guarantee project data directories exist
        JSONDataManager.ensure_directories()

        if args.web:
            from server import start_server
            start_server(args.port)
        else:
            # Instantiate CLI driver and initiate event loop
            app = CommandCenterCLI()
            app.run()

    except KeyboardInterrupt:
        print("\n")
        print_msg("Emergency Command Session interrupted by operator. Exiting safely...", "warning")
        logger.info("Application session terminated by SIGINT / KeyboardInterrupt.")
        sys.exit(0)
    except Exception as e:
        logger.critical(f"Unhandled Fatal System Exception: {e}", exc_info=True)
        print_msg(f"Fatal System Error: {e}. Check log file for technical details.", "error")
        sys.exit(1)


if __name__ == "__main__":
    main()
