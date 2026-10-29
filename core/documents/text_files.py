"""Read local preview text using Unicode byte-order marks, without altering files."""
import codecs
from pathlib import Path


def decode_text(data: bytes) -> str:
    """Honor explicit Unicode BOMs; unmarked documents must be valid UTF-8."""
    # UTF-32 LE begins with UTF-16 LE's BOM, so check the longer mark first.
    if data.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
        return data.decode('utf-32')
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode('utf-16')
    return data.decode('utf-8-sig')


def read_text_file(path: str | Path) -> str:
    """Strip an encoding BOM while preserving all content and line endings."""
    return decode_text(Path(path).read_bytes())
