from __future__ import annotations

import socket
import threading
import time
import webbrowser

import uvicorn

from app.main import app


def find_port(host: str = "127.0.0.1", start_port: int = 8000, max_tries: int = 20) -> int:
    for port in range(start_port, start_port + max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if sock.connect_ex((host, port)) != 0:
                return port
    raise RuntimeError("No free local port found for the launcher.")


def open_browser_later(url: str, delay_seconds: float = 1.2) -> None:
    def worker() -> None:
        time.sleep(delay_seconds)
        webbrowser.open(url)

    threading.Thread(target=worker, daemon=True).start()


def main() -> None:
    host = "127.0.0.1"
    port = find_port(host=host)
    url = f"http://{host}:{port}"
    open_browser_later(url)
    uvicorn.run(app, host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
