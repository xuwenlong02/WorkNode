"""Persist startup milestones without swallowing Qt/Windows exceptions."""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys


def enable_native_diagnostics(root, logger, name='native-fault'):
    """Keep native traces, including handled Windows first-chance exceptions.

    CPython's Windows vectored handler labels these as "fatal" before later
    native handlers get a chance to catch them. The label alone does not prove
    that the application exited. Never swallow or resume a native exception.
    """
    import faulthandler
    path = Path(root) / ('.worknode/logs/' + name + '.log')
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        stream = path.open('a', encoding='utf-8')
    except OSError:
        faulthandler.enable()
        logger.warning('native_trace_file_unavailable; using stderr', exc_info=True)
        return None
    import os
    from datetime import datetime
    stream.write(f'\n{datetime.now().astimezone().isoformat()} pid={os.getpid()} '
                 'native trace enabled; Windows first-chance records may be handled without exiting\n')
    stream.flush()
    faulthandler.enable(file=stream)
    # The descriptor must remain open while native code can still report faults.
    logger._native_trace_stream = stream
    logger.info('native_trace_enabled path=%s records_may_be_handled=true', path)
    return path


def start_diagnostics(root, name='startup'):
    directory = Path(root) / '.worknode/logs'
    logger = logging.getLogger('worknode.' + name)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not logger.handlers:
        try:
            directory.mkdir(parents=True, exist_ok=True)
            handler = RotatingFileHandler(directory / (name+'.log'), maxBytes=262144,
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
