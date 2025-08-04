import logging
import sys

def setup_logger():
    """
    Configures the root logger for the application.
    - Sets the level to INFO.
    - Defines a standard format for log messages.
    - Outputs logs to standard output.
    """
    log_format = "%(asctime)s - %(levelname)s - %(name)s - %(message)s"
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        handlers=[logging.StreamHandler(sys.stdout)],
    )