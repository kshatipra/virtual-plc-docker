"""Control panel for the plant. Example: python panel.py start"""

import os
import socket
import sys
import time

COMMANDS = ["start", "stop", "estop", "release", "break", "repair", "status", "watch"]


def send(word: str) -> str:
    address = (os.environ.get("PANEL_HOST", "localhost"), int(os.environ.get("PANEL_PORT", "5021")))
    with socket.create_connection(address, timeout=3) as connection:
        connection.sendall((word + "\n").encode())
        return connection.makefile().readline().strip()


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        sys.exit("usage: python panel.py " + "|".join(COMMANDS))
    if sys.argv[1] != "watch":
        print(send(sys.argv[1]))
        return
    while True:
        print(send("status"), flush=True)
        time.sleep(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except OSError as error:
        sys.exit(f"cannot reach the plant: {error}")
