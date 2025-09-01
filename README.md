# Chat Cliente–Servidor (PFO 1 – Programación sobre redes)

Proyecto simple de mensajería por TCP que incluye:

* Servidor que escucha conexiones, valida cada línea recibida, responde “Mensaje recibido: <timestamp>” y persiste en SQLite.
* Cliente interactivo por consola que envía líneas hasta que el usuario escribe la palabra de salida.
* Separación clara de responsabilidades: protocolo, configuración, servidor y persistencia.

---

## 1) Requisitos

* Python 3.10 o superior (funciona con la biblioteca estándar; no requiere paquetes externos).
* Windows, Linux o macOS.

Consejo Windows: si aparece el aviso del firewall al primer arranque del servidor, permitir el acceso privado.

---

## 2) Estructura del proyecto

En la carpeta raíz:

* server.py – servidor TCP, manejo de hilos de clientes, logging y encolado.
* client.py – cliente de consola que envía líneas y muestra respuestas.
* protocol.py – constantes y helpers de protocolo (separador de línea, palabra de salida, validaciones, timestamp ISO).
* config.py – valores por defecto (host, puerto, tamaño de línea, archivo de log, etc.).
* db.py – inicialización de la base SQLite y hilo escritor único (DBWriterThread).
* mensajes.db – archivo de base de datos (se crea en el primer arranque, salvo que se cambie la ruta).

---

## 3) Cómo ejecutar

### 3.1 Servidor (valores por defecto)

1. Abrir una terminal en la carpeta del proyecto.
2. Ejecutar: python server.py
3. Para detener: Ctrl + C

El servidor quedará escuchando en 127.0.0.1:5000, guardará los mensajes en mensajes.db y registrará logs en server.log.

### 3.2 Cliente (en la misma máquina)

1. Abrir otra terminal en la carpeta del proyecto.
2. Ejecutar: python client.py
3. Escribir mensajes y presionar Enter. Para salir, escribir: éxito

El cliente mostrará la respuesta del servidor para cada línea enviada.

### 3.3 Cliente desde otra PC de la red (opcional)

* Iniciar el servidor con: python server.py --host 0.0.0.0 --port 5000
* Conectar el cliente desde otra PC apuntando a la IP del servidor, por ejemplo: python client.py --host 192.168.0.15 --port 5000

---

## 4) Parámetros de ejecución

Ambos programas aceptan opciones por línea de comandos (todas son opcionales; si no se indican, se usan los defaults de config.py).

### Servidor (server.py)

* \--host: host de escucha. Por defecto: 127.0.0.1
* \--port: puerto de escucha. Por defecto: 5000
* \--db: ruta del archivo SQLite. Por defecto: mensajes.db
* \--backlog: tamaño de la cola de listen(). Por defecto: 100
* \--max-bytes: límite de bytes por línea en UTF-8. Por defecto: 4096
* \--log-file: archivo de logs con rotación. Por defecto: server.log

### Cliente (client.py)

* \--host: host del servidor. Por defecto: 127.0.0.1
* \--port: puerto del servidor. Por defecto: 5000
* \--max-bytes: límite local para validar el tamaño antes de enviar (debe ser coherente con el del servidor). Por defecto: 4096

---

## 5) Protocolo de comunicación

* Transporte: TCP (IPv4), comunicación tipo “stream”.
* Delimitación de mensajes: cada mensaje es una línea terminada en salto de línea (\n).
* Palabra de salida (lado cliente): éxito
* Respuesta del servidor por cada mensaje válido: Mensaje recibido: <timestamp ISO-8601 con zona horaria>

Reglas de validación principales:

* Se descartan líneas vacías.
* Se valida el tamaño máximo en bytes (UTF-8). Ejemplo: letras ASCII valen 1 byte; ñ/tildes suelen valer 2 bytes; un emoji típico, 4 bytes.

---

## 6) Persistencia (SQLite)

Tabla mensajes:

* id: INTEGER PRIMARY KEY AUTOINCREMENT
* contenido: TEXT NOT NULL
* fecha\_envio: TEXT NOT NULL (formato ISO-8601 con zona horaria)
* ip\_cliente: TEXT NOT NULL

Implementación: un único hilo escritor (DBWriterThread) consume una cola FIFO y realiza inserciones secuenciales con commit por mensaje. Esto evita contención de SQLite con múltiples hilos.

---

## 7) Logging

* Archivo: server.log (rotación hasta \~1 MB y 3 backups) y salida a consola.
* Nivel: INFO por defecto.
* Eventos registrados: inicio/parada de servidor, conexiones entrantes, validaciones, inserciones en cola y errores manejados.

---

## 8) Apagado ordenado

* Ctrl + C en el servidor: se deja de aceptar conexiones, se espera a los hilos de clientes en curso, se señala el evento de parada del escritor y se cierra la conexión a la base.
* El cliente termina al escribir éxito o si el servidor cierra la conexión.

---

## 9) Solución de problemas

* Puerto en uso: iniciar con otro puerto, por ejemplo: --port 5001
* No conecta desde otra PC: iniciar servidor con --host 0.0.0.0 y usar la IP correcta; revisar firewall de Windows/router.
* No aparece mensajes.db: verificar permisos de escritura en la carpeta actual o indicar otra ruta con --db.
* Mensaje demasiado largo: ajustar --max-bytes en servidor y cliente; o acortar el texto.

---

## 10) Créditos

Trabajo Práctico – PFO 1 “Programación sobre redes”. Estructura y código en Python usando solo librería estándar (sockets, threading, queue, sqlite3 y logging).