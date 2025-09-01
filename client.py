from __future__ import annotations
import argparse
import socket
import sys

from config import (
    DEFAULT_HOST,
    DEFAULT_PORT,
    DEFAULT_MAX_LINE_BYTES,
)
from protocol import (
    TERMINATION,
    LINE_SEP,
    encode_line,
    decode_line,
    is_termination,
    too_long,
)

def main(host: str, port: int, max_line_bytes: int) -> int:
    """Conecta al servidor TCP y permite enviar mensajes línea a línea.

    - Corta localmente cuando el usuario escribe 'éxito' (no se envía).
    - Tras cada envío, lee exactamente una línea de respuesta del servidor.
    """
    try:
        with socket.create_connection((host, port)) as sock:
            # Envolvemos el socket como archivos de texto para trabajar por líneas.
            rfile = sock.makefile("r", encoding="utf-8", newline=LINE_SEP)
            wfile = sock.makefile("w", encoding="utf-8", newline=LINE_SEP)

            print(f"Conectado a {host}:{port}.")
            print(f"Escribí mensajes y presioná Enter. Para salir, escribí: {TERMINATION}")

            while True:
                try:
                    text = input("> ")
                except (EOFError, KeyboardInterrupt):
                    text = TERMINATION

                text = text.strip()

                # ¿salimos?
                if is_termination(text):
                    print("Saliendo del cliente…")
                    break

                if not text:
                    print("(vacío) No se envió. Escribí algo o usa la palabra de salida para terminar.")
                    continue

                # Validación preventiva (el servidor también valida su lado)
                if too_long(text, max_line_bytes):
                    print(
                        f"El mensaje excede el límite de {max_line_bytes} bytes UTF-8. Acortalo e intentá de nuevo."
                    )
                    continue

                # Envío (siempre agregamos el separador de línea del protocolo)
                wfile.write(encode_line(text))
                wfile.flush()

                # Respuesta del servidor (una línea)
                resp_line = rfile.readline()
                if not resp_line:
                    print("El servidor cerró la conexión.")
                    break

                response = decode_line(resp_line)
                print(response)

            print("Cliente finalizado.")
            return 0
    except OSError as e:
        print(f"Error de conexión: {e}")
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Cliente TCP simple (usa config.py y protocol.py)")
    parser.add_argument("--host", default=DEFAULT_HOST, help="Host del servidor (por defecto: %(default)s)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Puerto del servidor (por defecto: %(default)s)")
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=DEFAULT_MAX_LINE_BYTES,
        help="Límite de bytes por línea en UTF-8 (por defecto: %(default)s)",
    )
    args = parser.parse_args()

    sys.exit(main(args.host, args.port, args.max_bytes))