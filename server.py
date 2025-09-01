from __future__ import annotations
import argparse
import logging
from logging.handlers import RotatingFileHandler
import socket
import sys
import threading
from queue import Queue

from config import (
    Settings,
    DEFAULT_HOST,
    DEFAULT_PORT,
    DEFAULT_DB_PATH,
    DEFAULT_BACKLOG,
    DEFAULT_MAX_LINE_BYTES,
    DEFAULT_LOG_FILE,
)
from protocol import (
    LINE_SEP,
    encode_line,
    decode_line,
    too_long,
    iso_now_local,
)
from db import init_db, DBWriterThread


# ------------------------- logging -------------------------
def setup_logging(log_file: str) -> None:
    """Configura logging con salida a archivo (rotativo) y a consola."""
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    fh = RotatingFileHandler(log_file, maxBytes=1_000_000, backupCount=3)
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(formatter)
    logger.addHandler(sh)


# ------------------------- cliente -------------------------
def handle_client(conn: socket.socket, addr, q: Queue, max_line_bytes: int) -> None:
    """Atiende a un cliente: lee líneas, valida y encola para persistencia."""
    ip = addr[0]
    logging.info(f"Conexión entrante de {ip}")

    try:
        with conn:
            rfile = conn.makefile("r", encoding="utf-8", newline=LINE_SEP)
            wfile = conn.makefile("w", encoding="utf-8", newline=LINE_SEP)

            for line in rfile:
                # Validación por tamaño en bytes (UTF-8)
                if too_long(line, max_line_bytes):
                    msg = f"ERROR: mensaje demasiado largo (límite {max_line_bytes} bytes)."
                    wfile.write(encode_line(msg))
                    wfile.flush()
                    logging.warning(f"{ip} envió línea > {max_line_bytes} bytes; descartada")
                    continue

                contenido = decode_line(line)
                if not contenido:
                    wfile.write(encode_line("(vacío) No se guardó."))
                    wfile.flush()
                    continue

                ts = iso_now_local()
                q.put({
                    "contenido": contenido,
                    "fecha_envio": ts,
                    "ip_cliente": ip,
                })

                wfile.write(encode_line(f"Mensaje recibido: {ts}"))
                wfile.flush()
                logging.info(f"{ip} -> encolado @ {ts}")

    except Exception:
        logging.exception(f"Error atendiendo a {ip}")
    finally:
        logging.info(f"Conexión cerrada: {ip}")


# ------------------------- servidor -------------------------
def serve(settings: Settings) -> None:
    """Arranca el servidor con la configuración indicada."""
    setup_logging(settings.log_file)
    logging.info("Inicializando base de datos…")
    init_db(settings.db_path)

    queue: Queue = Queue(maxsize=10_000)
    stop_event = threading.Event()
    writer = DBWriterThread(db_path=settings.db_path, queue=queue, stop_event=stop_event)
    writer.start()

    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind((settings.host, settings.port))
    server_sock.listen(settings.backlog)
    server_sock.settimeout(1.0)  # permite apagado ordenado

    logging.info(f"Servidor escuchando en {settings.host}:{settings.port}")

    client_threads: list[threading.Thread] = []

    try:
        while True:
            try:
                conn, addr = server_sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break  # socket cerrado en apagado

            t = threading.Thread(
                target=handle_client,
                args=(conn, addr, queue, settings.max_line_bytes),
                daemon=True,
            )
            t.start()
            client_threads.append(t)
    except KeyboardInterrupt:
        logging.info("Interrupción recibida; deteniendo…")
    finally:
        try:
            server_sock.close()
        except Exception:
            pass

        # Dar tiempo a hilos de clientes
        for t in client_threads:
            t.join(timeout=1.0)

        # Apagado del writer
        stop_event.set()
        writer.join(timeout=5.0)
        logging.info("Servidor detenido correctamente.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Servidor TCP (usa config.py y protocol.py)")
    parser.add_argument("--host", default=DEFAULT_HOST, help="Host de escucha (por defecto: %(default)s)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Puerto de escucha (por defecto: %(default)s)")
    parser.add_argument("--db", default=DEFAULT_DB_PATH, help="Ruta al archivo SQLite (por defecto: %(default)s)")
    parser.add_argument("--backlog", type=int, default=DEFAULT_BACKLOG, help="Tamaño de la cola de listen() (por defecto: %(default)s)")
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=DEFAULT_MAX_LINE_BYTES,
        help="Límite de bytes por línea en UTF-8 (por defecto: %(default)s)",
    )
    parser.add_argument("--log-file", default=DEFAULT_LOG_FILE, help="Archivo de logs (por defecto: %(default)s)")

    args = parser.parse_args()

    settings = Settings(
        host=args.host,
        port=args.port,
        db_path=args.db,
        backlog=args.backlog,
        max_line_bytes=args.max_bytes,
        log_file=args.log_file,
    )

    try:
        serve(settings)
    except OSError as e:
        print(f"Error del sistema: {e}")
        sys.exit(1)