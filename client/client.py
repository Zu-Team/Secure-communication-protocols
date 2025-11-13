# client/client.py
import socket
import ssl
from pathlib import Path

HOST = "127.0.0.1"
SECURE_PORT = 4443
UNSECURE_PORT = 8080

ENCODING = "utf-8"
LINE_SEP = b"\n"

BASE_DIR = Path(__file__).resolve().parent
DOWNLOAD_DIR = BASE_DIR / "downloads"
DOWNLOAD_DIR.mkdir(exist_ok=True)


def recv_line(conn, maxlen: int = 4096) -> str:
    buf = bytearray()
    while True:
        chunk = conn.recv(1)
        if not chunk:
            break
        if chunk == LINE_SEP:
            break
        buf.extend(chunk)
        if len(buf) > maxlen:
            raise ValueError("line too long")
    return buf.decode(ENCODING).strip()


def recv_exact(conn, size: int) -> bytes:
    data = b""
    while len(data) < size:
        chunk = conn.recv(min(4096, size - len(data)))
        if not chunk:
            break
        data += chunk
    if len(data) != size:
        raise ConnectionError("incomplete data received")
    return data


def connect_secure():
    context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    with socket.create_connection((HOST, SECURE_PORT)) as sock:
        with context.wrap_socket(sock, server_hostname=HOST) as ssock:
            print(f"[+] Connected securely via TLS ({ssock.version()})")
            interact(ssock, secure=True)


def connect_unsecure():
    with socket.create_connection((HOST, UNSECURE_PORT)) as sock:
        print("[+] Connected via unsecure plain TCP")
        interact(sock, secure=False)


def interact(conn, secure: bool):
    # أول رسالة ترحيب من السيرفر
    welcome = recv_line(conn)
    print(f"[server] {welcome}")

    while True:
        cmd = input("Command (LIST / GET <file> / QUIT): ").strip()
        if not cmd:
            continue

        # نرسل الأمر مع \n
        conn.sendall((cmd + "\n").encode(ENCODING))

        if cmd.lower() == "list":
            # الرد سطر أو أكثر، نكتفي بقراءة دفعة واحدة (كافية لعدد قليل من الملفات)
            data = conn.recv(4096).decode(ENCODING, errors="ignore")
            print(data)

        elif cmd.lower().startswith("get "):
            filename = cmd.split(maxsplit=1)[1]

            # أولاً نقرأ السطر الذي يحتوي على "OK 33 bytes" أو "ERR ..."
            header = recv_line(conn)
            if not header.startswith("OK"):
                print("[server]", header)
                continue

            # مثال الهيدر: "OK 33 bytes"
            parts = header.split()
            size = int(parts[1])

            # نقرأ بالضبط size بايت (محتوى الملف)
            data = recv_exact(conn, size)

            # نحفظه في client/downloads/filename
            out_path = DOWNLOAD_DIR / filename
            out_path.write_bytes(data)
            print(f"[+] Downloaded and saved to {out_path} ({len(data)} bytes)")

        elif cmd.lower() == "quit":
            # السيرفر سيرد بسطر "Goodbye!"
            reply = conn.recv(4096).decode(ENCODING, errors="ignore")
            print("[server]", reply)
            break

        else:
            # أوامر أخرى (غير مستخدمة الآن): نطبع الرد كما هو
            reply = conn.recv(4096).decode(ENCODING, errors="ignore")
            print("[server]", reply)


def main():
    print("1) Secure (TLS)\n2) Unsecure (Plain TCP)")
    choice = input("Choose connection type: ").strip()
    if choice == "1":
        connect_secure()
    else:
        connect_unsecure()


if __name__ == "__main__":
    main()

