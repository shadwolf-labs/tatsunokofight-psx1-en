"""Run the game in DuckStation through its GDB server (copied from Gatchaman PS1, 2026-12-08; adapted to VF-X:
controller input for both programs, the front end SLPS and GAME.EXE, both disc versions).

As a library:
    with ds_gdb.Session(disc=None, port=2345) as g:   # starts DuckStation (window), connects, game paused
        g.cont(seconds=30)                             # run 30 s (then pause)
        g.bp(0x80123456); hit = g.cont(seconds=60)     # run until the breakpoint (or timeout): registers or None
        g.read(0x80100000, 64); g.write(addr, bytes); g.dump("captures/x/ram.bin")   # 2 MB main memory
        g.keys("Return")                               # press keys in the window (tools/ds_keys.ps1 names)
Registers: dict with r0..r31 names (zero, at, v0 ... ra), sr, lo, hi, bad, cause, pc.

The shared settings.ini (..\\..\\Space Griffon\\tools\\ext\\duckstation) gets [Debug] EnableGDBServer for this run
only and is restored as soon as DuckStation has started. Uses the Japanese BIOS setting already in that ini.
"""
import os
import socket
import struct
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

NAMES = ("zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra "
         "sr lo hi bad cause pc").split()
INI = os.path.join(paths.EXT, "duckstation", "settings.ini")
KEYS = ((b"Start", b"Return"), (b"Cross", b"K"), (b"Circle", b"L"), (b"Square", b"J"), (b"Triangle", b"I"),
        (b"Up", b"W"), (b"Down", b"S"), (b"Left", b"A"), (b"Right", b"D"), (b"Select", b"Backspace"),
        (b"L1", b"Q"), (b"R1", b"E"), (b"L2", b"Z"), (b"R2", b"C"))
# Game input without the window (keyboard messages do not reach DuckStation): stop where the program decodes
# its controller buffer (the one it gave the BIOS with InitPAD: status, type, 2 button bytes, 0 = pressed) and
# write the buttons there. Per version: (breakpoint, buffer, the instruction word there = which program is loaded).
PADS = {
    "rev0": [(0x800126E8, 0x8005FCCC, 0x3C048006),     # SLPS_003.86 (front end): lui a0, 0x8006
             (0x8001FA80, 0x8009C590, None)],          # GAME.EXE pad read
    "rev1": [(0x800126E8, 0x8005FCFC, 0x3C048006),
             (0x80022034, 0x8009F6F0, None)],
}
BUTTONS = {"select": 0x0100, "start": 0x0800, "up": 0x1000, "right": 0x2000, "down": 0x4000, "left": 0x8000,
           "l2": 0x0001, "r2": 0x0002, "l1": 0x0004, "r1": 0x0008, "triangle": 0x0010, "circle": 0x0020,
           "cross": 0x0040, "square": 0x0080}


