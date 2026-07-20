import logging
import colorama
from colorama import Fore, Style
import sys

LEVEL_COLORS = {
    logging.DEBUG: Fore.CYAN,
    logging.INFO: Fore.GREEN,
    logging.WARNING: Fore.YELLOW,
    logging.ERROR: Fore.RED,
    logging.CRITICAL: Fore.RED + Style.BRIGHT,
}


class ColoredFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        color = LEVEL_COLORS.get(record.levelno, "")
        level = f"{color}[{record.levelname}]{Style.RESET_ALL}"
        ts = self.formatTime(record, self.datefmt)
        return f"{level} {ts} : {record.getMessage()}"


def setup_logging(level: int = logging.INFO):
    colorama.just_fix_windows_console()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        ColoredFormatter(
            "[%(asctime)s] %(levelname)s : %(message)s", datefmt="%H:%M:%S"
        )
    )
    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(handler)