import socket
import time
import numpy as np
from sklearn.linear_model import LinearRegression

# Configuration: peer servers
peers = [
    ('127.0.0.1', 5001),  # Peer 1
    ('127.0.0.1', 5002)   # Peer 2
]

RECV_TIMEOUT = 5  # seconds

# Track speeds per peer
peer_speeds = {f'Peer{i+1}': [] for i in range(len(peers))}

# Get metadata from a peer 
def get_metadata(host, port):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(RECV_TIMEOUT)
        s.connect((host, port))
        meta = s.recv(1024).decode().strip()
        s.close()
        parts = meta.split()
        if len(parts) >= 6:
            file_size = int(parts[1])
            num_chunks = int(parts[3])
            chunk_size = int(parts[5])
            return file_size, num_chunks, chunk_size
    except:
        return None

# Request a single chunk 
def request_chunk(host, port, idx, expected_size):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(RECV_TIMEOUT)
        s.connect((host, port))
        _ = s.recv(1024)  # discard metadata
        s.sendall(f"GET {idx}\n".encode())

        data = b''
        start = time.time()
        while len(data) < expected_size:
            part = s.recv(min(4096, expected_size-len(data)))
            if not part:
                break
            data += part
        end = time.time()
        s.close()
        if data:
            return data, end-start
    except:
        return None, None

# Download all files from all peers 
for i, (host, port) in enumerate(peers):
    peer_name = f'Peer{i+1}'
    meta = get_metadata(host, port)
    if not meta:
        print(f"{peer_name} not available. Skipping.")
        continue

    file_size, num_chunks, chunk_size = meta
    print(f"{peer_name}: {file_size} bytes, {num_chunks} chunks, chunk_size={chunk_size}")

    assembled = [None] * num_chunks
    for idx in range(num_chunks):
        # predict speed using previous chunks
        speeds = peer_speeds[peer_name]
        if len(speeds) > 1:
            X = np.arange(len(speeds)).reshape(-1,1)
            y = np.array(speeds)
            model = LinearRegression()
            model.fit(X, y)
            pred_speed = model.predict([[len(speeds)]])[0]
        elif len(speeds) == 1:
            pred_speed = speeds[0]
        else:
            pred_speed = 0

        chunk_size_expected = chunk_size if idx < num_chunks-1 else (file_size-(num_chunks-1)*chunk_size)
        chunk, elapsed = request_chunk(host, port, idx, chunk_size_expected)

        if chunk is None:
            print(f"[{peer_name}] Failed to download chunk {idx}. Exiting.")
            break

        speed_kb_s = len(chunk)/1024/(elapsed if elapsed>0 else 1e-6)
        peer_speeds[peer_name].append(speed_kb_s)
        assembled[idx] = chunk

        print(f"[{peer_name}] Chunk {idx} received: {len(chunk)} bytes, {speed_kb_s:.2f} KB/s")

    # Save file from this peer
    save_path = f"recv_{i+1}"  # updated file names
    with open(save_path, 'wb') as f:
        for chunk in assembled:
            if chunk:
                f.write(chunk)
    avg_speed = sum(peer_speeds[peer_name])/len(peer_speeds[peer_name]) if peer_speeds[peer_name] else 0
    print(f"{peer_name} download complete. Saved as {save_path}. Avg speed: {avg_speed:.2f} KB/s\n")
