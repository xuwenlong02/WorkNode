"""Task lifecycle values shared by Markdown parsing and execution policy."""

STATUS_PENDING = "pending"
STATUS_IN_PROGRESS = "in_progress"
STATUS_AI_DONE = "ai_done"
STATUS_DONE = "done"
STATUS_BLOCKED = "blocked"

# Only unresolved work is submitted to AI; blocked work waits for user action.
AI_TASK_STATUSES = (STATUS_PENDING, STATUS_IN_PROGRESS)

STATUS_ALL = (
    STATUS_PENDING,
    STATUS_IN_PROGRESS,
    STATUS_AI_DONE,
    STATUS_DONE,
    STATUS_BLOCKED,
)
