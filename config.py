from dataclasses import dataclass

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5000
DEFAULT_DB_PATH = "mensajes.db"
DEFAULT_BACKLOG = 100
DEFAULT_MAX_LINE_BYTES = 4096
DEFAULT_LOG_FILE = "server.log"


@dataclass(frozen=True)
class Settings:
    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    db_path: str = DEFAULT_DB_PATH
    backlog: int = DEFAULT_BACKLOG
    max_line_bytes: int = DEFAULT_MAX_LINE_BYTES
    log_file: str = DEFAULT_LOG_FILE