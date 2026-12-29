# python3
# blood-tutor Trinkey M0 serial bridge (v2.2.0).
# Talks to the LispNYC uLisp firmware on the Adafruit NeoPixel Trinkey M0.
# Usage:
#   trinkey_bridge.py session PORT   spin blue while stdin stays open; when a plan
#                                    arrives on stdin (RESULT line, FRAME lines, END),
#                                    play it and exit. EOF on stdin exits at once.
#   trinkey_bridge.py show PORT R G B   light all 4 LEDs with one color and exit.
# The port is always closed in a finally block, reads and writes have timeouts,
# and a hard watchdog exits the process if anything stalls, so the port is never left locked.
import os, sys, time, select, termios, signal, fcntl, threading

MAX_CHANNEL = 120
BLUE = (0, 8, 36)
SPIN_BLUE = (0, 16, 72)
BLOOD_RED = (45, 0, 4)
WATCHDOG_S = 90.0

def watchdog():
    time.sleep(WATCHDOG_S)
    os._exit(3)

def clamp(v):
    try:
        n = int(v)
    except Exception:
        n = 0
    if n < 0:
        return 0
    if n > MAX_CHANNEL:
        return MAX_CHANNEL
    return n

def open_port(path):
    fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except Exception:
        pass
    a = termios.tcgetattr(fd)
    a[0] = 0
    a[1] = 0
    a[3] = 0
    a[2] = (a[2] & ~termios.CSIZE) | termios.CS8 | termios.CREAD | termios.CLOCAL
    a[2] &= ~(termios.PARENB | termios.CSTOPB)
    a[4] = termios.B9600
    a[5] = termios.B9600
    a[6][termios.VMIN] = 0
    a[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, a)
    termios.tcflush(fd, termios.TCIOFLUSH)
    return fd

def write_all(fd, data):
    sent = 0
    retries = 0
    while sent < len(data):
        try:
            n = os.write(fd, data[sent:])
            if n > 0:
                sent += n
                retries = 0
                continue
        except (BlockingIOError, InterruptedError):
            pass
        retries += 1
        if retries > 100:
            raise OSError("serial write timed out")
        time.sleep(0.002)

def read_reply(fd, wait_ms):
    buf = b""
    deadline = time.monotonic() + wait_ms / 1000.0
    while len(buf) < 2048:
        left = deadline - time.monotonic()
        if left <= 0:
            break
        r, _, _ = select.select([fd], [], [], left)
        if not r:
            break
        try:
            chunk = os.read(fd, 512)
        except (BlockingIOError, InterruptedError):
            continue
        if not chunk:
            break
        buf += chunk
        if buf.endswith(b"> "):
            break
        deadline = time.monotonic() + 0.035
    return buf

def send(fd, cmd, wait_ms):
    write_all(fd, cmd.encode("ascii"))
    return read_reply(fd, wait_ms)

def handshake(fd):
    probe = send(fd, "\r\n", 200)
    if b"> " not in probe:
        send(fd, "~\r\n", 450)
        probe = send(fd, "\r\n", 250)
    send(fd, "(pixels-begin)\r\n", 200)

def packed(c):
    return clamp(c[0]) * 65536 + clamp(c[1]) * 256 + clamp(c[2])

def show(fd, pixels):
    cmd = "(pixels " + " ".join(str(packed(p)) for p in pixels) + ")\r\n"
    send(fd, cmd, 160)

def spin_frame(step):
    active = step % 4
    return [SPIN_BLUE if i == active else (0, 0, 0) for i in range(4)]

def parse_plan(text):
    passed = False
    trinkey = False
    frames = []
    for raw in text.splitlines():
        parts = raw.split()
        if not parts:
            continue
        if parts[0] == "RESULT" and len(parts) >= 3:
            passed = parts[1] == "pass"
            trinkey = parts[2] == "1"
        elif parts[0] == "TRINKEY_FRAME" and len(parts) >= 13 and len(frames) < 32:
            vals = [clamp(x) for x in parts[1:13]]
            frames.append([tuple(vals[i * 3:i * 3 + 3]) for i in range(4)])
    return passed, trinkey, frames

def pulse_blood(fd):
    for r in (12, 30, 55, 30, 12):
        show(fd, [(r, 0, max(1, r // 10))] * 4)
        time.sleep(0.09)

def play_plan(fd, passed, trinkey, frames):
    if trinkey and frames:
        if passed:
            pulse_blood(fd)
        for f in frames:
            show(fd, f)
            time.sleep(0.09)
        if not passed:
            time.sleep(0.5)
            show(fd, [BLUE] * 4)
        return
    if passed:
        show(fd, [BLOOD_RED] * 4)
    else:
        show(fd, [BLUE] * 4)

class Stdin:
    def __init__(self):
        self.buf = b""
        self.eof = False
    def poll(self, timeout):
        if self.eof:
            time.sleep(timeout)
            return
        r, _, _ = select.select([0], [], [], timeout)
        if r:
            try:
                chunk = os.read(0, 4096)
            except (BlockingIOError, InterruptedError):
                return
            if not chunk:
                self.eof = True
            else:
                self.buf += chunk

def session(port):
    fd = open_port(port)
    try:
        handshake(fd)
        stdin = Stdin()
        step = 0
        show(fd, spin_frame(step))
        while True:
            stdin.poll(0.11)
            if b"END" in stdin.buf.split(b"\n") or stdin.eof:
                break
            step += 1
            show(fd, spin_frame(step))
        if stdin.eof and b"END" not in stdin.buf:
            return 0
        # Drain any trailing bytes briefly.
        end_wait = time.monotonic() + 0.5
        while not stdin.eof and time.monotonic() < end_wait:
            stdin.poll(0.05)
        passed, trinkey, frames = parse_plan(stdin.buf.decode("ascii", "replace"))
        play_plan(fd, passed, trinkey, frames)
        return 0
    finally:
        os.close(fd)

def show_once(port, r, g, b):
    fd = open_port(port)
    try:
        handshake(fd)
        show(fd, [(clamp(r), clamp(g), clamp(b))] * 4)
        return 0
    finally:
        os.close(fd)

def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    threading.Thread(target=watchdog, daemon=True).start()
    args = sys.argv[1:]
    try:
        if len(args) >= 2 and args[0] == "session":
            return session(args[1])
        if len(args) >= 5 and args[0] == "show":
            return show_once(args[1], args[2], args[3], args[4])
        sys.stderr.write("usage: trinkey_bridge.py session PORT | show PORT R G B\n")
        return 2
    except SystemExit:
        raise
    except Exception as e:
        sys.stderr.write("trinkey bridge error: %s\n" % e)
        return 1

if __name__ == "__main__":
    sys.exit(main())
