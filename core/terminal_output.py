"""Convert PTY output into readable text for preview snapshots and log files."""
import re


_TERMINAL_CONTROL_RE = re.compile(
    # OSC (titles/hyperlinks) and DCS/SOS/PM/APC carry payload up to BEL/ST.
    # Match these before single-character escapes, or ESC ] leaves the title
    # text in logs. An unfinished sequence stays hidden in streaming snapshots.
    r'(?:\x1b\]|\x9d)[\s\S]*?(?:\x07|\x1b\\|\x9c|$)'
    r'|(?:\x1b[P_X^]|[\x90\x98\x9e\x9f])[\s\S]*?(?:\x1b\\|\x9c|$)'
    r'|(?:\x1b\[|\x9b)[0-?]*[ -/]*(?:[@-~]|$)'
    r'|\x1b(?:[@-Z\\-_]|$)'
)


def remove_terminal_controls(text: str) -> str:
    """Remove terminal escape sequences together with their hidden payloads."""
    return _TERMINAL_CONTROL_RE.sub('', text)


def strip_terminal_output(text: str) -> str:
    """Flatten terminal titles, styles and progress updates into readable logs."""
    text = remove_terminal_controls(text).replace('\r\n', '\n')
    lines = []
    for line in text.split('\n'):
        # CRLF ends a line; bare CR replaces a progress update. A trailing CR
        # returns the cursor without clearing the still-visible progress text.
        line = line.rstrip('\r').rsplit('\r', 1)[-1]
        if '\b' in line:
            cells, cursor = [], 0
            for char in line:
                if char == '\b':
                    cursor = max(0, cursor - 1)
                elif char not in ('\x00', '\x07'):
                    if cursor < len(cells):
                        cells[cursor] = char
                    else:
                        cells.append(char)
                    cursor += 1
            line = ''.join(cells)
        lines.append(line.replace('\x00', '').replace('\x07', ''))
    return '\n'.join(lines)
