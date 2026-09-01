import logging
import os
from study_supervisor.utils.config import get_log_path

def setup_logger() -> logging.Logger:
    logger = logging.getLogger("StudySupervisor")
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        # File handler
        log_file = get_log_path()
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setLevel(logging.INFO)
        file_formatter = logging.Formatter(
            "[%(asctime)s] [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        fh.setFormatter(file_formatter)
        logger.addHandler(fh)

        # Stream/console handler
        sh = logging.StreamHandler()
        sh.setLevel(logging.INFO)
        stream_formatter = logging.Formatter("[%(levelname)s] %(message)s")
        sh.setFormatter(stream_formatter)
        logger.addHandler(sh)

    return logger

logger = setup_logger()
