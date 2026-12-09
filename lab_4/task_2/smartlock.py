import socket
import threading
import zlib

KEY = bytes.fromhex("077587662556ba962ac217")
OPCODE_UNLOCK = 0x01   

counter_value = 1000
counter_lock = threading.Lock()   


def build_frame(opcode: int, counter: int, challenge: bytes) -> bytes:
    counter_bytes = counter.to_bytes(2, "little")
    header = bytes([opcode]) + counter_bytes + challenge   # 7 bytes

    crc = zlib.crc32(header) & 0xFFFFFFFF
    crc_bytes = crc.to_bytes(4, "little")

    plaintext = header + crc_bytes                          # 11 bytes
    ciphertext = bytes(p ^ k for p, k in zip(plaintext, KEY))
    return ciphertext


def handle_client(conn, address):
    global counter_value
    print(f"Connection from {address}")

    with conn:
        buffer = b""

        while True:
            data = conn.recv(1024)
            if not data:
                print(f"{address}: connection closed")
                break

            buffer += data

            while b"\n" in buffer:
                raw, buffer = buffer.split(b"\n", 1)
                msg = raw.decode("utf-8", errors="ignore").strip()
                print(f"Received from {address}: {msg!r}")

                if not msg:
                    continue

                parts = msg.split()

                if parts[0] == "NOTIFY":
                    handle_notify(conn, parts, address)
                else:
                    print(f"Unexpected line from {address}, ignoring: {msg!r}")


def handle_notify(conn, parts, address):
    global counter_value

    # Expected: NOTIFY 0x<handle> <hex digits>
    if len(parts) != 3:
        print(f"Malformed NOTIFY from {address}: {parts}")
        return

    handle = parts[1]
    value_hex = parts[2]

    # 8 hex digits = 4 bytes -> this is the challenge notify
    if len(value_hex) == 8:
        challenge = bytes.fromhex(value_hex)

        with counter_lock:
            counter_value += 1
            this_counter = counter_value

        frame = build_frame(OPCODE_UNLOCK, this_counter, challenge)

        command_handle = "0x0043"   
        write_line = f"WRITE {command_handle} {frame.hex()}\n"
        conn.sendall(write_line.encode())
        print(f"Sent to {address}: {write_line.strip()}")

    # 22 hex digits = 11 bytes 
    elif len(value_hex) == 22:
        status_ciphertext = bytes.fromhex(value_hex)
        status_plaintext = bytes(c ^ k for c, k in zip(status_ciphertext, KEY))
        print(f"Status from {address}: byte={hex(status_plaintext[0])} "
              f"success={status_plaintext[0] == 0x00}")

    else:
        print(f"Unrecognized NOTIFY value length from {address}: {value_hex}")


def runserver(host="10.8.0.15", port=9101):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, port))
    server.listen()

    print(f"Server listening on {host}:{port}")

    while True:
        conn, address = server.accept()
        threading.Thread(target=handle_client, args=(conn, address), daemon=True).start()


if __name__ == "__main__":
    runserver()