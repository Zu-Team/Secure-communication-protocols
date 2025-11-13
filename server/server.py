# server/server.py
import socket, ssl, threading
from pathlib import Path

HOST = "0.0.0.0"
SECURE_PORT = 4443
UNSECURE_PORT = 8080

BASE_DIR = Path(__file__).resolve().parent
FILES_DIR = BASE_DIR / "files"
FILES_DIR.mkdir(exist_ok=True)

CERT_FILE = BASE_DIR / "server_cert.pem"
KEY_FILE  = BASE_DIR / "server_key.pem"

ENCODING = "utf-8"
LINE_SEP = b"\n"

def handle_client(conn, addr, secure=False):
    mode = "TLS" if secure else "PLAINTEXT"
    print(f"[+] Client {addr} connected via {mode}")
    try:
        conn.sendall(f"Welcome ({mode}) connection!\n".encode(ENCODING))
        while True:
            cmd = conn.recv(1024).decode(ENCODING).strip()
            if not cmd:
                break
            if cmd.lower() == "quit":
                conn.sendall(b"Goodbye!\n")
                break
            elif cmd.lower() == "list":
                files = [f.name for f in FILES_DIR.glob("*.txt")]
                conn.sendall(("\n".join(files) + "\n").encode(ENCODING))
            elif cmd.lower().startswith("get "):
                name = cmd[4:]
                path = FILES_DIR / name
                if path.exists() and path.suffix == ".txt":
                    data = path.read_bytes()
                    conn.sendall(f"OK {len(data)} bytes\n".encode(ENCODING))
                    conn.sendall(data)
                else:
                    conn.sendall(b"ERR File not found or invalid\n")
            else:
                conn.sendall(b"Unknown command. Use LIST, GET <file>, or QUIT\n")
    except Exception as e:
        print(f"[!] Error with {addr}: {e}")
    finally:
        conn.close()
        print(f"[x] Closed {addr} ({mode})")

def start_secure_server():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile=str(CERT_FILE), keyfile=str(KEY_FILE))
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM, 0) as sock:
        sock.bind((HOST, SECURE_PORT))
        sock.listen(5)
        print(f"[*] Secure TLS server on port {SECURE_PORT}")
        with context.wrap_socket(sock, server_side=True) as ssock:
            while True:
                conn, addr = ssock.accept()
                threading.Thread(target=handle_client, args=(conn, addr, True), daemon=True).start()

def start_unsecure_server():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((HOST, UNSECURE_PORT))
        sock.listen(5)
        print(f"[*] Unsecure plain server on port {UNSECURE_PORT}")
        while True:
            conn, addr = sock.accept()
            threading.Thread(target=handle_client, args=(conn, addr, False), daemon=True).start()

def main():
    threading.Thread(target=start_secure_server, daemon=True).start()
    threading.Thread(target=start_unsecure_server, daemon=True).start()
    print("[*] Both secure & unsecure servers running...")
    try:
        while True:
            pass
    except KeyboardInterrupt:
        print("\n[!] Server stopped.")

if __name__ == "__main__":
    main()

