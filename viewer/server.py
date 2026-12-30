# /// script
# requires-python = ">=3.9"
# dependencies = ["pyserial"]
# ///
"""Shows the XPPen tablet pen in the browser. Reads the Teensy's serial lines (firmware/it640) and streams them to a web page.

    .venv/bin/python viewer/server.py                          find the Teensy by itself
    .venv/bin/python viewer/server.py --port /dev/cu.usbmodem1 use this port
    .venv/bin/python viewer/server.py --record run.log         also save everything received
    .venv/bin/python viewer/server.py --replay viewer/sample.log   no hardware needed
"""
import argparse, json, queue, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
TEENSY_VID = 0x16C0


class Hub:
    """Hands every event to all open pages and remembers the state for pages opened later."""

    def __init__(self):
        self.lock = threading.Lock()
        self.clients = set()
        self.link = {"state": "searching", "name": ""}
        self.status = {}
        self.log = []

    def join(self):
        q = queue.Queue(maxsize=5000)
        with self.lock:
            q.put(["link", self.link])
            if self.status:
                q.put(["S", self.status])
            for line in self.log:
                q.put(["log", line])
            self.clients.add(q)
        return q

    def leave(self, q):
        with self.lock:
            self.clients.discard(q)

    def send(self, event):
        with self.lock:
            if event[0] == "S":
                self.status = event[1]
            elif event[0] == "log":
                self.log = (self.log + [event[1]])[-200:]
            elif event[0] == "link":
                if event[1] == self.link:
                    return
                self.link, self.status = event[1], {}
            for q in self.clients:
                try:
                    q.put_nowait(event)
                except queue.Full:      # page is stuck or in the background; it catches up with newer data
                    pass


def parse(line):
    """One serial line -> event list, or None for an empty line. Anything unknown is shown as a message."""
    if not line:
        return None
    f = line.split(",")
    try:
        if f[0] == "P" and len(f) == 8:
            return ["P"] + [int(v) for v in f[1:]]
        if f[0] == "O" and len(f) == 2:
            return ["O", int(f[1])]
        if f[0] == "K" and len(f) == 3:
            return ["K", int(f[1]), int(f[2])]
    except ValueError:
        pass
    if line.startswith("S "):
        return ["S", dict(kv.split("=", 1) for kv in line[2:].split() if "=" in kv)]
    return ["log", line[2:] if line.startswith("# ") else line]


class SerialSource(threading.Thread):
    def __init__(self, hub, port, record):
        super().__init__(daemon=True)
        self.hub, self.port, self.record, self.dev = hub, port, record, None

    def find(self):
        from serial.tools import list_ports
        if self.port:
            return self.port
        ports = [p.device for p in list_ports.comports() if p.vid == TEENSY_VID]
        return ports[0] if ports else None

    def run(self):
        import serial
        while True:
            port = self.find()
            if not port:
                self.hub.send(["link", {"state": "searching", "name": ""}])
                time.sleep(0.5)
                continue
            try:
                with serial.Serial(port, 115200, timeout=0.2, write_timeout=1) as dev:
                    self.dev = dev
                    self.hub.send(["link", {"state": "connected", "name": port}])
                    rest = b""
                    while True:
                        rest += dev.read(max(1, dev.in_waiting))
                        *lines, rest = rest.split(b"\n")
                        for raw in lines:
                            line = raw.decode("ascii", "replace").strip()
                            if self.record and line:
                                self.record.write(line + "\n")
                            event = parse(line)
                            if event:
                                self.hub.send(event)
            except (serial.SerialException, OSError) as e:
                self.hub.send(["link", {"state": "error", "name": f"{port}: {e}"}])
                time.sleep(1)
            finally:
                self.dev = None

    def command(self, c):
        dev = self.dev
        if not dev:
            return False
        try:
            dev.write(c.encode())
            return True
        except Exception:       # unplugged at this moment; run() notices and reconnects
            return False


class ReplaySource(threading.Thread):
    def __init__(self, hub, path):
        super().__init__(daemon=True)
        self.hub, self.name_ = hub, path.name
        self.events = [e for e in map(parse, path.read_text().splitlines()) if e]
        if not self.events:
            raise SystemExit(f"{path} is empty")

    def run(self):
        self.hub.send(["link", {"state": "replay", "name": self.name_}])
        while True:
            start, first = time.monotonic(), None
            for e in self.events:
                if e[0] in "POK":
                    first = e[1] if first is None else first
                    wait = ((e[1] - first) & 0xFFFFFFFF) / 1e6 - (time.monotonic() - start)
                    if wait > 0:
                        time.sleep(wait)
                self.hub.send(e)
            time.sleep(1)
            self.hub.send(["clear"])

    def command(self, c):
        return False


def make_handler(hub, source):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, body=b"", kind="text/plain"):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                self.reply(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/events":
                self.stream()
            else:
                self.reply(404)

        def do_POST(self):
            c = self.path.removeprefix("/cmd/")
            if self.path.startswith("/cmd/") and c in ("i", "r", "d"):
                self.reply(200 if source.command(c) else 503)
            else:
                self.reply(404)

        def stream(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            q = hub.join()
            try:
                while True:
                    try:
                        batch = [q.get(timeout=2)]
                        time.sleep(0.008)       # collect a few samples per message
                        while not q.empty():
                            batch.append(q.get_nowait())
                        out = "data: " + json.dumps(batch, separators=(",", ":")) + "\n\n"
                    except queue.Empty:
                        out = ": still here\n\n"
                    self.wfile.write(out.encode())
            except OSError:                     # page closed
                pass
            finally:
                hub.leave(q)

        def log_message(self, *a):
            pass

    return Handler


def main():
    ap = argparse.ArgumentParser(description="Pen tablet viewer")
    ap.add_argument("--port", help="serial port of the Teensy (default: find it)")
    ap.add_argument("--record", type=Path, help="append everything received to this file")
    ap.add_argument("--replay", type=Path, help="play a recorded file instead of using a Teensy")
    ap.add_argument("--http", type=int, default=8640, help="web port (default 8640)")
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()

    hub = Hub()
    if a.replay:
        source = ReplaySource(hub, a.replay)
    else:
        try:
            import serial  # noqa: F401
        except ImportError:
            raise SystemExit("pyserial is missing: uv pip install -p .venv/bin/python pyserial")
        source = SerialSource(hub, a.port, a.record.open("a", buffering=1) if a.record else None)
    server = ThreadingHTTPServer(("127.0.0.1", a.http), make_handler(hub, source))
    server.daemon_threads = True
    source.start()
    url = f"http://127.0.0.1:{a.http}/"
    print(f"Pen viewer: {url}   (Ctrl-C to stop)", flush=True)
    if not a.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
