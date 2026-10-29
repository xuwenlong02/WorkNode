"""Register a reversible combined prose range using the normal edit contract."""
import json

from core.markdown.prose_join import plan_prose_join


def begin_prose_join(preview, current, previous):
    if preview is None or not preview._inline_edit:
        return ''
    plan = plan_prose_join(preview._buffer, preview._edit_sources, current, previous)
    if plan is None:
        return ''
    backups = preview.__dict__.setdefault('_prose_join_backups', {})
    backups.setdefault(str(current), []).append((preview._buffer, preview._edit_sources, plan['entries']))
    preview._edit_sources = plan.pop('entries')
    return json.dumps(plan, ensure_ascii=False)


def finish_prose_join(preview, index, *, cancelled=False, aborted=False):
    if preview is None:
        return
    backups = preview.__dict__.get('_prose_join_backups', {})
    history = backups.get(str(index))
    if not history:
        return
    backup = history.pop() if aborted else history[0]
    if not aborted or not history:
        backups.pop(str(index), None)
    if cancelled or aborted:
        if preview._buffer == backup[0]:
            preview._edit_sources = backup[1]
        else:
            # An unrelated append may have registered new blocks meanwhile.
            # Roll back only the absorbed IDs, retaining every other update.
            restored = list(preview._edit_sources)
            for position, (before, combined) in enumerate(zip(backup[1], backup[2])):
                if before != combined and position < len(restored):
                    restored[position] = before
            preview._edit_sources = restored
