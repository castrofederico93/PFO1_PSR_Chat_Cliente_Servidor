import sqlite3
import threading
from queue import Queue, Empty
from typing import Dict

SCHEMA = """
CREATE TABLE IF NOT EXISTS mensajes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    contenido   TEXT NOT NULL,
    fecha_envio TEXT NOT NULL,
    ip_cliente  TEXT NOT NULL
);
"""

def init_db(db_path: str) -> None:
    con = sqlite3.connect(db_path)
    try:
        con.execute("PRAGMA journal_mode=WAL;")
        con.execute("PRAGMA synchronous=NORMAL;")
        con.execute("PRAGMA busy_timeout=5000;")
        con.executescript(SCHEMA)
        con.commit()
    finally:
        con.close()


class DBWriterThread(threading.Thread):
    """Hilo dedicado a escribir en SQLite leyendo de una cola.

    Se usa un único escritor para evitar bloqueos de SQLite con múltiples hilos.
    """

    def __init__(self, db_path: str, queue: Queue, stop_event: threading.Event):
        super().__init__(daemon=True)
        self.db_path = db_path
        self.queue = queue
        self.stop_event = stop_event

    def run(self):
        con = sqlite3.connect(self.db_path, check_same_thread=False)
        con.execute("PRAGMA journal_mode=WAL;")
        con.execute("PRAGMA synchronous=NORMAL;")
        con.execute("PRAGMA busy_timeout=5000;")
        cur = con.cursor()
        try:
            while True:
                try:
                    item: Dict = self.queue.get(timeout=0.5)
                except Empty:
                    if self.stop_event.is_set():
                        # Si nos piden parar y no queda nada por procesar, salimos
                        break
                    continue

                cur.execute(
                    "INSERT INTO mensajes (contenido, fecha_envio, ip_cliente) VALUES (?, ?, ?)",
                    (item["contenido"], item["fecha_envio"], item["ip_cliente"]),
                )
                con.commit()
                self.queue.task_done()
        finally:
            con.close()