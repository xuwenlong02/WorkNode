"""Destroy native widgets while QApplication and Python callbacks are still alive."""
def dispose_windows(app, logger=None):
    from PyQt6 import sip
    from PyQt6.QtCore import QCoreApplication, QEvent

    binding = getattr(app, '_worknode_taskbar_icon', None)
    if binding is not None and not sip.isdeleted(binding):
        binding.shutdown()
    windows = list(app.topLevelWidgets())
    if logger:
        logger.info('qt_cleanup_begin windows=%s', len(windows))
    for window in windows:
        if not sip.isdeleted(window):
            window.deleteLater()
    # Only drain deletions, never re-enter arbitrary user input during shutdown.
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    if logger:
        logger.info('qt_cleanup_complete')
