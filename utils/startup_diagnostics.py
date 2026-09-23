"""Persist startup milestones without swallowing Qt/Windows exceptions."""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys


def start_diagnostics(root):
    directory = Path(root) / '.worknode/logs'
    logger = logging.getLogger('worknode.startup')
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not logger.handlers:
        try:
            directory.mkdir(parents=True, exist_ok=True)
            handler = RotatingFileHandler(directory / 'startup.log', maxBytes=262144,
                                          backupCount=2, encoding='utf-8')
        except OSError:
            handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter('%(asctime)s pid=%(process)d %(message)s'))
        logger.addHandler(handler)
    logger.info('process_started python=%s', sys.version.split()[0])
    previous = sys.excepthook

    def exception_hook(kind, value, traceback):
        logger.error('unhandled_python_exception', exc_info=(kind, value, traceback))
        previous(kind, value, traceback)

    sys.excepthook = exception_hook
    return logger
