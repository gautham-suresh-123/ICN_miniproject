import socket
import os
import time
import random

HOST = '127.0.0.1'
PORT = 5002
FILE_PATH = 'sample_file1.txt'
CHUNK_SIZE = 1024  # bytes

# create sample file if not exists
if not os.path.isfile(FILE_PATH):
    with open(FILE_PATH, 'wb') as f:
        f.write(b'This is a sample file for P2P testing.\n' * 1024)

file_size = os.path.getsize(FILE_PATH)
num_chunks = (file_size + CHUNK_SIZE - 1) // CHUNK_SIZE

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen(5)
print(f"[Server:{PORT}] Listening on {HOST}:{PORT} -- {file_size} bytes, {num_chunks} chunks")

def handle_client(conn, addr):
    try:
        # send metadata
        meta = f"SIZE {file_size} CHUNKS {num_chunks} CHUNK_SIZE {CHUNK_SIZE}\n"
        conn.sendall(meta.encode())

        while True:
            cmd = b''
            while not cmd.endswith(b'\n'):
                part = conn.recv(1024)
                if not part:
                    break
                cmd += part
            if not cmd:
                break
            line = cmd.decode().strip()
            if line.upper() == 'QUIT':
                break
            parts = line.split()
            if len(parts) == 2 and parts[0].upper() == 'GET':
                try:
                    idx = int(parts[1])
                    if idx < 0 or idx >= num_chunks:
                        conn.sendall(b'ERR\n')
                        continue
                except:
                    conn.sendall(b'ERR\n')
                    continue
                # send chunk
                with open(FILE_PATH, 'rb') as f:
                    f.seek(idx * CHUNK_SIZE)
                    chunk = f.read(CHUNK_SIZE)
                time.sleep(random.uniform(0, 0.03))  # network fluctuation
                conn.sendall(chunk)
            else:
                conn.sendall(b'ERR\n')
    except Exception as e:
        print(f"[Server:{PORT}] Error {addr}: {e}")
    finally:
        conn.close()

try:
    while True:
        conn, addr = server.accept()
        print(f"[Server:{PORT}] Connection from {addr}")
        handle_client(conn, addr)
except KeyboardInterrupt:
    print("\n[Server] Shutdown")
finally:
    server.close()
