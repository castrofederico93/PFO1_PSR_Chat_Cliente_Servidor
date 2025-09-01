from datetime import datetime

LINE_SEP = "\n"
TERMINATION = "éxito"


def iso_now_local() -> str:
    """Timestamp local en ISO-8601 con segundos, p.ej. 2025-09-01T11:23:45-03:00"""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def is_termination(s: str) -> bool:
    return s.strip().lower() == TERMINATION


def sanitize_message(s: str) -> str:
    """Normaliza CR/LF y quita salto final."""
    return s.replace("\r", "").rstrip("\n")


def too_long(s: str, limit_bytes: int) -> bool:
    return len(s.encode("utf-8")) > limit_bytes


def encode_line(s: str) -> str:
    return f"{s}{LINE_SEP}"


def decode_line(line: str) -> str:
    return line.rstrip("\r\n")