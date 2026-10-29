"""Loop completion protocol backed by the shared host acceptance validator."""
from core.ai_module.execution_completion import (
    completion_instruction, execution_conclusion, parse_execution_completion,
)

INSTRUCTION = completion_instruction('loop_result')


def task_conclusion(text):
    return execution_conclusion(text, 'loop_result')


def parse_completion(text):
    return parse_execution_completion(text, 'loop_result')