class Session:
    def __init__(self, disc=None, port=2345, state=None):
        self.disc = os.path.abspath(disc or paths.DISC)
        self.port = port
        self.state = state

    # --- launching -------------------------------------------------------------------------------------
    def __enter__(self):
        self.backup = backup = open(INI, "rb").read()
        try:
            # keyboard bindings for this run (extra lines next to the controller ones; ds_keys.ps1 names)
            # (DuckStation reads one binding per button: the controller lines are left out for this run)
            kb = b"".join(b"%s = Keyboard/%s\r\n" % kv for kv in KEYS)
            buttons = {k for k, _ in KEYS}
            lines, sect = [], None
            for ln in backup.split(b"\r\n"):
                if ln.startswith(b"["):
                    sect = ln
                if sect == b"[Pad1]" and ln.split(b" = ")[0] in buttons:
                    continue
                lines.append(ln)
            text = b"\r\n".join(lines).replace(b"[Pad1]\r\n", b"[Pad1]\r\n" + kb, 1)
            with open(INI, "wb") as f:   # binary: keep the file's own line endings
                f.write(text.rstrip() + b"\r\n\r\n[Debug]\r\nEnableGDBServer = true\r\nGDBServerPort = %d\r\n" % self.port)
            args = [paths.DUCKSTATION, "-batch"]
            if self.state:
                args += ["-statefile", os.path.abspath(self.state)]
            self.proc = subprocess.Popen(args + ["--", self.disc])
            deadline = time.time() + 30
            while True:
                try:
                    self.s = socket.create_connection(("127.0.0.1", self.port), timeout=2)
                    break
                except OSError:
                    if time.time() > deadline:
                        raise
                    time.sleep(0.3)
        except BaseException:
            self._restore()
            raise
        self.s.settimeout(None)
        self.buf = b""
        self.interrupt()
        return self

    def _restore(self):
        with open(INI, "wb") as f:
            f.write(self.backup)

    def __exit__(self, *exc):
        try:
            self.s.close()
        finally:
            self.proc.terminate()
            try:
                self.proc.wait(20)
            except subprocess.TimeoutExpired:
                self.proc.kill()
            self._restore()   # settings kept for the whole run (bindings are read when the game starts)

    # --- GDB remote protocol ---------------------------------------------------------------------------
    def _send(self, body):
        pkt = b"$" + body + b"#%02x" % (sum(body) & 0xFF)
        self.s.sendall(pkt)

    def _recv(self, timeout=None):
        self.s.settimeout(timeout)
        try:
            while True:
                i = self.buf.find(b"$")
                j = self.buf.find(b"#", i + 1) if i >= 0 else -1
                if i >= 0 and j >= 0 and len(self.buf) >= j + 3:
                    body = self.buf[i + 1:j]
                    self.buf = self.buf[j + 3:]
                    self.s.sendall(b"+")
                    return body
                chunk = self.s.recv(65536)
                if not chunk:
                    raise ConnectionError("DuckStation closed the connection")
                self.buf += chunk
        finally:
            self.s.settimeout(None)

    def cmd(self, body, timeout=10):
        self._send(body.encode() if isinstance(body, str) else body)
        return self._recv(timeout)

    def interrupt(self):
        self.s.sendall(b"\x03")
        try:
            return self._recv(5)
        except socket.timeout:
            return None

    def regs(self):
        txt = self.cmd("g").decode()
        r = bytes.fromhex("".join(c if c in "0123456789abcdefABCDEF" else "0" for c in txt))  # 'xx' = unknown
        vals = struct.unpack_from("<%dI" % (len(r) // 4), r)
        return dict(zip(NAMES, vals))

    def read(self, addr, n):
        out = b""
        while len(out) < n:
            k = min(0x800, n - len(out))
            out += bytes.fromhex(self.cmd("m%x,%x" % (addr + len(out), k)).decode())
        return out

    def write(self, addr, data):
        for o in range(0, len(data), 0x400):
            part = data[o:o + 0x400]
            assert self.cmd("M%x,%x:%s" % (addr + o, len(part), part.hex())) == b"OK"

    def dump(self, path, base=0x80000000, size=0x200000):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        data = self.read(base, size)
        open(path, "wb").write(data)
        return data

    def bp(self, addr, kind=0):
        """kind 0 = execute; 2/3/4 = write/read/access watchpoints (if DuckStation supports them)."""
        return self.cmd("Z%d,%x,4" % (kind, addr))

    def unbp(self, addr, kind=0):
        return self.cmd("z%d,%x,4" % (kind, addr))

    def cont(self, seconds=None):
        """Run. Returns the registers when a breakpoint stops the game, or None after `seconds` (then paused)."""
        self._send(b"c")
        try:
            self._recv(seconds)
        except socket.timeout:
            self.interrupt()
            return None
        return self.regs()

    def step(self):
        self._send(b"s")
        self._recv(5)
        return self.regs()

    def keys(self, *names, hold_ms=150):
        """Press keys (game running). Pause/continue around it is up to the caller."""
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        os.path.join(paths.ROOT, "tools", "ds_keys.ps1"), "-ProcessId", str(self.proc.pid),
                        "-HoldMs", str(hold_ms), "-Keys", ",".join(names)], capture_output=True)

    def pad(self, names, frames=4, release=4):
        """Hold buttons ('start', 'cross+up' ...) for `frames` pad reads, then nothing for `release` reads."""
        mask = 0
        for n in names.split("+"):
            mask |= BUTTONS[n.lower()]
        pads = PADS[paths.VER]
        if not hasattr(self, "_game_word"):
            exe = open(os.path.join(paths.DISCDIR, "GAME.EXE"), "rb").read()
            self._game_word = struct.unpack_from("<I", exe, pads[1][0] - 0x80010000 + 0x800)[0]
        for a, _, _ in pads:
            self.bp(a)
        try:
            i = 0
            while i < frames + release:
                r = self.cont(10)
                if r is None:
                    break
                for a, buf, word in pads:
                    if r["pc"] == a:
                        want = word if word is not None else self._game_word
                        if struct.unpack("<I", self.read(a, 4))[0] != want:
                            break                   # the other program's code at that address
                        m = mask if i < frames else 0
                        self.write(buf + 1, bytes((0x41, (~m >> 8) & 0xFF, ~m & 0xFF)))
                        i += 1
                        break
        finally:
            for a, _, _ in pads:
                self.unbp(a)

    def shot(self, path):
        """Picture of DuckStation's window (works while paused)."""
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        os.path.join(paths.ROOT, "tools", "capture_window.ps1"), "-ProcessId", str(self.proc.pid),
                        "-Out", os.path.abspath(path)], capture_output=True)

    def play(self, steps, outdir=None):
        """steps: 'wait:SECONDS', 'pad:BUTTONS[:FRAMES]', 'shot:NAME'. Game paused at the end."""
        for s in steps:
            kind, val = s.split(":", 1)
            if kind == "wait":
                if self.cont(float(val)):
                    return self.regs()       # a breakpoint stopped the game
            elif kind == "key":            # window key (does not reach the game here; kept for other setups)
                self._send(b"c")
                time.sleep(0.1)
                self.keys(*val.split("+"))
                time.sleep(0.2)
                self.interrupt()
            elif kind == "pad":            # pad:start / pad:cross+up / pad:start:30 (frames held)
                name, _, n = val.partition(":")
                self.pad(name, int(n) if n else 4)
            elif kind == "shot":
                self.shot(os.path.join(outdir, val + ".png"))
        return None

    def run_keys(self, plan):
        """plan: list of (seconds_to_run, key or None). Runs the game, pressing keys in between."""
        for secs, key in plan:
            self._send(b"c")
            if key:
                time.sleep(0.2)
                self.keys(key)
            try:
                self._recv(secs)
                return self.regs()           # stopped at a breakpoint
            except socket.timeout:
                self.interrupt()
        return None


def fmt(r):
    return " ".join("%s=%08x" % (k, r[k]) for k in ("pc", "ra", "a0", "a1", "a2", "a3", "v0", "v1",
                                                    "s0", "s1", "s2", "s3", "sp"))


if __name__ == "__main__":
    # quick self-test: run 40 s, print registers, dump memory
    with Session() as g:
        print(fmt(g.regs()))
        g.cont(40)
        print(fmt(g.regs()))
        g.dump(os.path.join(paths.ROOT, "captures", "gdbtest", "ram.bin"))
        print("ok")
