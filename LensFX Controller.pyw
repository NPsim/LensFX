"""
LensFX Controller
Desktop control panel for LensFX (the camera-only avatar effects) and the VRChat camera.

Controls every LensFX feature through your avatar's parameters, plus the handheld camera's
Zoom and Exposure, all over OSC. It follows changes you make in game (Action Menu or camera
sliders) and saves / loads presets of everything together, except Exposure and AE Compensation.

Color: Temperature is a white balance in Kelvin like a camera's (6500 K = unchanged, lower =
cooler), plus Tint and Saturation. Ambient Occlusion is camera-only and, like the Background
Mask, uses LensFX's depth light.

Spout Monitor: a floating window showing the VRChat camera's Spout output (camera in Stream
mode with Spout Stream on). Rotate 90° for the camera's vertical mode; Take Photo saves the
frame at full resolution (Photo, pinned under the video, with Monitor View under it). "Save
to VRChat photo folder" puts the app's photos in VRChat's own Pictures\\VRChat\\YYYY-MM folder
(or the folder set in VRChat's config.json). Take Photo + Raw saves
two PNGs of the same moment: with every effect, and with LensFX switched off for an instant
(the LensFX/Bypass parameter - re-run the installer once so the avatar has it). The Bypass
button in the main window's top bar switches LensFX off until you click it again. 1:1 Pixels
shows one camera pixel per screen pixel (right-drag or scroll to look around); hold the left
button on the picture to magnify by the Hold-click zoom amount, and drag to move around while
holding. Double-click still toggles full screen. Pre-Capture (Photo) keeps the last moment of
the Spout picture in memory; when you take a photo in VRChat, the frames from just before it are
saved in a "Pre-Capture" folder inside the photo folder. Pause Stream (next to Sender) stops drawing the picture
while the stream is still received. "Open camera as Print" switches the VRChat
camera to Print mode whenever it opens. White Balance > Pick Manual WB works like
Lightroom's eyedropper: click something that should be white or gray (1x1, 3x3 or 5x5
sample) and Temperature and Tint are set so it is. LensFX is bypassed while you pick. Reset WB goes back to 6500 K, Tint 0. The window can be made narrow (about 300 px): its
rows wrap instead of scrolling sideways. Needs the SpoutGL package; the app offers
to install it.

Auto WB at Head (White Balance in the Spout Monitor): LensFX has a gray card on your avatar, lit by
the world. The button shows the card to LensFX for a moment, reads the light on it and hides it again,
then sets Temperature and Tint so the card is gray; press it again wherever the light is different.

World Colors (in the Spout Monitor's scrolling part): Neutralize World Grading shows a color chart on
the camera for about 3 seconds and reads from the stream what the world's color grading makes of it.
LensFX then corrects the picture before the grading, so photos, prints and the preview come out
neutral. Untick World Colors for the world's own look. Show Calibration Chart puts the chart on the
camera, corrected as the picture is at the time, so prints and photos of it show others what the
correction does. Calibrations are kept per world in lensfx_world_colors.json beside this file; which
world you're in comes from VRChat's own log file on this PC.

VR Mode (top bar): one large window with the camera's picture and only the main controls over it (beside
it with Underscan), for a laser pointer in a headset (through a desktop overlay). A click on a menu button
opens its menu, dragging it left or right moves its main slider, two quick clicks put that menu back to
what the loaded preset has; menus close 5 seconds after the last press, and without Underscan the buttons
hide 5 seconds after the last movement. R Grip + R Stick to Zoom and LR Grip + R Stick
for Exposure read the controllers through SteamVR (openvr package; the app offers to install it). "LensFX VR Mode.pyw", which this app puts beside itself, starts straight in it, or
switches the app there if it's already running. It works with the same settings as this window.

Hide My Avatar (Camera section): hides your avatar from the camera and keeps LensFX on it running. You stay
hidden, camera open or not, until you untick it. It goes off when this app closes.

HDR Photo (Camera section): while it's on, each photo you take in VRChat carries the scene's light
packed into it, and the app writes a DNG with it beside the photo: 16-bit floating point, 20 stops,
half the photo's width and height. A chart in the photo shows the app what the world's color
grading did, so it can be undone; if the photo was changed in a way that can't be undone (vignette,
glow, grain), the app says so instead of saving a bad DNG.

Performance (in the Spout Monitor's scrolling part): VRChat's frame rate and how long the graphics
card works on each frame. Measure Effects switches the effects that are on off and back on, three
times each, and lists how many milliseconds a frame each one adds.

Depth of Field and Metering are in the Spout Monitor too, in its scrolling part, with Pick AF
Point next to Autofocus (they wait there while the monitor is closed; presets still cover them).

Lens Corrections has a switch like the other sections: off sets its effects to zero and hides the
controls, on brings the last amounts back. (The avatar has no separate switch for it.)
Hold Left Alt to Enable Lens Corrections: frame the shot without the lens effects, then hold Left Alt to
apply them. Works while VRChat (or anything else) is in front; the app only checks whether that
one key is down. Until you hold it the avatar gets zero for these, the sliders keep your amounts.

Camera Pose (in the Spout Monitor, under the video): moves / turns the VRChat camera over OSC
(/usercamera/Pose, world space) - pitch, yaw, roll, position and camera-relative moves. Turn
VRChat's auto-level off for the angles you set by hand. Freeze Roll holds the current roll:
if anything tilts the camera, the app turns it straight back. Like Zoom and Exposure, VRChat only
applies it while its camera is open and showing.

Metering: VRChat applies the camera's Exposure after LensFX, so this app keeps LensFX's
"Exposure Match" set to the camera's Exposure.

Needs:
  - OSC enabled in VRChat (Action Menu > Options > OSC > Enabled)
  - An avatar with LensFX installed (parameters "LensFX/...")
  - Python 3.11+. The libraries it needs (LIBRARIES below) are installed with one click at the first start

Ports: VRChat receives OSC on 9000 and sends on 9001. This app sends to 9000. To hear VRChat it
does NOT open 9001 (only one app can, and face-tracking apps such as VRCFaceTracking need VRChat's
messages too): it opens its own private port and announces it with OSCQuery, and VRChat sends it
its own copy. So it runs alongside Orbit Spotlight Companion, VRCFaceTracking and other OSCQuery
apps. "Use port 9001" in the top bar switches back to the old way, which blocks those apps.
VRChat doesn't send camera messages (mode, pose, zoom, exposure) over OSCQuery, so in that mode
the app reads them from VRChat's OSCQuery server on this PC instead: the mode twice a second
while the camera is closed; while it's open, the camera values 10 times a second with the Spout
Monitor open (live Camera Pose), else twice a second.
"""

import collections
import concurrent.futures
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import warnings

APP_NAME = "LensFX Controller"
APP_BUILD = "Build 196 - 2027-01-01 - fa15c9"          # stamped by tools/build.py: "Build N - date - fingerprint"


# ---------------------------------------------------------------------------- package check
def _message_box(text, yes_no=False, error=False):
    """A dialog that works before PySide6 exists: Windows MessageBox, else Tk, else the console."""
    if sys.platform == "win32":
        import ctypes
        flags = (0x4 if yes_no else 0x0) | (0x10 if error else (0x20 if yes_no else 0x40))
        return ctypes.windll.user32.MessageBoxW(None, text, APP_NAME, flags) == 6   # 6 = Yes
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        if yes_no:
            return messagebox.askyesno(APP_NAME, text)
        (messagebox.showerror if error else messagebox.showinfo)(APP_NAME, text)
        return True
    except Exception:
        print(text)
        return (input("[y/N] ").strip().lower() == "y") if yes_no else True


# imported as, installed as, shown as, what it's for, MB to download (about), does the app need it to start?
LIBRARIES = (
    ("PySide6", "PySide6-Essentials", "PySide6", "The app's windows", 83, True),
    ("pythonosc", "python-osc", "python-osc", "Sends and receives VRChat's settings", 1, True),
    ("zeroconf", "zeroconf", "zeroconf", "Lets VRChat and the app find each other", 1, True),
    ("numpy", "numpy", "numpy", "Picture calculations", 14, True),
    ("SpoutGL", "SpoutGL", "SpoutGL", "The live picture in the Spout Monitor and VR Mode", 1, False),
    ("openvr", "openvr", "openvr", "Grip and stick controls in VR Mode", 1, False),
)


def has_library(name):
    """Can it be imported? (An empty folder left behind by an uninstall doesn't count.)"""
    spec = importlib.util.find_spec(name)
    return spec is not None and spec.origin is not None


def console_python():
    """This Python with a console: pip needs it, the app itself runs without one."""
    python = sys.executable
    if python.lower().endswith("pythonw.exe"):
        console = python[:-len("pythonw.exe")] + "python.exe"
        if os.path.exists(console):
            return console
    return python


def pip_command(*packages):
    user = [] if sys.prefix != sys.base_prefix else ["--user"]      # a virtual environment has no user folder
    return [console_python(), "-m", "pip", "install", *user, *packages]


def restart_app():
    """A fresh copy of the app, which finds the libraries that were just installed."""
    subprocess.Popen([sys.executable, os.path.abspath(__file__)] + sys.argv[1:])


class LibraryInstaller(threading.Thread):
    """Runs pip for one library after the other. told(what, library, value) comes from this thread: "percent",
    "text" (what pip is doing), "done" (None = worked, else why not), and at the end "all" (did everything needed work?).
    It stops at the first one that doesn't work and that the app can't start without."""

    def __init__(self, libraries, told):
        super().__init__(daemon=True)
        self.libraries, self.told, self.proc, self.stopped = libraries, told, None, False

    def run(self):
        fine = True
        for lib in self.libraries:
            if self.stopped:
                return
            why = self.install(lib)
            if self.stopped:
                return
            self.told("done", lib, why)
            if why is not None and lib[5]:              # no use going on without this one
                fine = False
                break
        self.told("all", None, fine)

    def install(self, lib):
        """None = it's installed, else what went wrong."""
        cmd = pip_command("--disable-pip-version-check", "--no-input", *self.bar(), lib[1])
        last, error = "", ""
        self.told("text", lib, f"Asking for {lib[2]}\u2026")
        try:
            self.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            for line in self.proc.stdout:
                line = line.strip()
                part = re.fullmatch(r"Progress (\d+) of (\d+)", line)
                if part:
                    self.told("percent", lib, 100 * int(part[1]) // max(int(part[2]), 1))
                elif line:
                    last = line
                    error = line if line.startswith("ERROR") else error
                    self.told("text", lib, line)
            return None if self.proc.wait() == 0 else error or last or "pip stopped without saying why"
        except OSError as e:
            return str(e)

    @staticmethod
    def bar():
        """How far a download is, as plain lines (pip 24.1 and newer)."""
        try:
            from importlib.metadata import version
            new = tuple(int(n) for n in version("pip").split(".")[:2]) >= (24, 1)
        except Exception:                   # noqa: BLE001  (no pip, or a strange version)
            new = False
        return ["--progress-bar", "raw"] if new else ["--progress-bar", "off"]

    def stop(self):
        self.stopped = True
        if self.proc is not None and self.proc.poll() is None:
            self.proc.kill()


class LibraryWindow:
    """The first start: which libraries the app needs and what for. One click installs them, then the app restarts.
    Made with Tk, which comes with Python, because the app's own windows need PySide6."""
    BACK, ROW, LINE, TEXT, DIM, HOT, GOOD, BAD = ("#252528", "#1c1c1e", "#3c3c42", "#e1e1e1", "#9a9aa0", "#e88c28",
                                                  "#7fc97f", "#ff7b6b")

    def __init__(self, missing):
        import queue
        import tkinter as tk
        if sys.platform == "win32":
            import ctypes
            for call in (lambda: ctypes.windll.shcore.SetProcessDpiAwareness(1),        # sharp on scaled screens
                         lambda: ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                             ctypes.c_wchar_p("LensFX.Controller"))):
                try:
                    call()
                except Exception:           # noqa: BLE001  (only looks)
                    pass
        self.missing, self.news, self.worker, self.finished = missing, queue.Queue(), None, False
        self.tk, self.root = tk, tk.Tk()
        self.root.withdraw()
        self.k = k = self.root.winfo_fpixels("1i") / 96.0
        px = lambda n: round(n * k)
        family = "Segoe UI" if sys.platform == "win32" else "TkDefaultFont"
        font = lambda size, *style: (family, -px(size), *style)         # minus: pixels
        self.root.title(APP_NAME)
        self.root.configure(bg=self.BACK)
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.set_icon()
        label = lambda parent, text, size=14, color=self.TEXT, bg=self.BACK, style=(), **kw: tk.Label(
            parent, text=text, font=font(size, *style), fg=color, bg=bg, anchor="w", justify="left", **kw)
        box = tk.Frame(self.root, bg=self.BACK)
        box.pack(padx=px(26), pady=px(22))
        label(box, f"Welcome to {APP_NAME}", 22, style=("bold",)).pack(anchor="w")
        size = sum(lib[4] for lib in missing)
        label(box, "The app needs these free Python libraries. One click installs them all"
                   f" (about {round(size, -1) if size > 20 else size} MB),\nthen the app starts by itself.", 14, self.DIM).pack(anchor="w", pady=(px(4), px(16)))
        table = tk.Frame(box, bg=self.LINE)                             # its color shows as the lines between the cells
        table.pack(fill="x")
        table.columnconfigure(1, weight=1)
        self.status = {}
        for col, (words, wide) in enumerate((("Library", 0), ("What it's for", 0), ("Status", px(170)))):
            table.columnconfigure(col, minsize=wide)
            label(table, words, 13, self.DIM, self.BACK, padx=px(12), pady=px(6)).grid(row=0, column=col, sticky="nsew", pady=(0, 1))
        for row, lib in enumerate(LIBRARIES, 1):
            there = lib not in missing
            cells = (label(table, lib[2], 14, self.TEXT, self.ROW, ("bold",), padx=px(12), pady=px(8)),
                     label(table, lib[3], 14, self.TEXT, self.ROW, padx=px(12), pady=px(8)),
                     label(table, "Installed" if there else f"{lib[4]} MB", 14, self.GOOD if there else self.DIM, self.ROW,
                           padx=px(12), pady=px(8)))
            for col, cell in enumerate(cells):
                cell.grid(row=row, column=col, sticky="nsew", pady=(0, 1))
            self.status[lib] = cells[2]
        self.bar = tk.Canvas(box, height=px(6), bg=self.ROW, highlightthickness=0)
        self.bar.pack(fill="x", pady=(px(16), px(6)))
        self.fill = self.bar.create_rectangle(0, 0, 0, px(6), fill=self.HOT, width=0)
        self.say = label(box, "", 12, self.DIM, height=2)
        self.say.pack(fill="x")
        foot = tk.Frame(box, bg=self.BACK)
        foot.pack(fill="x", pady=(px(10), 0))
        label(foot, f"Python {sys.version.split()[0]}  \u00b7  {os.path.dirname(sys.executable)}", 11, self.DIM,
              wraplength=px(330)).pack(side="left")
        button = lambda text, do, back, fore, style=(): tk.Button(
            foot, text=text, command=do, font=font(15, *style), bg=back, fg=fore, activebackground=back, activeforeground=fore,
            disabledforeground=self.DIM, relief="flat", bd=0, padx=px(20), pady=px(7), cursor="hand2")
        self.go = button("Install All and Start", self.start, self.HOT, "#141414", ("bold",))
        self.go.pack(side="right")
        self.quit = button("Quit", self.close, "#3a3a40", self.TEXT)
        self.quit.pack(side="right", padx=px(10))
        self.root.update_idletasks()
        self.say.configure(wraplength=box.winfo_reqwidth() - px(4))
        w, h = self.root.winfo_reqwidth(), self.root.winfo_reqheight()
        self.root.geometry(f"+{(self.root.winfo_screenwidth() - w) // 2}+{max((self.root.winfo_screenheight() - h) // 2 - px(30), 0)}")
        self.root.deiconify()
        self.dark_title()
        self.root.lift()
        self.go.focus_set()
        self.root.bind("<Return>", lambda _e: self.go.invoke())
        self.root.bind("<Escape>", lambda _e: self.close())

    def set_icon(self):
        """The app's icon, which is further down in this file."""
        try:
            import base64
            import struct
            with open(os.path.abspath(__file__), encoding="utf-8") as f:
                data = base64.b64decode(re.search(r'^ICON_ICO = """(.*?)"""', f.read(), re.S | re.M)[1])
            spans = [struct.unpack_from("<II", data, 6 + 16 * i + 8) for i in range(struct.unpack_from("<H", data, 4)[0])]
            self.icons = [self.tk.PhotoImage(data=base64.b64encode(data[start:start + length])) for length, start in spans]
            self.root.iconphoto(True, *self.icons[::-1])
        except Exception:                   # noqa: BLE001  (then it's Tk's icon)
            pass

    def dark_title(self):
        if sys.platform == "win32":
            try:
                import ctypes
                window = ctypes.windll.user32.GetParent(self.root.winfo_id())
                ctypes.windll.dwmapi.DwmSetWindowAttribute(window, 20, ctypes.byref(ctypes.c_int(1)), 4)
            except Exception:               # noqa: BLE001  (Windows 10 before 20H1)
                pass

    def start(self):
        if self.worker is not None:
            return
        self.go.configure(state="disabled", text="Installing\u2026", bg="#3a3a40", cursor="arrow")
        for lib in self.missing:
            self.status[lib].configure(text="Waiting", fg=self.DIM)
        self.total, self.ready = sum(lib[4] + 2 for lib in self.missing), 0
        self.worker = LibraryInstaller(list(self.missing), lambda *a: self.news.put(a))
        self.worker.start()
        self.root.after(60, self.look)

    def look(self):
        """What the installing thread has said since the last time."""
        while not self.news.empty():
            what, lib, value = self.news.get()
            if what == "percent":
                self.status[lib].configure(text=f"Downloading {value}%", fg=self.HOT)
                self.show_bar(self.ready + lib[4] * value / 100)
            elif what == "text":
                self.tell("The server didn't answer. Trying again\u2026" if "Retrying" in value else value)
                if not value.startswith("Downloading"):
                    self.status[lib].configure(text="Installing\u2026", fg=self.HOT)
            elif what == "done":
                self.ready += lib[4] + 2
                self.show_bar(self.ready)
                if value is None:
                    self.missing = [m for m in self.missing if m is not lib]
                    self.status[lib].configure(text="Installed", fg=self.GOOD)
                else:
                    self.status[lib].configure(text="Didn't work", fg=self.BAD)
                    self.why = value
            elif what == "all":
                self.worker = None
                return self.end(value)
        self.root.after(60, self.look)

    def show_bar(self, part):
        self.bar.coords(self.fill, 0, 0, self.bar.winfo_width() * min(part / max(self.total, 1), 1), self.bar.winfo_height())

    def tell(self, text, color=None):
        self.say.configure(text=text if len(text) < 170 else text[:170] + "\u2026", fg=color or self.DIM)

    def end(self, fine):
        if fine:
            left = [lib[2] for lib in self.missing]                     # only ones the app can start without
            self.tell("Everything is installed. Starting the app\u2026" if not left else
                      f"Starting the app without {' and '.join(left)}. It offers to install that again when you need it.", self.TEXT)
            self.go.configure(text="Starting\u2026")
            self.finished = True
            self.quit.pack_forget()
            self.root.after(1200 if not left else 4000, self.root.destroy)
        else:
            print(self.why)
            self.show_bar(0)
            for lib in self.missing:
                if self.status[lib].cget("text") == "Waiting":
                    self.status[lib].configure(text=f"{lib[4]} MB")
            self.tell(f"{self.why}\nCheck your internet connection and try again.", self.BAD)
            self.go.configure(state="normal", text="Try Again", bg=self.HOT, cursor="hand2")

    def close(self):
        if self.worker is not None:
            self.worker.stop()
        if not self.finished:
            self.root.destroy()

    def run(self):
        """True once everything the app needs is installed."""
        self.root.mainloop()
        return self.finished


def ensure_packages():
    """If a library the app can't start without is missing: show what they're for, install them, restart the app."""
    missing = [lib for lib in LIBRARIES if not has_library(lib[0]) and (lib[0] != "SpoutGL" or sys.platform == "win32")]
    if not any(lib[5] for lib in missing):
        return
    try:
        window = LibraryWindow(missing)
    except Exception as e:                  # noqa: BLE001  (a Python without Tk)
        print(e)
        fine = install_without_window(missing)
    else:
        fine = window.run()
    if fine:
        restart_app()
    raise SystemExit(0 if fine else 1)


def install_without_window(missing):
    names = [lib[1] for lib in missing]
    if not _message_box(f"{APP_NAME} needs these free Python libraries:\n\n"
                        + "\n".join(f"{lib[2]}: {lib[3]}" for lib in missing)
                        + "\n\nInstall them all now? The app starts by itself afterwards.", yes_no=True):
        return False
    kwargs = {"creationflags": subprocess.CREATE_NEW_CONSOLE} if sys.platform == "win32" else {}
    try:
        fine = subprocess.run(pip_command(*names), **kwargs).returncode == 0
    except OSError as e:
        fine = False
        print(e)
    if not fine:
        _message_box("Installing failed. Open a terminal and run:\n\n"
                     f"    {console_python()} -m pip install {' '.join(names)}", error=True)
    return fine


ensure_packages()

from PySide6 import QtCore, QtGui, QtNetwork, QtWidgets   # noqa: E402  (after the package check)
from PySide6.QtCore import Qt                          # noqa: E402
import socket                                          # noqa: E402
import struct                                          # noqa: E402
import base64                                          # noqa: E402
import numpy as np                                     # noqa: E402
from pythonosc.dispatcher import Dispatcher            # noqa: E402
from pythonosc.osc_message import OscMessage           # noqa: E402
from pythonosc.osc_message_builder import OscMessageBuilder  # noqa: E402
from pythonosc.udp_client import SimpleUDPClient       # noqa: E402

# ---------------------------------------------------------------------------
# Shared OSC port (built in; identical in Orbit Spotlight Companion and LensFX Controller)
# VRChat sends OSC to one port (9001). The first app to open it becomes the HOST and forwards
# a copy of every packet to the others; later apps are GUESTS on a private port that register
# with the host. If the host closes, a guest takes the port over within a few seconds.
# ---------------------------------------------------------------------------
REGISTER_ADDR = "/companion_relay/register"
REGISTER_EVERY_S = 3.0      # guests re-register (and try to take over the port) this often
GUEST_EXPIRES_S = 12.0      # the host forgets a guest it hasn't heard from in this long


def _bind(host, port):
    """Exclusive UDP bind, so two apps can't both 'own' the port (Windows allows that otherwise)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
        try:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        except OSError:
            pass
    try:
        s.bind((host, port))
    except OSError:
        s.close()
        return None
    s.settimeout(0.5)
    return s


class SharedOscListener:
    def __init__(self, dispatcher, host="127.0.0.1", port=9001, name="app"):
        self.dispatcher = dispatcher
        self.host, self.port, self.name = host, port, name
        self.sock = None
        self.role = None             # "host" or "guest"
        self.guests = {}             # guest port -> last time it registered
        self._stop = threading.Event()
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ public
    def start(self):
        """Returns True once listening (as host or guest); False only if no port could be opened."""
        if not self._become_host():
            self.sock = _bind(self.host, 0)          # private port picked by the OS
            if self.sock is None:
                return False
            self.role = "guest"
            self._register()
        threading.Thread(target=self._receive_loop, daemon=True).start()
        threading.Thread(target=self._maintain_loop, daemon=True).start()
        return True

    def stop(self):
        self._stop.set()
        with self._lock:
            if self.sock:
                self.sock.close()
                self.sock = None

    @property
    def listen_port(self):
        with self._lock:
            return self.sock.getsockname()[1] if self.sock else None

    def describe(self):
        if self.role == "host":
            n = len(self.guests)
            return "listening on %d" % self.port + (" (sharing with %d other app%s)" % (n, "" if n == 1 else "s") if n else "")
        if self.role == "guest":
            return "sharing port %d with another app" % self.port
        return "not listening"

    # ------------------------------------------------------------------ internals
    def _become_host(self):
        s = _bind(self.host, self.port)
        if s is None:
            return False
        with self._lock:
            old = self.sock
            self.sock, self.role = s, "host"
        if old:
            old.close()
        return True

    def _register(self):
        port = self.listen_port
        if not port:
            return
        b = OscMessageBuilder(address=REGISTER_ADDR)
        b.add_arg(int(port))
        try:
            with self._lock:
                if self.sock:
                    self.sock.sendto(b.build().dgram, (self.host, self.port))
        except OSError:
            pass

    def _maintain_loop(self):
        while not self._stop.wait(REGISTER_EVERY_S):
            if self.role == "guest":
                # The host may have closed: take the port over if it's free, else re-register.
                if not self._become_host():
                    self._register()
            else:
                cutoff = time.time() - GUEST_EXPIRES_S
                for p, t in list(self.guests.items()):
                    if t < cutoff:
                        self.guests.pop(p, None)

    def _receive_loop(self):
        while not self._stop.is_set():
            with self._lock:
                s = self.sock
            if s is None:
                return
            try:
                data, addr = s.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError:
                if self._stop.is_set():
                    return
                time.sleep(0.05)            # socket swapped (guest became host); pick up the new one
                continue

            if data.startswith(REGISTER_ADDR.encode()):
                if self.role == "host":
                    try:
                        port = int(OscMessage(data).params[0])
                        if port != self.port:
                            self.guests[port] = time.time()
                    except Exception:
                        pass
                continue

            if self.role == "host":
                for p in list(self.guests):
                    try:
                        s.sendto(data, (self.host, p))
                    except OSError:
                        self.guests.pop(p, None)
            try:
                self.dispatcher.call_handlers_for_packet(data, addr)
            except Exception:
                pass                         # a malformed packet must never stop listening


# ---------------------------------------------------------------------------
# OSCQuery listener (built in; identical in Orbit Spotlight Companion and LensFX Controller)
# VRChat sends its OSC output to port 9001, but only one app can listen there, and face-tracking
# apps (VRCFaceTracking and others) rely on getting VRChat's messages too. So by default this app
# never opens 9001. It opens its own private port and advertises it with OSCQuery: mDNS services
# "_oscjson._tcp" and "_osc._udp", plus a small HTTP server listing the addresses it wants.
# VRChat finds it and sends it its own copy of those messages, as it does for VRCFaceTracking, so
# every app hears VRChat and none blocks another. Needs the zeroconf package.
# SharedOscListener (port 9001) above is kept only as an opt-in fallback.
# ---------------------------------------------------------------------------
import http.server       # noqa: E402
import random            # noqa: E402

OSCQUERY_EXTENSIONS = {"ACCESS": True, "CLIPMODE": False, "RANGE": True, "TYPE": True, "VALUE": True}


class OscQueryListener:
    """Same interface as SharedOscListener: start(), stop(), listen_port, describe(), role."""
    LOCALHOST = "127.0.0.1"

    def __init__(self, dispatcher, name, wants):
        self.dispatcher = dispatcher
        self.name = name                       # VRChat shows this when it finds the app
        self.wants = list(wants)               # OSC addresses VRChat should send here
        self.role = None
        self.error = None                      # set if starting or advertising failed
        self.advertised = False
        self.sock = None
        self.http = None
        self.zc = None
        self._stop = threading.Event()
        self._tree = self._build_tree()

    # ------------------------------------------------------------------ public
    def start(self):
        """Opens the private port and the HTTP server, then advertises in the background.
        Returns False (with .error set) if zeroconf is missing or a port can't be opened."""
        try:
            import zeroconf  # noqa: F401
        except ImportError:
            self.error = "the zeroconf package isn't installed (pip install zeroconf)"
            return False
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.bind((self.LOCALHOST, 0))        # private port picked by the OS
        except OSError as e:
            s.close()
            self.error = "couldn't open a port (%s)" % e
            return False
        s.settimeout(0.5)
        self.sock = s
        try:
            self.http = http.server.ThreadingHTTPServer((self.LOCALHOST, 0), self._handler_class())
        except OSError as e:
            s.close()
            self.sock = None
            self.error = "couldn't start the OSCQuery server (%s)" % e
            return False
        self.http.daemon_threads = True
        self.role = "oscquery"
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        threading.Thread(target=self._receive_loop, daemon=True).start()
        threading.Thread(target=self._advertise, daemon=True).start()
        return True

    def stop(self):
        self._stop.set()
        zc, self.zc = self.zc, None
        if zc is not None:
            try:
                zc.unregister_all_services()   # tells VRChat the app is gone
                zc.close()
            except Exception:
                pass
        if self.http is not None:
            try:
                self.http.shutdown()
                self.http.server_close()
            except Exception:
                pass
            self.http = None
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

    @property
    def listen_port(self):
        s = self.sock
        try:
            return s.getsockname()[1] if s else None
        except OSError:
            return None

    @property
    def http_port(self):
        return self.http.server_address[1] if self.http else None

    def describe(self):
        if self.role != "oscquery":
            return "not listening"
        if self.error:
            return "listening on port %s, but %s" % (self.listen_port, self.error)
        return "listening on port %s via OSCQuery%s" % (
            self.listen_port, "" if self.advertised else " (announcing to VRChat...)")

    # ------------------------------------------------------------------ internals
    def _build_tree(self):
        root = {"DESCRIPTION": "root node", "FULL_PATH": "/", "ACCESS": 0, "CONTENTS": {}}
        for addr in self.wants:
            node = root
            parts = [p for p in addr.split("/") if p]
            for i, part in enumerate(parts):
                full = "/" + "/".join(parts[:i + 1])
                node = node.setdefault("CONTENTS", {}).setdefault(
                    part, {"FULL_PATH": full, "ACCESS": 2, "DESCRIPTION": "received from VRChat"})
            if addr == "/avatar/change":
                node["TYPE"] = "s"
        return root

    def _node(self, path):
        node = self._tree
        for part in [p for p in path.split("/") if p]:
            node = node.get("CONTENTS", {}).get(part)
            if node is None:
                return None
        return node

    def _host_info(self):
        return {"NAME": self.name, "EXTENSIONS": OSCQUERY_EXTENSIONS, "OSC_IP": self.LOCALHOST,
                "OSC_PORT": self.listen_port, "OSC_TRANSPORT": "UDP"}

    def _handler_class(self):
        listener = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                path, _, query = self.path.partition("?")
                body = listener._host_info() if "HOST_INFO" in query or "HOST_INFO" in path else listener._node(path)
                if body is None:
                    data, code = b"OSC Path not found", 404
                else:
                    data, code = json.dumps(body).encode("utf-8"), 200
                self.send_response(code)
                self.send_header("Content-Type", "application/json" if code == 200 else "text/plain")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        return Handler

    def _advertise(self):
        try:
            from zeroconf import ServiceInfo, Zeroconf
            inst = "%s-%04d" % ("".join(c if c.isalnum() else "-" for c in self.name), random.randint(0, 9999))
            addresses = [socket.inet_aton(self.LOCALHOST)]
            props = {"txtvers": "1"}
            infos = [
                ServiceInfo("_oscjson._tcp.local.", "%s._oscjson._tcp.local." % inst, port=self.http_port,
                            properties=props, server="%s.oscjson.local." % inst, addresses=addresses),
                ServiceInfo("_osc._udp.local.", "%s._osc._udp.local." % inst, port=self.listen_port,
                            properties=props, server="%s.osc.local." % inst, addresses=addresses),
            ]
            zc = Zeroconf()
            self.zc = zc
            for info in infos:
                if self._stop.is_set():
                    return
                zc.register_service(info, allow_name_change=True)
            self.advertised = not self._stop.is_set()
        except Exception as e:
            self.error = "couldn't announce it to VRChat over mDNS (%s)" % e

    def _receive_loop(self):
        while not self._stop.is_set():
            s = self.sock
            if s is None:
                return
            try:
                data, addr = s.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError:
                return
            try:
                self.dispatcher.call_handlers_for_packet(data, addr)
            except Exception:
                pass                         # a malformed packet must never stop listening


try:
    from zeroconf import ServiceBrowser, Zeroconf
    HAVE_ZEROCONF = True
except ImportError:
    HAVE_ZEROCONF = False

VRC_IP = "127.0.0.1"
SEND_PORT = 9000
LISTEN_PORT = 9001
SEND_INTERVAL_MS = 40          # coalesce slider drags to ~25 messages/second per control
USER_HOLD_S = 0.6              # ignore incoming values for a control this long after you touch it

HERE = os.path.dirname(os.path.abspath(__file__))
PRESET_FILE = os.path.join(HERE, "lensfx_presets.json")
OLD_PRESET_FILE = os.path.join(HERE, "vrc_camera_presets.json")   # from "VRC Camera Presets"
SETTINGS_FILE = os.path.join(HERE, "lensfx_controller_settings.json")  # window options

P = "/avatar/parameters/LensFX/"
CAM = "/usercamera/"

# ---- Aspect mapping (must match the LensFX shader and installer) ----
OFF_ZONE = 0.02
MAX_ASPECT = 32.0 / 9.0
ZERO_ASPECT = 16.0 / 9.0
ASPECT_PRESETS = [
    ("32:9", "Super Ultrawide", 32.0 / 9.0),
    ("2.39:1", "CinemaScope", 2.39),
    ("2:1", "Panoramic", 2.0),
    ("16:9", "HD (Default)", 16.0 / 9.0),
    ("3:2", "Full Frame", 1.5),
    ("4:3", "Classic", 4.0 / 3.0),
    ("5:4", "Medium Format", 1.25),
    ("1:1", "Square", 1.0),
]


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def aspect_to_wire(r):
    if abs(r - ZERO_ASPECT) < 1e-3:
        return 0.0
    r = clamp(r, 1.0, MAX_ASPECT)
    t = 1.0 - math.log(r) / math.log(MAX_ASPECT)
    return OFF_ZONE + t * (1.0 - OFF_ZONE)


def wire_to_aspect(v):
    if v < OFF_ZONE * 0.5:
        return ZERO_ASPECT
    t = clamp((v - OFF_ZONE) / (1.0 - OFF_ZONE), 0.0, 1.0)
    return math.exp(math.log(MAX_ASPECT) * (1.0 - t))


# ---------------------------------------------------------------------------- control specs
class SliderSpec:
    """A slider. Display units are what you see; 'wire' is what goes over OSC.
    LensFX parameters are 0..1 dials (wire = slider position); camera values are sent as-is."""

    def __init__(self, addr, label, dmin, dmax, default, decimals, suffix="",
                 camera=False, log=False, tip="", scale=None, step=None):
        self.addr, self.label = addr, label
        self.dmin, self.dmax, self.default = dmin, dmax, default
        self.decimals, self.suffix, self.camera, self.log, self.tip = decimals, suffix, camera, log, tip
        self.scale = scale      # optional (to_norm, from_norm) pair for a custom curve
        self.step = step        # spin box step (default: one unit of the last decimal)

    # display <-> slider position (0..1)
    def to_norm(self, d):
        d = clamp(d, self.dmin, self.dmax)
        if self.scale:
            return clamp(self.scale[0](d), 0.0, 1.0)
        if self.log:
            return math.log(d / self.dmin) / math.log(self.dmax / self.dmin)
        return (d - self.dmin) / (self.dmax - self.dmin)

    def from_norm(self, n):
        n = clamp(n, 0.0, 1.0)
        if self.scale:
            return clamp(self.scale[1](n), self.dmin, self.dmax)
        if self.log:
            return self.dmin * (self.dmax / self.dmin) ** n
        return self.dmin + n * (self.dmax - self.dmin)

    # display <-> wire
    def to_wire(self, d):
        return float(clamp(d, self.dmin, self.dmax)) if self.camera else float(self.to_norm(d))

    def from_wire(self, w):
        return clamp(float(w), self.dmin, self.dmax) if self.camera else self.from_norm(float(w))

    @property
    def default_wire(self):
        return self.to_wire(self.default)


class ChoiceSpec:
    """Exclusive buttons on one parameter (each option is a wire value)."""

    def __init__(self, addr, label, options, default, per_row=None, dropdown=False, tip="", live=False):
        self.addr, self.label, self.options, self.default = addr, label, options, default
        self.live = live                # the options come from VRChat while the app runs
        self.tip = tip
        self.per_row = per_row          # wrap the buttons onto rows of this many
        self.dropdown = dropdown        # a compact drop-down list instead of buttons

    @property
    def default_wire(self):
        return self.default


class ToggleSpec:
    def __init__(self, addr, label, tip="", default=0.0):
        self.addr, self.label, self.tip = addr, label, tip
        self.default = float(default)

    @property
    def default_wire(self):
        return self.default


class ShowSpec:
    """An app-only checkbox that shows or hides rows of its group ("rest" = all the others).
    Without `zero` it only changes the view, and is remembered. With `zero` (sliders whose
    starting value means no effect) it's the effect's switch: off sets them to that value and
    remembers what they were, on brings that back, and any other value from elsewhere (in game,
    a preset, sync) turns it on."""

    def __init__(self, key, label, rows, tip="", zero=()):
        self.key, self.label, self.hides, self.tip, self.zero = key, label, rows, tip, zero
        self.addr = "@show/" + key


# Ranges and starting values mirror LensFXInstaller.cs (DrivenProps)
ZOOM = SliderSpec(CAM + "Zoom", "Zoom", 20, 300, 45, 1, camera=True,
                  tip="VRChat camera zoom (20-300, the in-game range). Higher = zoomed in.")
HIDE_ME = ToggleSpec(P + "HideMe", "Hide My Avatar",
                     "Hides your own avatar from the camera while LensFX keeps working. VRChat's own Mask > Local User\n"
                     "switches LensFX off too, because LensFX is part of your avatar.\n"
                     "You don't see yourself either, also not in mirrors, until you untick it;\n"
                     "everyone else still sees you, in their photos too.\n"
                     "Not part of presets. Off again when this app closes or your avatar changes")
HIDE_APP_ADDR = P + "HideApp"               # stays 0 (HideMe below)
EXPOSURE = SliderSpec(CAM + "Exposure", "Exposure", -10, 4, 0, 2, camera=True,
                      tip="VRChat camera exposure (-10 to 4). Applied after LensFX.")
TILT = SliderSpec(P + "BarTilt", "Bar Tilt", -45, 45, 0, 1, "°",
                  tip="Rotates the letterbox bars. With Tilt Wobble on, the largest angle the swing reaches")
BAR_WHITE = ToggleSpec(P + "BarWhite", "White Letterboxing", "White bars instead of black")
WOBBLE = ToggleSpec(P + "BarWobble", "Tilt Wobble",
                    "The bars swing smoothly back and forth between -Bar Tilt and +Bar Tilt on their own,\n"
                    "so photos taken in quick succession each get a different angle. Set Bar Tilt to the\n"
                    "largest angle you want. Runs in the avatar, so it works without this app")
WOBBLE_SPEED = SliderSpec(P + "BarWobbleSpeed", "Wobble Speed", 0.05, 3.2, 0.4, 2, " /s", log=True, step=0.05,
                          tip="Full swings per second (there and back). 0.4 = one every 2.5 seconds")
SIDE_ON = ToggleSpec(P + "BeforeAfter", "Before / After",
                     "Shows the middle of the picture twice, side by side: left with LensFX, right as VRChat\n"
                     "drew it, like Bypass. In the preview, photos and prints. Off for HDR Photo.\n"
                     "Not part of presets, so you can switch presets while it's on")
SIDE_LINE = ToggleSpec(P + "BeforeAfterLine", "Divider Line", "A thin white line between the two halves", default=1.0)
SIDE_LABELS = ToggleSpec(P + "BeforeAfterLabels", "Labels", "\"LensFX Grabpass\" and \"VRC Default\" at the bottom of the two halves",
                         default=1.0)
DISTORTION = SliderSpec(P + "Distortion", "Distortion", -100, 100, 0, 0,
                        tip="-100 strong pincushion, 0 none, + barrel up to a full fisheye at +100.\n"
                            "Barrel keeps the corners in place and magnifies the middle (about 1.5x\n"
                            "at +15, 4x at +50, 16x at +100), so for a fisheye look lower the\n"
                            "camera's Zoom (wider view) to match")
MUSTACHE = SliderSpec(P + "Mustache", "Mustache", -100, 100, 0, 0, tip="Wavy distortion. 0 = none")
CA = SliderSpec(P + "ChromaticAberration", "Chromatic Aberration", 0, 100, 0, 0, tip="Color fringing toward the edges")
BLOOM_ON = ToggleSpec(P + "Bloom", "Bloom", "A soft glow around bright areas. Camera only")
BLOOM_I = SliderSpec(P + "BloomIntensity", "Intensity", 0, 100, 20, 0, tip="Strength of the glow. 0 = none")
BLOOM_T = SliderSpec(P + "BloomThreshold", "Threshold", 0, 100, 42.5, 1, tip="Lower = more of the image glows")
BLOOM_R = SliderSpec(P + "BloomRadius", "Radius", 0, 100, 26.3, 1, tip="Size of the glow")

FLARE_ON = ToggleSpec(P + "Flare", "Anamorphic Flare",
                      "Streaks (or stars) across bright lights, like an anamorphic lens. Camera only")
# The avatar's dial is cubed into brightness (shader FlareGain), so the slider is fine-grained
# at the low end: 1% sits at about a fifth of the way along, 0.1% at a tenth.
FLARE_INTENSITY = SliderSpec(P + "FlareIntensity", "Intensity", 0, 100, 3.5, 2, "%",
                             scale=(lambda d: (d / 100.0) ** (1.0 / 3.0), lambda n: 100.0 * n ** 3),
                             tip="Brightness of the streaks. The slider is finer at the low end:\n"
                                 "1% is about a fifth of the way along, 0.1% about a tenth")
FLARE_THRESHOLD = SliderSpec(P + "FlareThreshold", "Threshold", 25, 400, 400, 0, "%", log=True, step=5,
                             tip="How bright (as % of white) a light must be to streak.\n"
                                 "Lower = more things streak; higher = only the brightest lights")
FLARE_LENGTH = SliderSpec(P + "FlareLength", "Length", 3, 100, 25, 0, "%", log=True, step=1,
                          tip="How far the streak reaches each side of the light, as % of the frame width")
FLARE_ANGLE = SliderSpec(P + "FlareAngle", "Angle", -90, 90, 0, 0, "°",
                         tip="Rotates the streak or star. 0 = horizontal streak (stars: one arm horizontal).\n"
                             "Use 90 for vertical photos if VRChat renders them sideways")
FLARE_SHAPE = ChoiceSpec(P + "FlareShape", "Shape",
                         [("Anamorphic", 0.0), ("4-Point Star", 0.5), ("6-Point Star", 1.0)], 0.0)
FLARE_SHAPE_TIPS = [
    "One streak through each light, like an anamorphic lens",
    "Two crossed lines (4 points), like a cross-screen filter or a 4-blade aperture",
    "Three lines 60° apart (6 points), like a 6-blade aperture or star filter",
]
FLARE_FALLOFF = SliderSpec(P + "FlareFalloff", "Falloff", 0, 100, 50, 0, "%",
                           tip="How quickly streaks fade along their length: 0% = nearly even all the way\n"
                               "out to Length, 50% = normal, 100% = a bright core that fades fast")
FLARE_THICKNESS = SliderSpec(P + "FlareThickness", "Thickness", 0, 100, 100, 0, "%",
                             tip="How wide the streaks are: 0% = thin (as the light makes them),\n"
                                 "100% = 3% of the frame height. Wider streaks are softer.\n"
                                 "Costs an extra pass when above 0%")
FLARE_NEUTRAL = ToggleSpec(P + "FlareNeutral", "Neutral Color (follow the light's color)",
                           "Each streak takes the color of the light that makes it, instead of the\n"
                           "Color and Color Strength below")
FLARE_HUE = SliderSpec(P + "FlareHue", "Color", 0, 360, 216, 0, "°",
                       tip="Hue of the streaks. 216° = classic anamorphic blue")
FLARE_SAT = SliderSpec(P + "FlareSat", "Color Strength", 0, 100, 70, 0, "%",
                       tip="0 = white streaks; 100 = fully the chosen color")
# Must match FlareColorPresets in LensFXInstaller.cs (hue in degrees, strength in %)
FLARE_PRESETS = [("Blue", 216, 70), ("Cyan", 187, 70), ("Purple", 270, 60),
                 ("Amber", 32, 75), ("Red", 0, 70), ("White", 216, 0)]
VIG_AMOUNT = SliderSpec(P + "VignetteAmount", "Amount", -100, 100, 0, 0, tip="-100 darken, 0 none, +100 lighten")
VIG_MID = SliderSpec(P + "VignetteMidpoint", "Midpoint", 0, 100, 50, 0, tip="0 reaches the center, 100 corners only")
VIG_ROUND = SliderSpec(P + "VignetteRoundness", "Roundness", -100, 100, 0, 0, tip="-100 rectangle, 0 frame-shaped, +100 circle")
VIG_FEATHER = SliderSpec(P + "VignetteFeather", "Feather", 0, 100, 50, 0, tip="0 hard edge, 100 very soft")
VIG_HIGH = SliderSpec(P + "VignetteHighlights", "Highlights", 0, 100, 0, 0, tip="Keeps bright spots bright when darkening")
# Background Mask: one depth split (subject closer than Background Distance, background past it)
# that Pop-Out Over Bars (GTA), Background Exposure and Highlight Recovery all use
POP_DIST = SliderSpec(P + "PopDistance", "Background Distance", 0.25, 10.0, 2.0, 2, " m", log=True,
                      tip="Where the background starts: anything farther is background, anything\n"
                          "closer is the subject. Everything in this section works from this split")
POP_FOLLOW = ToggleSpec(P + "PopFollow", "Follow Autofocus",
                        "The background starts behind whatever is in focus, so the mask stays on your subject\n"
                        "at any distance and zoom. Ticking this turns Autofocus on too; with Autofocus off it\n"
                        "follows Focus Distance. Pick the AF point in the Spout Monitor, under Depth of Field\n"
                        "(works with Depth of Field off)")
# Backdrop: a picture instead of the background (the same split). The avatar holds up to 32
# pictures; the dial is the number / 31, as in the installer and the shader
BACKDROP_MAX = 32
BACKDROP_ON = ToggleSpec(P + "Backdrop", "Backdrop",
                         "Replaces everything behind your subject with one of your pictures. It fills the\n"
                         "whole frame, with the letterbox bars drawn over it. Works with Background Mask off\n"
                         "(needs the depth light)")
BACKDROP_IMG = ChoiceSpec(P + "BackdropImage", "Picture", [("Picture 1", 0.0)], 0.0, dropdown=True, live=True,
                          tip="The pictures packed on this avatar. To add some: put them in\n"
                              "Assets/LensFX Backdrops in Unity, run Install again and upload.\n"
                              "A PNG with _FG at the end of its name (beach_FG.png with beach.png)\n"
                              "goes in front of your subject, where it isn't see-through")
BACKDROP_BLUR = ToggleSpec(P + "BackdropBlur", "Blur With Depth of Field",
                           "Off: the picture is always sharp. On: Depth of Field blurs it like something far away")
BACKDROP_NAMES = P + "BackdropName/"        # one unused avatar parameter per picture: "03_Beach_-28night-29"
BACKDROP_FRONTS = P + "BackdropFG/"         # and one per picture with a foreground: "03"


def backdrop_names(addresses):
    """{number: picture name} from the avatar's name parameters (LensFXInstaller's BackdropNameParam:
    -XX is a UTF-8 byte, _ a space)."""
    out = {}
    for a in addresses:
        m = re.fullmatch(r"(\d\d)_(.*)", a[len(BACKDROP_NAMES):]) if a.startswith(BACKDROP_NAMES) else None
        if m and int(m[1]) < BACKDROP_MAX:
            raw = re.sub(rb"-([0-9A-Fa-f]{2})", lambda h: bytes([int(h[1], 16)]),
                         m[2].replace("_", " ").encode("utf-8"))
            out[int(m[1])] = raw.decode("utf-8", "replace") or f"Picture {int(m[1]) + 1}"
    return out


def backdrop_fronts(addresses):
    """The numbers of the pictures that have a foreground."""
    return {int(a[len(BACKDROP_FRONTS):]) for a in addresses if a.startswith(BACKDROP_FRONTS)
            and re.fullmatch(r"[0-9]{2}", a[len(BACKDROP_FRONTS):])}


POP_BEHIND = SliderSpec(P + "PopBehind", "Distance Behind Subject", 0.05, 5.0, 0.5, 2, " m", log=True, step=0.05,
                        tip="How far behind the focused spot the background starts. Too small: parts of the\n"
                            "subject behind that spot count as background")
POP_OVER_BARS = ToggleSpec(P + "PopOut", "Pop-Out Over Bars (GTA)",
                           "The subject (closer than Background Distance) is drawn over the letterbox bars",
                           default=1.0)
BG_EXPOSURE = SliderSpec(P + "BgExposure", "Background Exposure", -4.0, 4.0, 0.0, 1, " EV", step=0.1,
                         tip="Brightens (+) or darkens (-) the background, leaving the subject as it is.\n"
                             "Stops, like camera Exposure.\n"
                             "To darken a too-bright avatar instead: lower Exposure, raise this")
HI_REC = ToggleSpec(P + "BgHiRec", "Highlight Recovery",
                    "Keeps bright background lights at full strength so they turn into clean,\n"
                    "separate bokeh balls (night skylines). Works on the background only")
BG_KEEP_HI = SliderSpec(P + "BgKeepHi", "Keep Highlights", 0, 100, 10, 0, "%",
                        tip="Background Exposure leaves lights brighter than this alone. Higher = dimmer\n"
                            "lights count as lights: the threshold is white at 0%, 6 stops below at 100%.\n"
                            "0% = nothing is kept (Light Spacing and Light Boost too)")
BG_SPACING = SliderSpec(P + "BgSpacing", "Light Spacing", 0, 100, 50, 0, "%",
                        tip="Keeps a light only if it's the brightest around it, so the bokeh balls\n"
                            "don't pile into a wash. 0% = keep every light, 100% = only the brightest\n"
                            "within about 1.6 ball widths. The others fade to the darkened background")
BG_BOOST = SliderSpec(P + "BgBoost", "Light Boost", 1, 32, 1.5, 1, "×", log=True,
                      tip="Multiplies the kept lights (x1 to x32), for solid, coloured bokeh.\n"
                          "Above about x16, bloom and the flare pick them up too")
CITY_ROWS = (BG_KEEP_HI, BG_SPACING, BG_BOOST)       # Highlight Recovery's rows

VIG_STYLE = ChoiceSpec(P + "VignetteStyle", "Style",
                       [("Highlight Priority", 0.0), ("Color Priority", 0.5), ("Paint Overlay", 1.0)], 0.0)
FALSE_COLOR = ChoiceSpec(P + "FalseColor", "False Color",
                         [("Off", 0.0), ("ARRI", 0.5), ("Rainbow", 1.0)], 0.0)
POP_DEPTH = ToggleSpec(P + "PopDepth", "Background Mask",
                       "Splits the picture by distance into subject and background (needs the depth light)")
ZEBRA_HIGH = ToggleSpec(P + "ZebraHigh", "Highlight Zebras", "Stripes on areas at or above the Highlight Level")
ZEBRA_LOW = ToggleSpec(P + "ZebraLow", "Shadow Zebras", "Stripes on areas at or below the Shadow Level")
ZEBRA_HIGH_LEVEL = SliderSpec(P + "ZebraHighLevel", "Highlight Level", 0, 100, 95, 0, "%",
                              tip="Highlight zebras show at or above this signal level (IRE %)")
ZEBRA_LOW_LEVEL = SliderSpec(P + "ZebraLowLevel", "Shadow Level", 0, 100, 5, 0, "%",
                             tip="Shadow zebras show at or below this signal level (IRE %)")
# Color. Temperature works like a camera's white balance setting: 6500 K = unchanged,
# lower = cooler / bluer, higher = warmer. Same curve as the shader (linear in mired per half).
KELVIN_MIN, KELVIN_MID, KELVIN_MAX = 2500.0, 6500.0, 12000.0


def kelvin_to_dial(k):
    m0, m5, m1, m = 1e6 / KELVIN_MIN, 1e6 / KELVIN_MID, 1e6 / KELVIN_MAX, 1e6 / k
    return clamp(0.5 * (m0 - m) / (m0 - m5) if m >= m5 else 0.5 + 0.5 * (m5 - m) / (m5 - m1), 0.0, 1.0)


def dial_to_kelvin(t):
    t = clamp(t, 0.0, 1.0)
    m0, m5, m1 = 1e6 / KELVIN_MIN, 1e6 / KELVIN_MID, 1e6 / KELVIN_MAX
    m = m0 + (m5 - m0) * t * 2.0 if t < 0.5 else m5 + (m1 - m5) * (t * 2.0 - 1.0)
    return 1e6 / m


# ---- White balance picker: the same white-balance math as the shader, solved backwards ----
WB_LUMA = (0.2126, 0.7152, 0.0722)


def planck_xy(T):
    """CIE xy of a black body at T kelvin (Kim et al. fit; same as the shader's PlanckXY)."""
    T = min(max(T, 1667.0), 25000.0)
    t1 = 1e3 / T
    t2, t3 = t1 * t1, t1 * t1 * t1
    if T <= 4000.0:
        x = -0.2661239 * t3 - 0.2343589 * t2 + 0.8776956 * t1 + 0.179910
    else:
        x = -3.0258469 * t3 + 2.1070379 * t2 + 0.2226347 * t1 + 0.240390
    x2, x3 = x * x, x * x * x
    if T <= 2222.0:
        y = -1.1063814 * x3 - 1.34811020 * x2 + 2.18555832 * x - 0.20219683
    elif T <= 4000.0:
        y = -0.9549476 * x3 - 1.37418593 * x2 + 2.09137015 * x - 0.16748867
    else:
        y = 3.0817580 * x3 - 5.87338670 * x2 + 3.75112997 * x - 0.37001483
    return x, y


def white_rgb(x, y):
    """Linear sRGB of the white point at chromaticity x, y (Y = 1)."""
    X, Y, Z = x / y, 1.0, (1.0 - x - y) / y
    return (3.2404542 * X - 1.5371385 * Y - 0.4985314 * Z,
            -0.9692660 * X + 1.8760108 * Y + 0.0415560 * Z,
            0.0556434 * X - 0.2040259 * Y + 1.0572252 * Z)


def wb_gain(kelvin, tint):
    """The per-channel multiplier the shader applies for this Kelvin / Tint (shader units)."""
    w65 = white_rgb(*planck_xy(6500.0))
    src = list(white_rgb(*planck_xy(kelvin)))
    src[1] *= 2.0 ** (0.4 * tint)
    g = [w65[i] / max(src[i], 1e-3) for i in range(3)]
    lum = sum(g[i] * WB_LUMA[i] for i in range(3))
    return [v / lum for v in g]


def srgb_to_linear(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def solve_white_balance(rgb_linear, kelvin_now, tint_now):
    """Kelvin and Tint (shader units) that make this color - seen with the current settings -
    neutral. Returns (kelvin, tint, clamped) or None if the color can't be balanced."""
    g0 = wb_gain(kelvin_now, tint_now)
    w65 = white_rgb(*planck_xy(6500.0))
    target = [w65[i] * rgb_linear[i] / g0[i] for i in range(3)]   # the white it was lit by
    if min(target) <= 0.0:
        return None
    # Kelvin sets red vs blue (tint doesn't touch them); red / blue falls as Kelvin rises
    want = target[0] / target[2]
    lo, hi = 1e6 / KELVIN_MAX, 1e6 / KELVIN_MIN                     # mired; ratio rises with mired

    def rb(mired):
        w = white_rgb(*planck_xy(1e6 / mired))
        return w[0] / w[2]
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if rb(mid) < want:
            lo = mid
        else:
            hi = mid
    kelvin = min(max(1e6 / (0.5 * (lo + hi)), KELVIN_MIN), KELVIN_MAX)
    # Tint sets green against red and blue
    w = white_rgb(*planck_xy(kelvin))
    green_t = target[1] / math.sqrt(target[0] * target[2])
    green_w = w[1] / math.sqrt(w[0] * w[2])
    tint = math.log2(green_t / green_w) / 0.4
    clamped = not KELVIN_MIN + 0.5 < kelvin < KELVIN_MAX - 0.5 or abs(tint) > TINT_MAX
    return kelvin, max(-TINT_MAX, min(TINT_MAX, tint)), clamped


WB_EXTRA_MAX = 6.0      # stops


def solve_wide_balance(light):
    """Kelvin, Tint and, where those run out, extra red and blue (stops) that make this light neutral:
    (kelvin, tint, (red, blue), still not fully). None if a color channel is missing."""
    sol = solve_white_balance(light, KELVIN_MID, 0.0)
    if sol is None:
        return None
    kelvin, tint, clamped = sol
    if not clamped:
        return kelvin, tint, (0.0, 0.0), False
    r, g, b = (v * w for v, w in zip(light, wb_gain(kelvin, tint)))
    want = math.log2(g / r), math.log2(g / b)
    extra = tuple(clamp(v, -WB_EXTRA_MAX, WB_EXTRA_MAX) for v in want)
    return kelvin, tint, extra, extra != want


WB_TEMP = SliderSpec(P + "WBTemp", "Temperature", KELVIN_MIN, KELVIN_MAX, KELVIN_MID, 0, " K",
                     scale=(kelvin_to_dial, dial_to_kelvin), step=50,
                     tip="White balance like a camera setting: 6500 K = unchanged.\n"
                         "Lower (e.g. 3200 K tungsten) = cooler / bluer, higher = warmer.")
TINT_MAX = 3.0          # shader units: 1 = 0.4 stops of green; shown as -300 .. +300
TINT_SCALE_KEY = "_tint_range"   # in saved presets: which Tint range their Tint dial uses
WB_TINT = SliderSpec(P + "WBTint", "Tint", -100 * TINT_MAX, 100 * TINT_MAX, 0, 1, step=1,
                     tip="- green, + magenta. 0 = unchanged. 100 = 0.4 stops")
WB_EXTRA_R = SliderSpec(P + "WBExtraR", "Extra Red", -WB_EXTRA_MAX, WB_EXTRA_MAX, 0, 2, " EV", step=0.1,
                        tip="Red against green, on top of Temperature and Tint, for light so blue or amber\n"
                            "that those run out. 0 = none. Auto WB at Head and Pick Manual WB set it when needed")
WB_EXTRA_B = SliderSpec(P + "WBExtraB", "Extra Blue", -WB_EXTRA_MAX, WB_EXTRA_MAX, 0, 2, " EV", step=0.1,
                        tip="Blue against green, on top of Temperature and Tint, for light so blue or amber\n"
                            "that those run out. 0 = none. Auto WB at Head and Pick Manual WB set it when needed")
WB_SHOW = ShowSpec("wb_extra", "Show Extended White Balance", (WB_EXTRA_R, WB_EXTRA_B),
                   tip="Extra red and blue for very blue or very amber worlds, beyond Temperature and Tint.\n"
                       "Only shows or hides the sliders; opens by itself when they're in use")
SATURATION = SliderSpec(P + "Saturation", "Saturation", -100, 100, 0, 0,
                        tip="Works like Lightroom's: -100 black & white, 0 unchanged, + makes every color\n"
                            "stronger, and very vivid ones lose their shading")
CONTRAST = SliderSpec(P + "Contrast", "Contrast", -100, 100, 0, 0,
                      tip="+ darker shadows / brighter highlights around mid gray, - flatter. 0 = unchanged")
DEHAZE = SliderSpec(P + "Dehaze", "Dehaze", -100, 100, 0, 0,
                    tip="Works like Lightroom's: + removes haze / fog, - adds more where there is some.\n"
                        "0 = unchanged. High values darken gray walls and dark scenes a lot")
DEHAZE_TINT = ToggleSpec(P + "DehazeTint", "Use Lightroom Dehaze Algorithm",
                         "On: just like Lightroom, a light that is cyan, pale blue, pink or warm white\n"
                         "tints the whole picture when it's the brightest thing in view. Off: the picture stays\n"
                         "neutral, whatever comes into view")
VIBRANCE = SliderSpec(P + "Vibrance", "Vibrance", -100, 100, 0, 0,
                      tip="Works like Lightroom's: + boosts muted colors most, vivid ones and reds least,\n"
                          "and - takes the most from muted colors. 0 = unchanged")
HIGHLIGHTS = SliderSpec(P + "Highlights", "Highlights", -100, 100, 0, 0,
                        tip="Like Lightroom: - recovers bright areas, + brightens them. 0 = unchanged.\n"
                            "Local, like Lightroom's: works from each area's surroundings, so\n"
                            "texture keeps its contrast")
SHADOWS = SliderSpec(P + "Shadows", "Shadows", -100, 100, 0, 0,
                     tip="Like Lightroom: + opens up dark areas, - deepens them. 0 = unchanged.\n"
                         "Local, like Lightroom's: works from each area's surroundings, so\n"
                         "texture keeps its contrast")
WHITES = SliderSpec(P + "Whites", "Whites", -100, 100, 0, 0,
                    tip="Like Lightroom: sets the white point. - pulls slightly blown areas back,\n"
                        "+ pushes the brightest parts toward clipping. 0 = unchanged")
BLACKS = SliderSpec(P + "Blacks", "Blacks", -100, 100, 0, 0,
                    tip="Like Lightroom: sets the black point. - crushes the darkest parts to black,\n"
                        "+ lifts black toward gray. 0 = unchanged")
WB_PRESETS = [("Tungsten", 3200), ("Fluorescent", 4000), ("Daylight", 5600),
              ("Neutral", 6500), ("Cloudy", 7500), ("Shade", 9000)]

# Ambient occlusion (camera only). Shares the depth light with the Background Mask.
AO_ON = ToggleSpec(P + "AO", "Ambient Occlusion", "Darkens creases, corners and contact points (needs depth)")
AO_STRENGTH = SliderSpec(P + "AOStrength", "Strength", 0, 100, 50, 0, tip="How dark the occlusion gets")
AO_RADIUS = SliderSpec(P + "AORadius", "Radius", 0.05, 1.25, 0.25, 2, " m", log=True,
                       tip="How far around each point to look for occluders")
AO_HIGHLIGHTS = SliderSpec(P + "AOHighlights", "Highlight Protection", 0, 100, 50, 0, "%",
                           tip="Bright, directly lit areas keep less AO (0% = same everywhere)")
AO_QUALITY = SliderSpec(P + "AOQualityLevel", "Quality", 1, 64, 1, 0, "×", log=True, step=1,
                        tip="How much work every AO method does per pixel: Q× costs about Q times 1×.\n"
                            "1× = normal, 2× ≈ the old High Quality (also smooths over 8x8 pixels).\n"
                            "Stops at 8× unless Extended Quality is on. High values are for photos:\n"
                            "the camera preview's frame rate drops")
AO_QUALITY_EXT = ToggleSpec(P + "AOQualityExt", "Extended Quality (up to 64×)",
                            "Lets Quality go above 8×, up to 64× (about 64 times the work of 1×).\n"
                            "Meant for photos: the camera preview's frame rate drops a lot at high values.\n"
                            "Photos larger than 4K are held to the same total work as 64× at 4K (8K: up to 16×)\n"
                            "so one huge frame can't stall the graphics card")
AO_SMOOTH = SliderSpec(P + "AOSmooth", "Smoothing", 0, 6, 2, 1, " cm", step=0.5,
                       tip="Smooths AO across the flat faces of low-poly meshes by measuring the surface\n"
                           "over this distance (about one face) instead of per face. 0 = per face.\n"
                           "Sharp creases and separate objects aren't blended. Not used by MSVO or SSAO")
# Wire values must match AOMethods in LensFXInstaller.cs (shader index = wire x 6)
AO_METHOD = ChoiceSpec(P + "AOMethod", "Method",
                       [("GTAO", 0.0), ("GTAO Hybrid", 1 / 6), ("RMAO", 2 / 6), ("Cone RMAO", 3 / 6),
                        ("MSVO", 4 / 6), ("Scalable AO", 5 / 6), ("SSAO '07", 1.0)], 0.0, per_row=4)


def ao_uses_thickness(wire):
    """GTAO Hybrid, RMAO and Cone RMAO use Thickness and Color Bounce"""
    return 0.5 / 6 < wire < 3.5 / 6


def ao_uses_normals(wire):
    """MSVO and SSAO don't use surface directions, so Smoothing does nothing for them"""
    return not (abs(wire - 4 / 6) < 0.05 or wire > 5.5 / 6)
AO_METHOD_TIPS = [
    "GTAO (ground-truth AO): horizon-based, accurate and clean. The default",
    "GTAO Hybrid: GTAO's smooth sampling, so small nearby shapes like hair tufts cast broad,\n"
    "soft shadows, with RMAO's Thickness, Color Bounce and stronger mid-range shading. Looks like GTAO",
    "RMAO (ray-marched AO): rays through the depth image. Thin things shade softly (Thickness)\n"
    "and nearby surfaces can bounce color (Color Bounce). A bit noisier; try High Quality",
    "Cone RMAO: RMAO with better-spread steps and soft near-miss hits, so small nearby shapes\n"
    "like hair tufts cast wider shadows instead of tight edges. Keeps RMAO's look; a bit darker",
    "MSVO (multi-scale volumetric obscurance): how much of a sphere around each point is\n"
    "buried, at several sizes at once. Soft and broad, needs no surface directions",
    "Scalable AO (SAO): a spiral of samples weighted by how far above the surface they are.\n"
    "Crisp contact shading",
    "SSAO (classic, Crytek 2007): points in a small sphere, checked against the depth image.\n"
    "The original screen-space AO: broad, soft and a little grainy, depth only",
]
AO_THICKNESS = SliderSpec(P + "AOThickness", "Thickness", 0.05, 1.25, 0.25, 2, " m", log=True,
                          tip="How thick surfaces are assumed to be. Smaller = light passes behind thin\n"
                              "objects (less shading behind railings, arms, hair tufts); larger = everything solid.\n"
                              "GTAO Hybrid, RMAO and Cone RMAO only")
AO_BOUNCE = SliderSpec(P + "AOBounce", "Color Bounce", 0, 100, 30, 0, "%",
                       tip="Light and color bounced from nearby surfaces (a red wall tints the floor\n"
                           "beside it). GTAO Hybrid, RMAO and Cone RMAO only")
# Screen-space reflections (Stage 1). Ranges mirror LensFXInstaller.cs
SSR_ON = ToggleSpec(P + "SSR", "Reflections",
                    "Screen-space reflections: surfaces reflect what's visible in the camera's picture (needs depth)")
SSR_STRENGTH = SliderSpec(P + "SSRStrength", "Strength", 0, 100, 30, 0, "%",
                          tip="How strong the reflections are (they get stronger at grazing angles, like real surfaces)")
SSR_ROUGH = SliderSpec(P + "SSRRoughness", "Roughness", 0, 100, 10, 0, "%",
                       tip="Blurs reflections more the farther the reflected thing is from the surface. 0 = mirror-sharp")
SSR_FLOOR = ToggleSpec(P + "SSRFloorOnly", "Floor Only",
                       "Only surfaces facing up (floors, tables, water) reflect. Off = everything does", default=1.0)
SSR_PROBE = SliderSpec(P + "SSRProbeFill", "Probe Fill", 0, 100, 20, 0, "%",
                       tip="Where a reflection ray finds nothing on screen, use the world's reflection probe instead.\n"
                           "That probe is the one where your avatar stands, so it can look wrong far from it")
SSR_QUALITY = SliderSpec(P + "SSRQuality", "Quality", 16, 64, 32, 0, " steps", log=True, step=1,
                         tip="Steps along each reflection ray: more finds thinner things, costs more")
SSR_DIST_MAX = 75
SSR_DIST_KEY = "_ssr_dist_max"     # in saved presets: which Max Distance range their dial uses
SSR_DIST = SliderSpec(P + "SSRMaxDistance", "Max Distance", 1, SSR_DIST_MAX, 50, 1, " m", log=True,
                      tip="How far a reflection ray goes; reflections fade out towards it")
SSR_STOCH = ToggleSpec(P + "SSRStochastic", "Use Stochastic SSR",
                       "Blurs reflections the way a rough surface does: sharp where things touch it, softer\n"
                       "with distance, streaked at low angles. Random rays, shared between neighbouring\n"
                       "pixels within one frame. Costs more than the classic blur", default=1.0)
# Wire values must match SSRShareChoices in LensFXInstaller.cs
SSR_SHARE = ChoiceSpec(P + "SSRSharedRays", "Shared Rays", [("16", 0.0), ("64", 0.5), ("256", 1.0)], 0.5,
                       tip="Rays each pixel uses, its neighbours' included: more is smoother and slower.\n"
                           "Photos go one step higher by themselves (up to 256; 64 above 4K)")
SSR_VIEW = ToggleSpec(P + "SSRView", "Show Reflections Only",
                      "Camera preview shows just the reflections on black, as strong as they go into the\n"
                      "picture, for tuning. Auto exposure holds still while it's on. Never in photos")
AO_VIEW = ToggleSpec(P + "AOView", "Show AO Only",
                     "Camera preview shows just the occlusion, for tuning.\n"
                     "Orange tint = the older blocky fallback is in use")
# Depth of field (camera only). Shares the depth light with the Background Mask and AO.
# Ranges must match the shader: Focus 0.1-100 m log, Aperture f/0.25-f/32 in stops, Quality 1-16x log
DOF_ON = ToggleSpec(P + "DoF", "Depth of Field",
                    "Real-lens blur with shaped bokeh, worked out from the camera's zoom (field of view),\n"
                    "the Aperture and the focus distance. Needs depth.\n"
                    "Turn the VRChat camera's own Focus OFF, or the picture gets blurred twice")
DOF_AF = ToggleSpec(P + "DoFAF", "Autofocus",
                    "Focus on whatever is under the AF point (the nearest thing in a tiny cross,\n"
                    "so a strand of hair counts). Off: use Focus Distance.\n"
                    "With the Spout Monitor open, Focus Distance follows what autofocus found,\n"
                    "so turning Autofocus off keeps that focus")
DOF_AF_AREA = ToggleSpec(P + "DoFAFArea", "Use Area Autofocus",
                         "Focus on what fills a circle around the AF point, instead of the point itself:\n"
                         "the average distance of the main thing in it. Anything clearly nearer or farther\n"
                         "is ignored. If something separate in front fills about half as much or more, that\n"
                         "wins. Show Focus draws the circle. Ticking this turns Autofocus on too")
DOF_AF_RADIUS = SliderSpec(P + "DoFAFRadius", "Area Radius", 1, 50, 10, 1, "%", log=True, step=1,
                           tip="Radius of the autofocus circle, as a share of the frame's height.\n"
                               "Tick Show Focus to see it on the camera")
DOF_FOCUS = SliderSpec(P + "DoFFocus", "Focus Distance", 0.1, 100.0, 1.5, 2, " m", log=True, step=0.05,
                       tip="Manual focus distance (used while Autofocus is off)")
DOF_APERTURE = SliderSpec(P + "DoFAperture", "Aperture (f/)", 0.25, 32.0, 2.8, 2, log=True, step=0.1,
                          tip="f-number on a full frame camera. Smaller = more blur (f/1.4 very shallow,\n"
                              "f/8 most things sharp). Below f/1 gives a bigger sensor's look: f/0.7 is\n"
                              "about medium format at f/1, f/0.25 about 4x5 film at f/1.\n"
                              "Like a real lens, a wide view (low Zoom value) blurs much less than a\n"
                              "zoomed-in one at the same f-number")
DOF_AFX = SliderSpec(P + "DoFAFX", "AF Point X", 0, 100, 50, 0, "%",
                     tip="Where autofocus looks: 0% = left edge, 100% = right edge.\n"
                         "Or use Pick AF Point in the Spout Monitor")
DOF_AFY = SliderSpec(P + "DoFAFY", "AF Point Y", 0, 100, 50, 0, "%",
                     tip="Where autofocus looks: 0% = top, 100% = bottom")
AE_ON = ToggleSpec(P + "AutoExposure", "Auto Exposure",
                   "Meters every frame before any effect and sets the exposure, so AO, bloom, color and\n"
                   "false color all see the corrected picture. VRChat's own camera Exposure still adds\n"
                   "on top. Camera only")
AE_METER = ChoiceSpec(P + "AEMetering", "Metering",
                      [("Scene", 0.0), ("Subject", 1 / 3), ("Focus Highlights", 2 / 3), ("Depth Matrix", 1.0)],
                      1.0, dropdown=True,
                      tip="Scene: the whole frame, ignoring its darkest 40% and brightest 5%.\n"
                          "Subject: what's near the focus distance goes to middle grey; the sky never counts.\n"
                          "Focus Highlights: the brightest in-focus part lands just below white; nothing off\n"
                          "the focal plane counts. Highlight Limit = the in-focus share allowed to clip.\n"
                          "Depth Matrix: an 8 x 8 grid of zones judged by depth only (subject zones count most,\n"
                          "sky very little), a target that keeps the scene's mood, and clipping pulled back by\n"
                          "Highlight Priority while the subject stays near its target.\n"
                          "All but Scene need depth (they switch the depth light on)")
AE_METER_SUBJ = ChoiceSpec(P + "AEMeterSubject", "Meter Subject",
                           [("Auto", 0.0), ("Follow Focus", 0.25), ("AF Point", 0.5), ("Nearest Subject", 0.75),
                            ("Whole Frame", 1.0)], 0.0, dropdown=True,
                           tip="Depth Matrix: where the subject is.\n"
                               "Auto: Follow Focus with Depth of Field on, else AF Point if the AF point is off the\n"
                               "centre, else Nearest Subject.\n"
                               "Follow Focus: the focus distance (Autofocus's with it on, else Focus Distance).\n"
                               "AF Point: the depth under the AF point (Pick AF Point), even with DoF off.\n"
                               "Nearest Subject: the nearest group of zones of similar depth in the middle.\n"
                               "Whole Frame: no subject; only the sky counts less")
AE_MOOD = SliderSpec(P + "AEMood", "Preserve Scene Brightness", 0, 100, 35, 0, "%",
                     tip="Depth Matrix: how much of the scene's own brightness is kept. 0% = every scene to\n"
                         "middle grey; higher = dark worlds stay dark and bright ones bright")
AE_HIPRI = SliderSpec(P + "AEHiPri", "Highlight Priority", 0, 100, 100, 0, "%",
                      tip="Depth Matrix: with the subject at its target, how much of what then clips is pulled\n"
                          "back. 100% = all clipped highlights (crushed shadows are left), 0% = all crushed\n"
                          "shadows (highlights may clip), 50% = half of each. The subject never moves more\n"
                          "than 2 EV from its target. Small bright spots (lamps, neon) may clip either way")
AE_MAP = ToggleSpec(P + "AEMap", "Show AE Map",
                    "Depth Matrix: overlays the camera preview with the meter's 8 x 8 zones. Green = subject,\n"
                    "amber = the rest, blue = sky; the stronger the colour (and the longer the white bar),\n"
                    "the more that zone counts. Red stripes = the brightest zones, purple = the darkest;\n"
                    "bold while they're moving the exposure (Highlight Priority). Never in photos")
AE_MATRIX_ROWS = (AE_METER_SUBJ, AE_MOOD, AE_HIPRI, AE_MAP)
AE_COMP = SliderSpec(P + "AEComp", "Compensation", -4, 4, 0, 1, " EV", step=0.1,
                     tip="Brighter (+) or darker (-) than the meter's choice")
NOT_IN_PRESETS = (EXPOSURE, AE_COMP, HIDE_ME, SIDE_ON, SIDE_LINE, SIDE_LABELS)
AE_MIN = SliderSpec(P + "AEMin", "Lowest Correction", -8, 0, -6, 1, " EV", step=0.5,
                    tip="The most auto exposure may darken the picture")
AE_MAX = SliderSpec(P + "AEMax", "Highest Correction", 0, 8, 6, 1, " EV", step=0.5,
                    tip="The most auto exposure may brighten the picture (raise it in very dark worlds)")
AE_CLIP = SliderSpec(P + "AEClip", "Highlight Limit", 0.5, 100, 0.5, 1, "%",
                     tip="Never brighter than lets this share of the frame clip to white.\n"
                         "100% = off (exposes for the subject even if the background blows out).\n"
                         "With Focus Highlights: the share of the in-focus part allowed to clip (up to 50%).\n"
                         "Not used by Depth Matrix (it has Highlight Priority)")
HDR_ADDR = P + "HDRPhoto"               # photos packed for a DNG (not saved, not in presets)
PRECAP_SIGN_ADDR = P + "PreCapNote"     # the reminders on the camera preview (not saved)
# Framing guide: Distortion and Mustache while they wait for Left Alt, and how large photos are
GUIDE_ADDRS = (P + "GuideDistortion", P + "GuideMustache", P + "GuidePhoto", P + "GuideDark")      # not saved
AE_LOCK_ADDR = P + "AELock"        # AE Lock, done in game (not saved by the avatar or the app)
AE_SMOOTH = SliderSpec(P + "AESmooth", "Smoothing", 0, 1, 0.2, 2, " s", step=0.05,
                       tip="How long exposure takes to settle on a new reading, 0 to 1 s. 0 = every frame\n"
                           "on its own. Done in game by the avatar; this app isn't needed")
TILT_SHIFT = ToggleSpec(P + "TiltShift", "Tilt-Shift",
                        "Focus Tilt and Shift work only while this is on. Off hides their controls\n"
                        "(their settings are kept for when you turn it back on)")
DOF_TILT = SliderSpec(P + "DoFTilt", "Focus Tilt", 0, 88, 0, 0, "°",
                      tip="Tilt-shift: leans the plane of sharp focus, turning it around the focus point\n"
                          "(the AF point with Autofocus on, else the centre at Focus Distance).\n"
                          "0° = flat, facing the camera. Around 60-80° = the strong miniature look,\n"
                          "or a floor / street sharp from near to far. Show Focus shows the plane")
DOF_TILT_DIR = SliderSpec(P + "DoFTiltDir", "Tilt Direction", 0, 360, 0, 0, "°",
                          tip="Which side of the picture the sharp plane leans away toward:\n"
                              "0° = top farther, 90° = right, 180° = bottom, 270° = left")
SHIFT_V = SliderSpec(P + "ShiftV", "Vertical Shift", -45, 45, 0, 1, "°", step=0.5,
                     tip="Shift (perspective correction): set it to how far the camera is tilted up\n"
                         "(negative = down) and vertical lines come out straight and parallel, like a\n"
                         "level camera with its lens shifted. Match Camera Tilt sets it for you.\n"
                         "Auto Zoom to Hide Edges crops in so no edge shows")
SHIFT_H = SliderSpec(P + "ShiftH", "Horizontal Shift", -45, 45, 0, 1, "°", step=0.5,
                     tip="The same sideways: how far the camera is turned right (negative = left)\n"
                         "from facing a wall square-on, so its horizontal lines come out parallel")
# Wire values must match DofBladeChoices / DofSpecialShapes in LensFXInstaller.cs (index / 11)
DOF_SHAPE = ChoiceSpec(P + "DoFShape", "Bokeh Shape",
                       [("Round", 0.0), ("4 Blades", 1 / 11), ("5 Blades", 2 / 11), ("6 Blades", 3 / 11),
                        ("7 Blades", 4 / 11), ("8 Blades", 5 / 11), ("9 Blades", 6 / 11), ("Heart", 7 / 11),
                        ("Star", 8 / 11), ("Donut (mirror lens)", 9 / 11), ("Paw Print", 10 / 11),
                        ("Fish", 1.0)], 0.0, dropdown=True)
DOF_ROTATION = SliderSpec(P + "DoFBladeRotation", "Shape Rotation", 0, 100, 0, 0, "%",
                          tip="Turns the bokeh shape. Blades: 100% = one blade further round.\n"
                              "Heart, Star, Paw Print, Fish: 100% = a full turn")
DOF_ROUNDNESS = SliderSpec(P + "DoFRoundness", "Blade Roundness", 0, 100, 0, 0, "%",
                           tip="Curves the blades: 0% = straight-sided polygon, 100% = circle")
DOF_CATEYE = SliderSpec(P + "DoFCatEye", "Cat's Eye", 0, 160, 0, 0, "%",
                        tip="Optical vignetting: bokeh toward the corners get clipped into lemon shapes,\n"
                            "like a fast lens wide open. 0% = round everywhere, 160% = thin slivers\n"
                            "in the corners")
DOF_OVAL = SliderSpec(P + "DoFOval", "Oval", 1.0, 2.0, 1.0, 2, "×", step=0.05,
                      tip="Anamorphic bokeh: how much taller than wide. 1× = round")
DOF_EXPLODE = ToggleSpec(P + "DoFExplode", "Explosive Bokeh",
                         "Floral-bloom lens look: bokeh stretch into petals pointing out from the middle\n"
                         "of the frame, longer toward the edges, with sharp, bright tips (round in the\n"
                         "middle). In front of the focus they point inward, like a real lens")
DOF_EXP_STRETCH = SliderSpec(P + "DoFExpStretch", "Stretch", 0, 100, 50, 0, "%",
                             tip="How long the petals get toward the edges (100% = about twice the default)")
DOF_EXP_SHARP = SliderSpec(P + "DoFExpSharp", "Tip Sharpness", 0, 100, 50, 0, "%",
                           tip="How pointed the outer end is. 0% = plain stretched ovals")
DOF_EXP_GLOW = SliderSpec(P + "DoFExpGlow", "Tip Glow", 0, 200, 50, 0, "%",
                          tip="How much brighter the tip is than the round end, for the cone look. 0% = even.\n"
                              "Goes to 200% (the in-game dial's 100%); 50% is the starting look")
DOF_QUALITY = SliderSpec(P + "DoFQuality", "Quality", 1, 64, 1, 0, "×", log=True, step=1,
                         tip="Samples per pixel, at most: 1× = 64, 2× = 104, 16× = 446, 64× = 1176 (small blurs\n"
                             "need fewer, big ones take up to 4 times as many). Higher = cleaner,\n"                             "crisper bokeh edges, slower. Stops at 16× unless Extended Quality is on.\n"
                             "Photos larger than 4K are held to the work of 16× (Extended: 64×) at 4K")
DOF_QUALITY_EXT = ToggleSpec(P + "DoFQualityExt", "Extended Quality (up to 64×)",
                             "Lets bokeh Quality go above 16×, up to 64× (up to 4096 samples per pixel for\n"
                             "big blurs). Meant for photos: the camera preview's frame rate drops a lot.\n"
                             "Photos larger than 4K are held to the same total work as 64× at 4K (8K: up to 16×)\n"
                             "so one huge frame can't stall the graphics card")
DOF_VIEW = ToggleSpec(P + "DoFView", "Show Focus",
                      "Camera preview only: tints what's in focus green and outlines the AF point")

NO_RESET_GROUPS = {"Depth of Field", "Before / After", "Hotkeys"}
# What a group's Reset button leaves as it is: the switches for the effect itself. (Lens Corrections'
# switch isn't an avatar parameter, so Reset never touches it.)
RESET_KEEPS = (HIDE_ME, BLOOM_ON, AE_ON, POP_DEPTH, BACKDROP_ON, BACKDROP_IMG, AO_ON, SSR_ON, FLARE_ON, FALSE_COLOR, ZEBRA_HIGH, ZEBRA_LOW)
RESET_LABELS = {"Screen Space Reflections": "Reset Reflections"}      # default: "Reset <group>"
LENS_SHOW = ShowSpec("lens", "Lens Corrections", "rest", zero=(DISTORTION, MUSTACHE, CA),
                     tip="Off: no distortion or chromatic aberration. On: brings back your last amounts.\n"
                         "With Left Alt ticked in Hotkeys they only apply while you hold it")
VIG_SHOW = ShowSpec("vignette", "Show Advanced Vignette Controls",
                    (VIG_MID, VIG_ROUND, VIG_FEATHER, VIG_HIGH, VIG_STYLE),
                    tip="Shows or hides these controls. They keep working while hidden")
TONE_SHOW = ShowSpec("tone", "Show Basic Tone Controls", (CONTRAST, HIGHLIGHTS, SHADOWS, WHITES, BLACKS),
                     tip="Shows or hides Contrast, Highlights, Shadows, Whites and Blacks.\n"
                         "They keep working while hidden")
HOTKEYS_SHOW = ShowSpec("hotkeys", "Show Hotkeys", "rest",
                        tip="Shows or hides the hotkeys. The ticked ones keep working while hidden")
LENS_ADDRS = tuple(s.addr for s in LENS_SHOW.zero)
# switch -> the rows it shows while on ("rest" = everything else in its group). The Background
# Mask's group: update_mask_rows
COLLAPSE = {
    DOF_ON: "rest",
    WOBBLE: [WOBBLE_SPEED],
    DOF_AF_AREA: [DOF_AF_RADIUS],
    TILT_SHIFT: [DOF_TILT, DOF_TILT_DIR, SHIFT_V, "shift_match", SHIFT_H],
    DOF_EXPLODE: [DOF_EXP_STRETCH, DOF_EXP_SHARP, DOF_EXP_GLOW],
    BLOOM_ON: "rest",
    FLARE_ON: "rest",
    AO_ON: "rest",
    AE_ON: "rest",
    SSR_ON: "rest",
    SSR_STOCH: [SSR_SHARE],
    HI_REC: CITY_ROWS,
    SIDE_ON: "rest",
}


HIDDEN_ROWS = (DOF_AFX, DOF_AFY)       # set by Pick AF Point / Recenter AF instead of sliders


RESCUE_NOTE = ("\nAnother shader in view gets in LensFX's way here. Depth of Field, flare, Reflections and Highlight "
               "Recovery are off until it's out of the picture.")


SIDE_BLOCKED = 1 << 16          # beside the 16 diagnosis bits: the watermark's tag was 14
SIDE_NOTE = ("\nA mirror is in the shot, so Reflections and the Backdrop are off while Before / After is on.")


def ae_diag_parts(v, hist=None):
    """The in-game smoothing diagnosis (16 bits from the watermark) as readable parts. Bits 8-15
    are meter byte 8: 1 the named grab held last frame's reading when LensFX started drawing
    (its carry pass copies it then), 2 a mirror view relayed it (a mirror rendered first, the
    exposure holds), 4 the carried copy
    is intact (what smoothing uses), 8 smoothing asked for, 16 intact and under 1 s old,
    32 / 128 written by the camera preview / a photo capture, 64 the grab is the camera's size.
    hist: (time, carried copy intact, intact at start, relayed by a mirror) per readout."""
    b8 = (v >> 8) & 255
    parts = []
    if b8 == 0:
        parts.append("no start-of-frame check in the stream: avatar on an older package?")
    else:
        if not b8 & 8:
            parts.append("Smoothing is 0 and AE Lock is off")
        parts.append("grab is the camera's size" if b8 & 64 else "grab is a DIFFERENT size from the camera's")
        if b8 & 1:
            parts.append("last reading relayed by a mirror view (holding)" if b8 & 2 else
                         "last reading intact when LensFX started")
        else:
            parts.append("last reading already GONE when LensFX started (another view or something "
                         "else filled the grab first)")
        if b8 & 4:
            if b8 & 32:
                who = "written by the camera preview"
            elif b8 & 128:
                who = "written by a PHOTO capture"
            else:
                who = "writer unknown"
            parts.append(who)
            parts.append("under 1 s old" if b8 & 16 else "OVER 1 s old (starts over)")
        elif b8 & 1:
            parts.append("carried copy DAMAGED")
    if hist:
        n = len(hist)
        pct = lambda k: 100.0 * sum(1 for h in hist if h[k]) / n
        parts.append(f"intact in {pct(1):.0f}% of the last {n} readouts (relayed by a mirror "
                     f"{pct(3):.0f}%)")
    return parts


def left_alt_down():
    """Is Left Alt held right now, whichever window is in front? (Windows; elsewhere no.)
    Asks for that one key's state; nothing is hooked or recorded."""
    if sys.platform != "win32":
        return False
    import ctypes
    return bool(ctypes.windll.user32.GetAsyncKeyState(0xA4) & 0x8000)      # VK_LMENU


# Holds back Tab, as a small process of its own: while its hook is in, Windows asks it about every key
# before the program in front gets it, and this app can be too busy to answer at once. Reads "1" / "0"
# (hold Tab back or not), writes "down" / "up <ms>" for a Tab it held back. Every other key goes straight on,
# nothing is recorded. Ends with the app: its input closes.
TAB_HELPER = r"""
import ctypes, sys, threading
from ctypes import wintypes as w
u, k = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("kernel32")
class Key(ctypes.Structure):
    _fields_ = [("vk", w.DWORD), ("scan", w.DWORD), ("flags", w.DWORD), ("time", w.DWORD), ("extra", ctypes.c_size_t)]
PROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, w.WPARAM, ctypes.POINTER(Key))
u.SetWindowsHookExW.restype = w.HANDLE
u.SetWindowsHookExW.argtypes = [ctypes.c_int, PROC, w.HINSTANCE, w.DWORD]
u.UnhookWindowsHookEx.argtypes = [w.HANDLE]
u.CallNextHookEx.restype = ctypes.c_ssize_t
u.CallNextHookEx.argtypes = [w.HANDLE, ctypes.c_int, w.WPARAM, ctypes.POINTER(Key)]
u.PostThreadMessageW.argtypes = [w.DWORD, w.UINT, w.WPARAM, w.LPARAM]
u.GetMessageW.argtypes = [ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT]
k.GetModuleHandleW.restype = w.HINSTANCE
k.GetModuleHandleW.argtypes = [w.LPCWSTR]
k.GetCurrentThread.restype = w.HANDLE
k.SetThreadPriority.argtypes = [w.HANDLE, ctypes.c_int]
LOOK, QUIT = 0x8000, 0x12
me, want, held, hook, since = k.GetCurrentThreadId(), False, False, None, 0
down = lambda vk: u.GetAsyncKeyState(vk) & 0x8000

def say(text):
    try:
        print(text, flush=True)
    except OSError:
        u.PostThreadMessageW(me, QUIT, 0, 0)

@PROC
def on_key(code, kind, key):
    global held, since
    if code == 0 and key.contents.vk == 9:
        press = kind in (0x100, 0x104)
        if held:                                # its repeats and its release belong to the press held back
            if not press:
                held = False
                say("up %d" % ((key.contents.time - since) & 0xFFFFFFFF))
                u.PostThreadMessageW(me, LOOK, 2, 0)
            return 1
        # a Tab the program already has stays with it (down(9)), and so does Alt / Win + Tab
        if press and want and not (down(9) or key.contents.flags & 0x20 or down(0x12) or down(0x5B) or down(0x5C)):
            held, since = True, key.contents.time
            say("down")
            return 1
    return u.CallNextHookEx(None, code, kind, key)

def listen():
    for line in sys.stdin:
        u.PostThreadMessageW(me, LOOK, int(line), 0)
    u.PostThreadMessageW(me, QUIT, 0, 0)

msg = w.MSG()
u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)      # makes this thread's message queue
k.SetThreadPriority(k.GetCurrentThread(), 2)
threading.Thread(target=listen, daemon=True).start()
while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
    if msg.message == LOOK:
        want = want if msg.wParam == 2 else bool(msg.wParam)
        if (want or held) and not hook:
            hook = u.SetWindowsHookExW(13, on_key, k.GetModuleHandleW(None), 0)      # WH_KEYBOARD_LL
            if not hook:
                say("failed")
        elif hook and not (want or held):
            u.UnhookWindowsHookEx(hook)
            hook = None
if hook:
    u.UnhookWindowsHookEx(hook)
"""


class TabBlocker:
    """Runs TAB_HELPER. set(True) = the program in front doesn't get Tab; .tab = a held back Tab is down.
    .ups = how often one was let go, .length = seconds the last one was held (right even if this app was
    too busy to look meanwhile)."""
    TRIES = 3
    ups, length = 0, 0.0

    def __init__(self):
        self.proc, self.want, self.tab, self.tries = None, False, False, 0

    def set(self, want):
        if want == self.want:
            return
        self.want = want
        if want and (self.proc is None or self.proc.poll() is not None):
            self.start()
        self.tell("1" if want else "0")

    def start(self):
        self.proc = None
        if self.tries >= self.TRIES:
            return                              # it doesn't work here: VRChat gets Tab, the rest works
        self.tries += 1
        try:
            self.proc = subprocess.Popen(
                [sys.executable, "-I", "-S", "-c", TAB_HELPER], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, text=True, bufsize=1,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError:
            return
        threading.Thread(target=self.listen, args=(self.proc,), daemon=True).start()

    def listen(self, proc):
        for line in proc.stdout:
            word, _, ms = line.strip().partition(" ")
            if word == "up":
                self.length = int(ms) / 1000
                self.ups += 1
            self.tab = word == "down"
        self.tab = False

    def tell(self, text):
        if self.proc is not None:
            try:
                self.proc.stdin.write(text + "\n")
                self.proc.stdin.flush()
            except (OSError, ValueError):
                self.proc = None

    def stop(self):
        self.want = False
        if self.proc is not None:
            try:
                self.proc.stdin.close()         # that ends it
            except OSError:
                pass


class ScrollKeys(threading.Thread):
    """Left Ctrl or Left Shift + mouse wheel while VRChat (or this app) is in front: calls
    turned(name, notches), + = wheel up. peeked(view) tells what the held keys show now: "rainbow" with
    Ctrl and Shift together (the wheel then turns exposure), "focus" with Tab (the wheel then does
    nothing), None when they're let go. tapped() = the backtick / tilde key was pressed. flipped() = Tab was
    let go within TAP_S; the focus then shows for LINGER_S, at its new place. Until a press is surely a hold it
    shows nothing: the old place would flicker before a flip. sprinted(on) = Left Shift
    and a direction key are held in VRChat; the wheel keeps turning the zoom meanwhile.
    Windows only. Looks at those keys 100 times a second, and only while Ctrl or Shift is held
    asks Windows for a copy of the mouse's messages (Raw Input).
    Nothing is recorded, and VRChat gets everything as always, except Tab while its camera is open and
    Tab shows the focus: TabBlocker keeps that from it, since it would free the mouse cursor."""
    KEYS = (("exposure", 0xA2), ("zoom", 0xA0))         # VK_LCONTROL, VK_LSHIFT
    MOVES = tuple(map(ord, "WASDQE")) + (0x25, 0x26, 0x27, 0x28)       # and the arrow keys
    GAMES = ("vrchat.exe",)
    TAP_S = LINGER_S = 0.25
    TURN_S = 0.12

    def __init__(self, turned, peeked=lambda view: None, camera=lambda: False, tapped=lambda: None,
                 flipped=lambda: None, sprinted=lambda on: None):
        super().__init__(daemon=True)
        self.sprinted, self.sprinting, self.moved = sprinted, False, 0.0
        self.turned, self.peeked, self.camera, self.tapped, self.flipped = turned, peeked, camera, tapped, flipped
        self.tab_since, self.tab_ups = None, 0  # when the Tab that shows the focus went down / TabBlocker.ups then
        self.blocker = TabBlocker()
        self.on = {name: False for name, _ in self.KEYS}
        self.on.update(rainbow=False, focus=False, backdrop=False, sprint=False)
        self.tick, self.ticked = 0xC0, True     # VK_OEM_3, the backtick on a US keyboard / it was down at the last look
        self.tab, self.view = True, None        # Tab was down at the last look / the view that the held keys are for
        self.shown = None                       # the view peeked() was told: after a tap the focus stays a little
        self.linger = 0.0                       # until then
        self.quit = threading.Event()

    def held(self, user32):
        """What the wheel turns with the keys that are down, or None."""
        if self.view:
            return "exposure" if self.view == "rainbow" else None
        return next((n for n, vk in self.KEYS if self.on[n] and user32.GetAsyncKeyState(vk) & 0x8000), None)

    def look_at_views(self, user32, kernel32):
        """Tab counts from a fresh press until it's let go. Nothing counts with Alt or Win down (Alt + Tab)
        or with another window in front."""
        down = lambda vk: bool(user32.GetAsyncKeyState(vk) & 0x8000)
        tab = self.on["focus"] and (self.blocker.tab or down(0x09))      # VK_TAB; Windows doesn't count one held back
        ups = self.blocker.ups
        view = None
        if tab and (self.view == "focus" or not self.tab):
            view = "focus"
        elif not tab and self.on["rainbow"] and all(down(vk) for _, vk in self.KEYS):
            view = "rainbow"
        if view and (any(down(vk) for vk in (0x12, 0x5B, 0x5C)) or not self.in_front(user32, kernel32)):  # Alt, Win
            view = None
        tap = False
        if tab:
            if view != "focus":
                self.tab_since = None                   # Alt + Tab, another window: neither a hold nor a tap
            elif not self.tab:
                self.tab_since = time.monotonic()
        elif self.on["focus"]:
            missed = not self.tab and ups != self.tab_ups       # pressed and let go between two looks
            if missed or self.tab_since is not None:
                length = self.blocker.length if ups != self.tab_ups else time.monotonic() - self.tab_since
                tap = length < self.TAP_S and self.in_front(user32, kernel32)
        if not tab:
            self.tab_since, self.tab_ups = None, ups
        self.tab = tab
        self.view = view
        if tap:
            self.flipped()
            self.linger = time.monotonic() + self.LINGER_S
        if view is None and time.monotonic() < self.linger:
            view = "focus"
        elif view == "focus" and self.shown != "focus" and time.monotonic() - self.tab_since < self.TAP_S:
            view = None                         # may still be a tap
        if view != self.shown:
            self.shown = view
            self.peeked(view)

    def look_at_tick(self, user32, kernel32):
        """A fresh press of the backtick key. Not with Alt or Win, nor Right Shift: with that one it
        opens VRChat's debug menus."""
        down = lambda vk: bool(user32.GetAsyncKeyState(vk) & 0x8000)
        tick = self.on["backdrop"] and down(self.tick)
        if tick and not self.ticked and not any(down(vk) for vk in (0x12, 0x5B, 0x5C, 0xA1)) and self.in_front(
                user32, kernel32):
            self.tapped()
        self.ticked = tick

    def look_at_sprint(self, user32, kernel32):
        """Left Shift and a direction key, in VRChat only: letters typed in this app don't count."""
        down = lambda vk: bool(user32.GetAsyncKeyState(vk) & 0x8000)
        sprint = (self.on["sprint"] and down(0xA0) and any(down(vk) for vk in self.MOVES)
                  and not any(down(vk) for vk in (0x12, 0x5B, 0x5C)) and self.camera()
                  and self.in_front(user32, kernel32, own=False))
        now = time.monotonic()
        if sprint:
            self.moved = now
        elif self.sprinting and down(0xA0) and self.on["sprint"] and now - self.moved < self.TURN_S:
            return                              # from one direction key to the next
        if sprint != self.sprinting:
            self.sprinting = sprint
            self.sprinted(sprint)

    def in_front(self, user32, kernel32, own=True):
        """Is VRChat (or this app, with own) the window in front?"""
        import ctypes
        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), ctypes.byref(pid))
        if pid.value == os.getpid():
            return own
        proc = kernel32.OpenProcess(0x1000, False, pid.value)      # PROCESS_QUERY_LIMITED_INFORMATION
        if not proc:
            return False
        try:
            size = ctypes.c_ulong(1024)
            name = ctypes.create_unicode_buffer(size.value)
            ok = kernel32.QueryFullProcessImageNameW(proc, 0, name, ctypes.byref(size))
            return bool(ok) and name.value.replace("/", "\\").rsplit("\\", 1)[-1].lower() in self.GAMES
        finally:
            kernel32.CloseHandle(proc)

    def run(self):
        if sys.platform != "win32":
            return
        import ctypes
        from ctypes import wintypes as w

        class Device(ctypes.Structure):
            _fields_ = [("page", w.USHORT), ("usage", w.USHORT), ("flags", w.DWORD), ("target", w.HWND)]
        user32, kernel32 = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")       # own copies: own argument types
        user32.GetForegroundWindow.restype = w.HWND
        user32.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(ctypes.c_ulong)]
        user32.CreateWindowExW.restype = w.HWND
        user32.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [ctypes.c_int] * 4 + [
            w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
        user32.PeekMessageW.argtypes = [ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT, w.UINT]
        user32.DispatchMessageW.argtypes = [ctypes.POINTER(w.MSG)]
        user32.DestroyWindow.argtypes = [w.HWND]
        user32.RegisterRawInputDevices.argtypes = [ctypes.POINTER(Device), w.UINT, w.UINT]
        user32.GetRawInputData.argtypes = [w.LPARAM, w.UINT, w.LPVOID, ctypes.POINTER(w.UINT), w.UINT]
        user32.GetRawInputData.restype = w.UINT
        kernel32.OpenProcess.restype = w.HANDLE
        kernel32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        kernel32.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(ctypes.c_ulong)]
        kernel32.CloseHandle.argtypes = [w.HANDLE]
        window = user32.CreateWindowExW(0, "STATIC", None, 0, 0, 0, 0, 0, w.HWND(-3), None, None, None)   # message-only
        header = 8 + 2 * ctypes.sizeof(ctypes.c_void_p)
        data, msg = ctypes.create_string_buffer(128), w.MSG()

        def listen(on):
            dev = Device(1, 2, 0x100 if on else 1, window if on else None)       # the mouse; INPUTSINK / REMOVE
            return bool(user32.RegisterRawInputDevices(ctypes.byref(dev), 1, ctypes.sizeof(dev)))
        # the key left of 1, whatever the keyboard's language makes of it (scan code 0x29)
        self.tick = user32.MapVirtualKeyW(0x29, 3) or self.tick
        now, rest = None, 0
        while not self.quit.wait(0.01 if any(self.on.values()) else 0.2):
            self.blocker.set(self.on["focus"] and self.camera() and self.in_front(user32, kernel32, own=False))
            self.look_at_views(user32, kernel32)
            self.look_at_tick(user32, kernel32)
            self.look_at_sprint(user32, kernel32)
            key = self.held(user32)
            while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                if msg.message == 0x00FF:                                       # WM_INPUT
                    size = w.UINT(len(data))
                    got = user32.GetRawInputData(msg.lParam, 0x10000003, data, ctypes.byref(size), header)
                    if got != 0xFFFFFFFF and got >= header + 8 and now is not None:
                        flags, delta = struct.unpack_from("<Hh", data, header + 4)
                        if flags & 0x0400:                                      # the wheel; 120 = a notch
                            rest += delta
                user32.DispatchMessageW(ctypes.byref(msg))
            notches = int(rest / 120)
            if notches and now is not None:
                rest -= 120 * notches
                if self.in_front(user32, kernel32):
                    self.turned(now, notches)
            if key != now:                  # only now, so a notch just before letting go still counts
                if key is None or now is None:
                    listen(key is not None)
                now, rest = key, 0
        if now is not None:
            listen(False)
        self.blocker.stop()
        user32.DestroyWindow(window)

    def stop(self):
        self.quit.set()


def grid_rows_visible(grid, row_set, on):
    """Show or hide every widget in those rows of a grid (hidden rows take no space)."""
    for i in range(grid.count()):
        if grid.getItemPosition(i)[0] in row_set:
            w = grid.itemAt(i).widget()
            if w is not None:
                w.setVisible(bool(on))   # groups without a "Reset <group>" button
ASPECT_ADDR = P + "Aspect"
CAM_EXPOSURE_ADDR = P + "CamExposure"     # LensFX metering's copy of the camera Exposure


def exposure_to_match_wire(e):
    """Camera Exposure (-10..4 stops) -> LensFX 'Exposure Match' dial (0..1)."""
    return clamp((float(e) + 10.0) / 14.0, 0.0, 1.0)


# ---------------------------------------------------------------------------- widgets
class SliderRow(QtCore.QObject):
    changed = QtCore.Signal(str, float, bool)   # addr, wire, final (False while dragging)
    shown = QtCore.Signal(float)                # the displayed value, however it got there

    def __init__(self, spec, grid, row, parent=None):
        super().__init__(parent)
        self.spec = spec
        label = QtWidgets.QLabel(spec.label)
        label.setToolTip(spec.tip)
        self.label = label
        self.slider = QtWidgets.QSlider(Qt.Horizontal)
        self.slider.setRange(0, 1000)
        self.slider.setToolTip(spec.tip)
        self.slider.setMinimumWidth(180)
        self.box = QtWidgets.QDoubleSpinBox()
        self.box.setRange(spec.dmin, spec.dmax)
        self.box.setDecimals(spec.decimals)
        self.box.setSingleStep(10 ** -spec.decimals if spec.decimals else 1)
        if spec.log:
            self.box.setSingleStep(0.05)
        if spec.step:
            self.box.setSingleStep(spec.step)
        self.box.setSuffix(spec.suffix)
        self.box.setKeyboardTracking(False)          # send on Enter / arrows, not every keystroke
        self.box.setMinimumWidth(80)
        reset = QtWidgets.QToolButton()
        reset.setText("↺")
        reset.setToolTip(f"Reset to {spec.default:g}{spec.suffix}")
        reset.clicked.connect(self.reset)
        self.reset_btn = reset

        grid.addWidget(label, row, 0)
        grid.addWidget(self.slider, row, 1)
        grid.addWidget(self.box, row, 2)
        grid.addWidget(reset, row, 3)

        self.slider.valueChanged.connect(self._from_slider)
        self.slider.sliderReleased.connect(self._released)
        self.box.valueChanged.connect(self._from_box)
        self.set_display(spec.default)

    def _from_slider(self, pos):
        d = self.spec.from_norm(pos / 1000.0)
        self.box.blockSignals(True)
        self.box.setValue(d)
        self.box.blockSignals(False)
        self.shown.emit(self.box.value())
        self.changed.emit(self.spec.addr, self.spec.to_wire(self.box.value()), not self.slider.isSliderDown())

    def _released(self):
        self.changed.emit(self.spec.addr, self.spec.to_wire(self.box.value()), True)

    def _from_box(self, d):
        self.slider.blockSignals(True)
        self.slider.setValue(round(self.spec.to_norm(d) * 1000))
        self.slider.blockSignals(False)
        self.shown.emit(d)
        self.changed.emit(self.spec.addr, self.spec.to_wire(d), True)

    def set_display(self, d):
        for w in (self.slider, self.box):
            w.blockSignals(True)
        self.box.setValue(d)
        self.slider.setValue(round(self.spec.to_norm(d) * 1000))
        for w in (self.slider, self.box):
            w.blockSignals(False)
        self.shown.emit(self.box.value())

    def set_wire(self, w):
        self.set_display(self.spec.from_wire(w))

    def wire(self):
        return self.spec.to_wire(self.box.value())

    def reset(self):
        self.set_display(self.spec.default)
        self.changed.emit(self.spec.addr, self.spec.default_wire, True)

    def set_enabled(self, on):
        for w in (self.label, self.slider, self.box, self.reset_btn):
            w.setEnabled(on)

    def set_limit(self, dmax):
        """Cap the slider at dmax (display units). If the value was above it, bring it down and send it."""
        over = self.box.value() > dmax + 1e-9
        for w in (self.slider, self.box):
            w.blockSignals(True)
        self.box.setMaximum(dmax)
        self.slider.setMaximum(round(self.spec.to_norm(dmax) * 1000))
        for w in (self.slider, self.box):
            w.blockSignals(False)
        if over:
            self.set_display(dmax)
            self.changed.emit(self.spec.addr, self.spec.to_wire(dmax), True)


class ChoiceRow(QtCore.QObject):
    changed = QtCore.Signal(str, float, bool)
    shown = QtCore.Signal(float)                # the value now selected, however it got there

    def __init__(self, spec, grid, row, parent=None):
        super().__init__(parent)
        self.spec = spec
        lab = QtWidgets.QLabel(spec.label)
        lab.setToolTip(spec.tip)
        grid.addWidget(lab, row, 0)
        self.label = lab
        self.combo = None
        self.buttons = []
        self.raw = spec.default                 # live options: the value, also while its option isn't known
        if spec.dropdown:
            self.combo = QtWidgets.QComboBox()
            self.combo.setToolTip(spec.tip)
            for text, _value in spec.options:
                self.combo.addItem(text)
            self.combo.setMaxVisibleItems(len(spec.options))
            grid.addWidget(self.combo, row, 1, 1, 3)
            self.combo.activated.connect(self._clicked)     # user picks only, not set_wire
            self.set_wire(spec.default)
            return
        box = QtWidgets.QWidget()
        if spec.per_row:
            lay = QtWidgets.QGridLayout(box)
            lay.setHorizontalSpacing(4)
            lay.setVerticalSpacing(4)
            for c in range(spec.per_row):
                lay.setColumnStretch(c, 1)
        else:
            lay = QtWidgets.QHBoxLayout(box)
            lay.setSpacing(4)
        lay.setContentsMargins(0, 0, 0, 0)
        self.group = QtWidgets.QButtonGroup(self)
        self.group.setExclusive(True)
        for i, (text, value) in enumerate(spec.options):
            b = QtWidgets.QPushButton(text)
            b.setCheckable(True)
            self.group.addButton(b, i)
            if spec.per_row:
                lay.addWidget(b, i // spec.per_row, i % spec.per_row)
            else:
                lay.addWidget(b)
            self.buttons.append(b)
        grid.addWidget(box, row, 1, 1, 3)
        self.group.idClicked.connect(self._clicked)
        self.set_wire(spec.default)

    def set_options(self, options):
        """New options (live rows), keeping the value."""
        self.spec.options = list(options)
        self.combo.blockSignals(True)
        self.combo.clear()
        self.combo.addItems([text for text, _value in options])
        self.combo.setMaxVisibleItems(min(len(options), 20))
        self.combo.blockSignals(False)
        self.set_wire(self.raw)

    def _clicked(self, i):
        self.raw = float(self.spec.options[i][1])
        self.changed.emit(self.spec.addr, float(self.spec.options[i][1]), True)
        self.shown.emit(float(self.spec.options[i][1]))

    def set_wire(self, w):
        self.raw = float(w)
        i = min(range(len(self.spec.options)), key=lambda k: abs(self.spec.options[k][1] - float(w)))
        target = self.combo if self.combo is not None else self.buttons[i]
        target.blockSignals(True)
        if self.combo is not None:
            self.combo.setCurrentIndex(i)
        else:
            self.buttons[i].setChecked(True)
        target.blockSignals(False)
        self.shown.emit(float(self.spec.options[i][1]))

    def wire(self):
        if self.spec.live:
            return self.raw
        i = self.combo.currentIndex() if self.combo is not None else self.group.checkedId()
        return float(self.spec.options[max(i, 0)][1])

    def reset(self):
        self.set_wire(self.spec.default)
        self.changed.emit(self.spec.addr, float(self.spec.default), True)


class ToggleRow(QtCore.QObject):
    changed = QtCore.Signal(str, float, bool)
    shown = QtCore.Signal(bool)                 # the state now shown, however it got there

    def __init__(self, spec, grid, row, parent=None):
        super().__init__(parent)
        self.spec = spec
        self.check = QtWidgets.QCheckBox(spec.label)
        self.check.setToolTip(spec.tip)
        grid.addWidget(self.check, row, 0, 1, 4)
        self.check.setChecked(spec.default > 0.5)
        self.check.toggled.connect(lambda on: self.changed.emit(spec.addr, 1.0 if on else 0.0, True))
        self.check.toggled.connect(self.shown.emit)

    kept = None                                 # your own setting while hold() shows the box as off

    def hold(self, why):
        """Gray the box out as off and say why; your setting stays. "" lets go again."""
        self.check.setText(f"{self.spec.label}   {why}" if why else self.spec.label)
        if bool(why) == (self.kept is not None):
            return
        on, self.kept = self.wire() > 0.5, None
        self.check.blockSignals(True)
        self.check.setChecked(on and not why)
        self.check.blockSignals(False)
        self.check.setEnabled(not why)
        if why:
            self.kept = on

    def set_wire(self, w):
        if self.kept is not None:
            self.kept = float(w) > 0.5
        else:
            self.check.blockSignals(True)
            self.check.setChecked(float(w) > 0.5)
            self.check.blockSignals(False)
        self.shown.emit(self.wire() > 0.5)

    def wire(self):
        return 1.0 if (self.check.isChecked() if self.kept is None else self.kept) else 0.0

    def reset(self):
        self.set_wire(self.spec.default)
        self.changed.emit(self.spec.addr, self.spec.default, True)

    def add_side_button(self, grid, row, text, tip, slot, extra=None):
        """Put a small button on the checkbox's own line, just right of it (then extra, if given)."""
        grid.removeWidget(self.check)
        box = QtWidgets.QWidget()
        lay = QtWidgets.QHBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        lay.addWidget(self.check)
        btn = QtWidgets.QPushButton(text)
        btn.setToolTip(tip)
        btn.setAutoDefault(False)
        btn.clicked.connect(slot)
        lay.addWidget(btn)
        if extra is not None:
            lay.addWidget(extra)
        lay.addStretch(1)
        grid.addWidget(box, row, 0, 1, 4)
        self.side_btn = btn
        return btn


class AspectRow(QtCore.QObject):
    changed = QtCore.Signal(str, float, bool)

    def __init__(self, grid, row, parent=None):
        super().__init__(parent)
        self.addr = ASPECT_ADDR
        grid.addWidget(QtWidgets.QLabel("Aspect Ratio"), row, 0, Qt.AlignTop)
        box = QtWidgets.QWidget()
        lay = QtWidgets.QGridLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.group = QtWidgets.QButtonGroup(self)
        self.group.setExclusive(False)       # so "custom" values can show no preset selected
        self.buttons = []
        for i, (ratio_txt, name, _) in enumerate(ASPECT_PRESETS):
            b = QtWidgets.QPushButton(f"{ratio_txt}\n{name}")
            b.setCheckable(True)
            b.setMinimumHeight(40)
            self.group.addButton(b, i)
            lay.addWidget(b, i // 4, i % 4)
            self.buttons.append(b)
        custom = QtWidgets.QHBoxLayout()
        custom.addWidget(QtWidgets.QLabel("Custom ratio"))
        self.spin = QtWidgets.QDoubleSpinBox()
        self.spin.setRange(1.0, MAX_ASPECT)
        self.spin.setDecimals(3)
        self.spin.setSingleStep(0.01)
        self.spin.setSuffix(" : 1")
        self.spin.setKeyboardTracking(False)
        self.spin.setToolTip("Any ratio from 1:1 to 32:9 (3.556:1). Press Enter to apply.")
        custom.addWidget(self.spin)
        self.why = QtWidgets.QLabel()
        self.why.setEnabled(False)
        custom.addSpacing(8)
        custom.addWidget(self.why)
        custom.addStretch(1)
        lay.addLayout(custom, 2, 0, 1, 4)
        grid.addWidget(box, row, 1, 1, 3)
        self.group.idClicked.connect(self._preset)
        self.spin.valueChanged.connect(self._custom)
        self.set_wire(0.0)

    def _preset(self, i):
        r = ASPECT_PRESETS[i][2]
        self.set_wire(aspect_to_wire(r))
        self.changed.emit(self.addr, aspect_to_wire(r), True)

    def _custom(self, r):
        w = aspect_to_wire(r)
        self._highlight(r)
        self.changed.emit(self.addr, w, True)

    def _highlight(self, r):
        for i, b in enumerate(self.buttons):
            b.blockSignals(True)
            b.setChecked(abs(ASPECT_PRESETS[i][2] - r) < 0.005)
            b.blockSignals(False)

    kept = None                              # your own ratio (as sent) while hold() shows 16:9

    def hold(self, why):
        """Gray everything out at 16:9 and say why; your ratio stays. "" lets go again."""
        self.why.setText(why)
        if bool(why) == (self.kept is not None):
            return
        own, self.kept = self.wire(), None
        self.set_wire(0.0 if why else own)
        for w in (*self.buttons, self.spin):
            w.setEnabled(not why)
        if why:
            self.kept = own

    def set_wire(self, w):
        if self.kept is not None:
            self.kept = float(w)
            return
        r = wire_to_aspect(float(w))
        self.spin.blockSignals(True)
        self.spin.setValue(r)
        self.spin.blockSignals(False)
        self._highlight(r)

    def wire(self):
        return aspect_to_wire(self.spin.value()) if self.kept is None else self.kept

    def reset(self):
        self.set_wire(0.0)
        self.changed.emit(self.addr, 0.0, True)


# ---------------------------------------------------------------------------- OSC plumbing
# ---------------------------------------------------------------------------- IRE scale
def arri_false_color(pct):
    """Display color (r, g, b) LensFX's ARRI false color gives a signal level in %."""
    if pct < 2.5:
        return (174, 0, 221)        # purple: black clip
    if pct < 4.0:
        return (0, 0, 221)          # blue: just above black clip
    if 38.0 <= pct < 42.0:
        return (0, 223, 0)          # green: 18% gray
    if 52.0 <= pct < 56.0:
        return (255, 204, 255)      # pink: about +1 stop, skin
    if 97.0 <= pct < 99.0:
        return (221, 221, 0)        # yellow: just below white clip
    if pct >= 99.0:
        return (228, 0, 0)          # red: white clip
    g = round(clamp(pct / 100.0, 0.0, 1.0) * 255)
    return (g, g, g)                # everything else: grayscale


def rainbow_false_color(pct):
    """Same as the shader: hue 0.8 (violet) at 0% to 0 (red) at 100%, white above 100%."""
    if pct > 100.0:
        return (255, 255, 255)
    h = 0.8 * (1.0 - clamp(pct / 100.0, 0.0, 1.0))
    k = [clamp(abs(((h + o) % 1.0) * 6.0 - 3.0) - 1.0, 0.0, 1.0) for o in (0.0, 2.0 / 3.0, 1.0 / 3.0)]
    return tuple(round(c * 255) for c in k)


class IreScale(QtWidgets.QWidget):
    """Horizontal 0-100 IRE reference strip for the false color mode that's on."""
    ARRI_TIP = ("ARRI false color (signal %):\n"
                "  purple  0-2.5    Black Clip\n"
                "  blue    2.5-4    Near Black\n"
                "  green   38-42    Middle Gray\n"
                "  pink    52-56    about +1 stop (skin)\n"
                "  yellow  97-99    Near White\n"
                "  red     99-100   White Clip\n"
                "  everything else in grayscale")
    RAINBOW_TIP = "Rainbow false color: 0% violet ... 100% red, over 100% white"
    OFF_TIP = "False color is off. Plain 0-100 IRE grayscale for reference."

    def __init__(self, parent=None):
        super().__init__(parent)
        self.mode = 0                      # 0 off, 1 ARRI, 2 Rainbow
        self.setMinimumHeight(38)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)

    def set_mode(self, mode):
        self.mode = mode
        self.setToolTip(self.ARRI_TIP if mode == 1 else self.RAINBOW_TIP if mode == 2 else self.OFF_TIP)
        self.update()

    def paintEvent(self, _event):
        p = QtGui.QPainter(self)
        fm = p.fontMetrics()
        over = 44                                   # ">100" block, kept in every mode so nothing moves
        left, right = 6, self.width() - 6 - over
        top, bar_h = 2, 16
        span = max(1, right - left)
        for x in range(span):
            pct = (x + 0.5) / span * 100.0
            if self.mode == 1:
                r, g, b = arri_false_color(pct)
            elif self.mode == 2:
                r, g, b = rainbow_false_color(pct)
            else:
                r = g = b = round(pct / 100.0 * 255)
            p.setPen(QtGui.QColor(r, g, b))
            p.drawLine(left + x, top, left + x, top + bar_h - 1)
        over_color = arri_false_color(101) if self.mode == 1 else (255, 255, 255)
        p.fillRect(right + 14, top, over - 14, bar_h, QtGui.QColor(*over_color))
        p.setPen(QtGui.QColor(110, 110, 110))
        p.drawRect(left - 1, top - 1, span + 1, bar_h + 1)
        p.setPen(QtGui.QColor(170, 170, 170))
        for v in range(0, 101, 10):
            x = left + round(v / 100.0 * span)
            p.drawLine(x, top + bar_h + 1, x, top + bar_h + 4)
            text = str(v)
            tx = clamp(x - fm.horizontalAdvance(text) // 2, 0, self.width() - fm.horizontalAdvance(text))
            p.drawText(tx, top + bar_h + 5 + fm.ascent(), text)
        text = ">100"
        p.drawText(right + 14 + (over - 14 - fm.horizontalAdvance(text)) // 2,
                   top + bar_h + 5 + fm.ascent(), text)
        p.end()


# ---------------------------------------------------------------------------- Spout monitor
def spout_available():
    return has_library("SpoutGL")


def install_spoutgl(parent):
    """Offer to pip install SpoutGL into this Python. Returns True once it can be imported."""
    if sys.platform != "win32":
        QtWidgets.QMessageBox.information(parent, "Spout Monitor", "Spout only works on Windows.")
        return False
    if QtWidgets.QMessageBox.question(
            parent, "Spout Monitor",
            "The Spout monitor needs the SpoutGL Python package, which isn't installed.\n\n"
            "Install it now? (small download)") != QtWidgets.QMessageBox.Yes:
        return False
    QtWidgets.QApplication.setOverrideCursor(Qt.WaitCursor)
    try:
        result = subprocess.run(pip_command("SpoutGL"),
                                creationflags=subprocess.CREATE_NO_WINDOW,
                                capture_output=True, text=True)
        ok = result.returncode == 0
        log = (result.stdout or "") + (result.stderr or "")
    except OSError as e:
        ok, log = False, str(e)
    finally:
        QtWidgets.QApplication.restoreOverrideCursor()
    if ok:
        import site
        importlib.invalidate_caches()
        user_site = site.getusersitepackages()
        if user_site not in sys.path:
            sys.path.append(user_site)
        if spout_available():
            return True
    QtWidgets.QMessageBox.warning(
        parent, "Spout Monitor",
        "Couldn't install SpoutGL. Open a terminal and run:\n\n"
        f"    {console_python()} -m pip install SpoutGL\n\n" + log[-800:])
    return False


def free_memory():
    """Free physical memory in bytes (2 GB if it can't be read)."""
    try:
        if os.name == "nt":
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                    (n, ctypes.c_ulonglong) for n in ("total", "avail", "total_page", "avail_page",
                                                      "total_virtual", "avail_virtual", "extended")]
            st = Status()
            st.length = ctypes.sizeof(st)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                return int(st.avail)
        else:
            return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (AttributeError, OSError, ValueError):
        pass
    return 2 << 30


PHOTO_STAMP = re.compile(r"(\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2})(?:\.(\d{1,3}))?")


def photo_moment(name, made):
    """When a VRChat photo was taken. VRChat puts the date and time in the file's name; the file
    itself (made = its creation time) only appears once the picture has been packed and written."""
    found = PHOTO_STAMP.search(name)
    if not found:
        return made
    try:
        t = time.mktime(time.strptime(found.group(1), "%Y-%m-%d_%H-%M-%S"))
    except (ValueError, OverflowError):
        return made
    if found.group(2):
        t += float("0." + found.group(2))
    else:                                       # whole seconds only: as close as that allows
        t = min(max(made, t), t + 0.999)
    return t if -0.1 <= made - t <= 120.0 else made


def with_size(stem, w, h):
    """A VRChat photo's name with the size in it replaced: the stream's frames are often smaller
    than the photo (added at the end if the name has none)."""
    named, n = re.subn(r"_\d{2,5}x\d{2,5}(?=_|$)", f"_{w}x{h}", stem, count=1)
    return named if n else f"{stem}_{w}x{h}"


class PreCapture(threading.Thread):
    """Keeps the last moment of Spout frames in memory. When VRChat saves a photo, the frames
    from just before it are written as PNGs. VRChat sends nothing when you press its shutter, so
    this watches its photo folder and reads the moment from the new file's name; the frames are
    kept a few seconds longer than asked, because that file arrives late."""
    MAX_BYTES = 4 << 30                 # most memory the frames may take
    MIN_LATE, MAX_LATE = 3.0, 10.0      # seconds allowed for VRChat to write its photo

    def __init__(self, folder, report):
        super().__init__(daemon=True)
        self.folder = folder            # callable: where the photos go
        self.report = report            # callable(text), from any thread
        self.lock = threading.Lock()
        self.on = False
        self.seconds, self.fps, self.late = 1.0, 10.0, self.MIN_LATE
        self.ring = collections.deque()         # (time, pixels, rotation), oldest first
        self.spare = []                         # buffers of dropped frames, used again
        self.pending = 0                        # bytes waiting to be written
        self.due = self.step = 0.0
        self.budget, self.budget_t = 0, 0.0
        self.armed_t = self.last_shot = 0.0
        self.quiet_until = 0.0                  # no frames before this: the sign is in the picture
        self.view_until = 0.0                # the same for what held keys show
        self.quit = threading.Event()
        self.writer = concurrent.futures.ThreadPoolExecutor(1, "precapture")

    def set_on(self, on):
        with self.lock:
            if on and not self.on:
                self.armed_t = time.time()
            self.on = on
            if not on:
                self.ring.clear()
                self.spare.clear()

    def stop(self):
        """Frees the frames. Photos already being written are still finished."""
        self.set_on(False)
        self.quit.set()
        self.writer.shutdown(wait=False)

    def held(self):
        """(frames, bytes, frames a second) in memory now."""
        with self.lock:
            used = sum(f[1].nbytes for f in self.ring)
            return len(self.ring), used, (1.0 / self.step if self.step else self.fps)

    # ---- frames in (receiver thread)
    def wants(self, now):
        """Is it time for the next frame?"""
        return self.on and now >= max(self.due, self.quiet_until, self.view_until)

    def add(self, buf, w, h, rotation, taken, now=None, turn=False):
        """taken: when the picture was read. now: the clock the frame rate goes by. turn: the
        rows come bottom first."""
        now = taken if now is None else now
        if not self.on or taken < max(self.quiet_until, self.view_until):
            return
        with self.lock:
            size, keep = w * h * 4, self.seconds + self.late
            while self.ring and self.ring[0][0] < now - keep:
                self.spare.append(self.ring.popleft()[1])
            if now - self.budget_t > 2.0:       # leave at least half of the free memory alone
                self.budget_t = now
                self.budget = min(self.MAX_BYTES, sum(f[1].nbytes for f in self.ring) + free_memory() // 2)
            room = max(self.budget - self.pending, size)
            self.step = max(1.0 / self.fps, keep * size / room)      # too big to fit: fewer a second
            if now < self.due:
                return
            self.due = max(self.due + self.step, now)
            while self.ring and sum(f[1].nbytes for f in self.ring) + size > room:
                self.spare.append(self.ring.popleft()[1])
            self.spare = [s for s in self.spare if s.shape == (h, w, 4)][:2]
            pixels = self.spare.pop() if self.spare else np.empty((h, w, 4), np.uint8)
            rows = np.frombuffer(buf, np.uint8, size).reshape(h, w, 4)
            np.copyto(pixels, rows[::-1] if turn else rows)
            self.ring.append((taken, pixels, rotation))

    # ---- photos (this thread)
    def run(self):
        folder, folder_t, stamp, scan_t, seen, was_on = None, 0.0, None, 0.0, set(), False
        while not self.quit.wait(0.1):
            if not self.on:
                was_on = False
                continue
            now = time.time()
            if folder is None or now - folder_t > 3.0 or not was_on:     # a new month, a changed config
                folder_t = now
                current = vrchat_photo_folder()
                if current != folder:
                    folder, stamp, seen = current, None, set()
            was_on = True
            try:
                changed = os.stat(folder).st_mtime_ns
                if changed == stamp and now - scan_t < 1.0:
                    continue
                stamp, scan_t = changed, now
                fresh = []
                with os.scandir(folder) as entries:
                    for e in entries:
                        if e.name in seen or not is_vrchat_photo(e.name):
                            continue
                        moment = photo_moment(e.name, e.stat().st_ctime)
                        seen.add(e.name)
                        if moment >= self.armed_t:
                            fresh.append((moment, e.name))
            except OSError:                     # not there yet (first photo of the month), or busy
                continue
            for moment, name in sorted(fresh):
                self.shot(moment, name)

    def shot(self, moment, name):
        """A new VRChat photo: hand the frames from just before it to the writer."""
        again = abs(moment - self.last_shot) < 1.0      # Multi Layer saves several files per photo
        with self.lock:
            taken = []
            while self.ring and self.ring[0][0] <= moment:
                f = self.ring.popleft()
                if f[0] >= moment - self.seconds - 0.01:
                    taken.append(f)
            self.pending += sum(f[1].nbytes for f in taken)
            wait = time.time() - moment                 # slow photos (8K): keep frames longer from now on
            held = self.late
            self.late = min(max(self.late, wait * 1.5 + 0.5), self.MAX_LATE)
        self.last_shot = moment
        if taken:
            try:
                self.writer.submit(self.write, taken, moment, os.path.splitext(name)[0])
            except RuntimeError:                        # the window was closed this very moment
                pass
        elif not again:
            why = (f"VRChat took {wait:.0f} s to save it; frames are kept longer from now on"
                   if wait > held else "was the Spout picture running?")
            self.report(f"Pre-Capture: no frames from before {name} ({why})")

    def write(self, frames, moment, stem):
        saved, failed, before = 0, 0, None
        folder = None
        while frames:
            t, pixels, rotation = frames.pop(0)
            try:
                if before is not None and np.array_equal(before, pixels):
                    continue                            # VRChat sent no new picture in between
                before = pixels
                h, w = pixels.shape[:2]
                img = QtGui.QImage(pixels.data, w, h, w * 4, QtGui.QImage.Format_RGBX8888)
                if rotation:
                    img = img.transformed(QtGui.QTransform().rotate(rotation))
                name = with_size(stem, img.width(), img.height())
                if folder is None:
                    folder = os.path.join(self.folder(), "Pre-Capture", name)
                os.makedirs(folder, exist_ok=True)
                path = os.path.join(folder, f"{name}_pre{saved + failed + 1:02d}_-{moment - t:.2f}s.png")
                if img.save(path, "PNG", 85):           # lossless; 85 = Qt's quick packing
                    saved += 1
                else:
                    failed += 1
            except OSError:
                failed += 1
            finally:
                with self.lock:
                    self.pending -= pixels.nbytes
        text = f"Pre-Capture: saved {saved} frame{'' if saved == 1 else 's'} from before {stem}"
        self.report(text + (f" ({failed} couldn't be saved)" if failed else ""))


# ---------------------------------------------------------------- HDR Photo (packed photo -> DNG)
# With HDR Photo on, LensFX packs the scene's light (2^-14 .. 2^6 times the camera's white) into
# an ordinary VRChat photo: see HDRPack in the shader, whose numbers these must match.
HDR_LO, HDR_HI, HDR_EV_LO, HDR_EV_RANGE, HDR_N = 0.25, 0.8, -14.0, 20.0, 17
HDR_MARK = [((0xA5C3965A | 0x1EE178B4 << 32) >> k) & 1 for k in range(64)]
HDR_TOP = 6                             # the DNG stores light / 2^6, so the brightest is its white


class HdrError(Exception):
    """This photo can't be made into a DNG; the text says why."""


def hdr_upright(img):
    """The packed photo (H x W x 3 bytes) turned the way LensFX packed it, with the quarter turns
    and mirroring that took, or None if it isn't one."""
    for turn in range(4):
        for flip in (False, True):
            v = np.rot90(img, turn)
            v = v[:, ::-1] if flip else v
            h, w = v.shape[0] // 2, v.shape[1] // 2
            s = max(w // (HDR_N * HDR_N), 1)
            y = h - 21 * s + 2 * s
            if y < 0 or 64 * 4 * s > w:
                continue
            cells = v[y, 2 * s:64 * 4 * s:4 * s].astype(np.float32).mean(axis=1)
            on = np.array(HDR_MARK, bool)
            if cells[on].min() - cells[~on].max() > 12:
                return v, turn, flip
    return None


class HdrUnpacked(HdrError):
    """An ordinary photo."""


class HdrColors:
    """What the camera and the world did to the colors, from the photo's chart, and the way back:
    levels(pixels) turns photo pixels (N x 3 bytes) into the 0..1 values LensFX stored."""

    def __init__(self, img):
        h, w = img.shape[0] // 2, img.shape[1] // 2
        n = HDR_N
        s = max(w // (n * n), 1)
        a, b = (1, s - 1) if s > 2 else (0, s)          # a cell's middle
        strip = img[h - n * s:h, :n * n * s].astype(np.float32).reshape(n, s, n * n, s, 3)
        cells = strip[:, a:b, :, a:b].mean(axis=(1, 3)) / 255.0                 # [g, r + 17 b]
        self.map = cells.reshape(n, n, n, 3).transpose(2, 0, 1, 3)              # [r, g, b]
        nodes = HDR_LO + (HDR_HI - HDR_LO) * np.arange(n) / (n - 1)
        grid = np.stack(np.meshgrid(nodes, nodes, nodes, indexing="ij"), -1)
        level = np.arange(256) / 255.0
        self.table, self.kind = None, "mixed"
        curves = [self.map[..., c].mean(axis=tuple(k for k in range(3) if k != c)) for c in range(3)]
        spread = max(np.abs(np.moveaxis(self.map[..., c], c, -1) - curves[c]).max() for c in range(3))
        if np.abs(self.map - grid).max() < 1.2 / 255:
            self.kind = "untouched"
            v = np.clip((level - HDR_LO) / (HDR_HI - HDR_LO), 0, 1)
            self.table = np.stack([v, v, v], 1).astype(np.float32)
        elif spread < 1.6 / 255 and all((np.diff(k) > 0.4 / 255).all() for k in curves):
            self.kind = "curves"                        # every channel on its own
            self.table = np.stack([np.interp(level, k, np.arange(n) / (n - 1)) for k in curves], 1).astype(np.float32)
        else:
            self.start_table()

    def forward(self, u):
        """Chart position (N x 3, 0..16) -> color there and how it changes per step."""
        i = np.clip(u.astype(np.int32), 0, HDR_N - 2)
        f = u - i
        m = self.map
        r, g, b = i[:, 0], i[:, 1], i[:, 2]
        fr, fg, fb = f[:, :1], f[:, 1:2], f[:, 2:]
        c = [[[m[r + x, g + y, b + z] for z in (0, 1)] for y in (0, 1)] for x in (0, 1)]
        e = [[c[x][y][0] + (c[x][y][1] - c[x][y][0]) * fb for y in (0, 1)] for x in (0, 1)]
        p = [e[x][0] + (e[x][1] - e[x][0]) * fg for x in (0, 1)]
        dg = (e[0][1] - e[0][0]) * (1 - fr) + (e[1][1] - e[1][0]) * fr
        d = [[c[x][y][1] - c[x][y][0] for y in (0, 1)] for x in (0, 1)]
        d = [d[x][0] + (d[x][1] - d[x][0]) * fg for x in (0, 1)]
        return p[0] + (p[1] - p[0]) * fr, np.stack([p[1] - p[0], dg, d[0] + (d[1] - d[0]) * fr], -1)

    def start_table(self):
        """Rough way back, to start the exact search from: a 32 x 32 x 32 table of seen color."""
        k = np.linspace(0, HDR_N - 1, 49, dtype=np.float32)
        u = np.stack(np.meshgrid(k, k, k, indexing="ij"), -1).reshape(-1, 3)
        at = np.clip((self.forward(u)[0] * 31.99).astype(np.int32), 0, 31)
        key = at[:, 0] * 1024 + at[:, 1] * 32 + at[:, 2]
        n = np.bincount(key, minlength=32768).astype(np.float32)
        tab = np.stack([np.bincount(key, u[:, c], 32768) for c in range(3)], 1).astype(np.float32)
        n, tab = n.reshape(32, 32, 32), tab.reshape(32, 32, 32, 3)
        while (n == 0).any():                           # colors that can't happen: from their neighbours
            pn, pt = np.pad(n, 1), np.pad(tab, ((1, 1), (1, 1), (1, 1), (0, 0)))
            sn, st = np.zeros_like(n), np.zeros_like(tab)
            for ax in range(3):
                for d in (0, 2):
                    cut = tuple(slice(d, d + 32) if j == ax else slice(1, 33) for j in range(3))
                    sn += pn[cut]
                    st += pt[cut]
            empty = (n == 0) & (sn > 0)
            n[empty], tab[empty] = 1.0, (st / np.maximum(sn, 1e-9)[..., None])[empty]
            tab[~empty] /= np.maximum(n[~empty], 1e-9)[:, None]
            n = np.minimum(n, 1.0)
        self.start = tab / np.maximum(n, 1e-9)[..., None]

    def solve(self, seen):
        u = self.start[tuple((seen * 31.99).astype(np.int32).T)]
        best, err = u, None
        for _ in range(7):
            c, J = self.forward(u)
            r = seen - c
            e = np.abs(r).max(axis=1)
            if err is None:
                err = e
            else:
                better = e < err
                best, err = np.where(better[:, None], u, best), np.minimum(e, err)
            # damped least squares (never blows up), solved by hand: much faster than LAPACK here
            a, b, d = (np.einsum("ij,ij->i", J[..., k], J[..., k]) + 1e-7 for k in range(3))
            p, q, s = (np.einsum("ij,ij->i", J[..., k], J[..., n]) for k, n in ((0, 1), (0, 2), (1, 2)))
            x, y, z = (np.einsum("ij,ij->i", J[..., k], r) for k in range(3))
            A, B, C = b * d - s * s, q * s - p * d, p * s - q * b
            D, E, F = a * d - q * q, p * q - a * s, a * b - p * p
            det = np.maximum(a * A + p * B + q * C, 1e-21)
            step = np.stack([A * x + B * y + C * z, B * x + D * y + E * z, C * x + E * y + F * z], 1) / det[:, None]
            u = np.clip(u + np.clip(step, -2, 2), 0, HDR_N - 1).astype(np.float32)
        return best / (HDR_N - 1)

    def levels(self, px):
        if self.table is not None:
            return np.stack([self.table[px[:, c], c] for c in range(3)], 1)
        return self.solved[self.place[self.key(px)]]

    @staticmethod
    def key(px):
        return (px[..., 0].astype(np.int32) << 16) | (px[..., 1].astype(np.int32) << 8) | px[..., 2]

    def prepare(self, img):
        """Works out every color that occurs in the packed quarters, once."""
        if self.table is not None:
            return
        there = np.zeros(1 << 24, bool)
        h, w = img.shape[0] // 2, img.shape[1] // 2
        for part in (img[:h, w:2 * w], img[h:2 * h, :2 * w]):
            for y in range(0, h, 256):
                there[self.key(part[y:y + 256])] = True
        some = np.flatnonzero(there)
        self.place = np.zeros(1 << 24, np.int32)
        self.place[some] = np.arange(len(some))
        seen = np.stack([some >> 16, (some >> 8) & 255, some & 255], 1).astype(np.float32) / 255.0
        self.solved = np.concatenate([self.solve(seen[i:i + 50000]) for i in range(0, len(seen), 50000)]
                                     or [np.zeros((0, 3))]).astype(np.float32)


def hdr_refine(rough, fold, k):
    """Of all values whose zigzag (k times as fine) reads `fold`, the one nearest to `rough`."""
    m = np.floor(rough * k)
    best = off = None
    for d in (-1, 0, 1):
        n = m + d
        z = (n + np.where(n % 2 == 0, fold, 1 - fold)) / k
        e = np.abs(z - rough)
        if best is None:
            best, off = z, e
        else:
            best, off = np.where(e < off, z, best), np.minimum(e, off)
    return best, off


def hdr_unpack(img):
    """Packed photo (H x W x 3 bytes) -> (light as H/2 x W/2 x 3 float32, 1 = the camera's white;
    notes). Raises HdrError if it isn't one, or if it didn't survive the trip."""
    found = hdr_upright(img)
    if found is None:
        raise HdrUnpacked("it isn't a packed HDR photo")
    img, turn, flip = found
    colors = HdrColors(img)
    colors.prepare(img)
    h, w = img.shape[0] // 2, img.shape[1] // 2
    out = np.empty((h, w, 3), np.float32)
    fine = np.empty((h, w, 3), np.float32)
    bad = [0, 0]
    for y in range(0, h, 256):
        e = min(y + 256, h)
        q = [colors.levels(np.ascontiguousarray(p[y:e]).reshape(-1, 3)).reshape(e - y, w, 3)
             for p in (img[:h, w:2 * w], img[h:2 * h, :w], img[h:2 * h, w:2 * w])]
        t, off1 = hdr_refine(q[0], q[1], 8)
        t3, off2 = hdr_refine(t, q[2], 64)
        bad[0] += int((off1 > 0.02).any(axis=2).sum())   # clean photos: under 0.005
        bad[1] += int((off2 > 0.0035).any(axis=2).sum())
        out[y:e], fine[y:e] = t, t3
    bad = [100.0 * b / (h * w) for b in bad]
    if bad[0] > 3.0:
        raise HdrError(f"the picture was changed on its way to the file ({bad[0]:.0f}% of it doesn't add up), "
                       "probably by this world's glow, vignette or grain")
    if bad[1] <= 3.0:
        out = fine
    out = np.clip(out, 0, 1)
    light = np.exp2(out * HDR_EV_RANGE + HDR_EV_LO).astype(np.float32)
    light[out < 2e-4] = 0.0
    light = np.rot90(light[:, ::-1] if flip else light, -turn)      # the way the photo itself lies
    return light, {"colors": colors.kind, "off": bad, "fine": bad[1] <= 3.0,
                   "top": math.log2(max(float(light.max()), 1e-6))}


def write_dng(path, light, when=None):
    """A linear DNG (1.4): 16-bit float RGB, scene light, sRGB / Rec. 709 primaries."""
    px = np.ascontiguousarray(np.minimum(light * 2.0 ** -HDR_TOP, 1.0), dtype="<f2")
    h, w = px.shape[:2]
    matrix = (3.2404542, -1.5371385, -0.4985314, -0.969266, 1.8760108, 0.041556,
              0.0556434, -0.2040259, 1.0572252)                 # XYZ (D65) -> camera

    def text(s):
        return 2, len(s) + 1, s.encode("ascii", "replace") + b"\0"

    def ratio(kind, *v):                                        # 5 = unsigned, 10 = signed
        return kind, len(v), b"".join(struct.pack("<ii" if kind == 10 else "<II", round(q * 10000), 10000) for q in v)

    def short(*v):
        return 3, len(v), struct.pack(f"<{len(v)}H", *v)

    def long(*v):
        return 4, len(v), struct.pack(f"<{len(v)}I", *v)

    tags = {
        254: long(0), 256: long(w), 257: long(h), 258: short(16, 16, 16), 259: short(1),
        262: short(34892),                                      # LinearRaw
        271: text("LensFX"), 272: text("VRChat Camera"), 273: long(0), 274: short(1), 277: short(3),
        278: long(h), 279: long(px.nbytes), 284: short(1), 305: text("LensFX"),
        306: text(time.strftime("%Y:%m:%d %H:%M:%S", time.localtime(when))),
        339: short(3, 3, 3),                                    # floating point
        50706: (1, 4, bytes((1, 4, 0, 0))), 50707: (1, 4, bytes((1, 4, 0, 0))),
        50708: text("LensFX VRChat Camera"), 50717: long(1, 1, 1),
        50721: ratio(10, *matrix), 50728: ratio(5, 1, 1, 1),
        50730: ratio(10, HDR_TOP),                              # BaselineExposure: undoes HDR_TOP
        50778: short(21),                                       # D65
        50936: text("LensFX Linear"),
        50940: (11, 4, struct.pack("<4f", 0, 0, 1, 1)),         # ProfileToneCurve: straight
        51110: long(1),                                         # DefaultBlackRender: none
    }
    at, blob, rows = 8 + 2 + 12 * len(tags) + 4, b"", []
    for tag in sorted(tags):
        kind, n, data = tags[tag]
        if len(data) <= 4:
            value = data.ljust(4, b"\0")
        else:
            value = struct.pack("<I", at + len(blob))
            blob += data + b"\0" * (len(data) % 2)
        rows.append([tag, kind, n, value])
    start = (at + len(blob) + 15) // 16 * 16
    for r in rows:
        if r[0] == 273:
            r[3] = struct.pack("<I", start)
    part = path + ".part"
    with open(part, "wb") as f:
        f.write(b"II*\0" + struct.pack("<IH", 8, len(rows)))
        for tag, kind, n, value in rows:
            f.write(struct.pack("<HHI", tag, kind, n) + value)
        f.write(b"\0" * 4 + blob)
        f.write(b"\0" * (start - f.tell()))
        f.write(px.tobytes())
    os.replace(part, path)


def hdr_convert(path):
    """Packed photo file -> a DNG beside it. Returns (DNG path, notes), or raises HdrError."""
    reader = QtGui.QImageReader(path)
    reader.setAllocationLimit(0)
    img = reader.read()
    if img.isNull():
        raise HdrError("the photo can't be read")
    img = img.convertToFormat(QtGui.QImage.Format_RGB888)
    w, h = img.width(), img.height()
    px = np.frombuffer(img.constBits(), np.uint8, h * img.bytesPerLine()).reshape(h, img.bytesPerLine())[:, :w * 3]
    light, notes = hdr_unpack(px.reshape(h, w, 3))
    stem = os.path.splitext(os.path.basename(path))[0]
    dng = os.path.join(os.path.dirname(path), with_size(stem, light.shape[1], light.shape[0]) + ".dng")
    write_dng(dng, light, photo_moment(stem, os.path.getmtime(path)))
    return dng, notes


def hdr_avatar_state():
    """The avatar's HDR Photo switch as VRChat reports it: True / False, "missing" if this avatar
    has none, or None if VRChat can't be asked."""
    if not HAVE_ZEROCONF:
        return None
    try:
        svc = find_vrchat_oscquery()
        if not svc:
            return None
        values = read_oscquery_tree(*svc, P + "HDRPhoto")
        if HDR_ADDR in values:
            return float(values[HDR_ADDR]) > 0.01
        return "missing" if read_oscquery_tree(*svc, "/avatar/parameters") else None
    except Exception:       # network / parse problems: just no answer
        return None


HDR_MISSING = ("this avatar has no HDR Photo switch yet. Import the newest package, run Install again and upload "
               "the avatar; if that's done, use Action Menu > Options > OSC > Reset Config")


def photo_size(name):
    """(width, height) from a VRChat photo's name, or None."""
    found = re.search(r"_(\d{3,5})x(\d{3,5})(?=[_.]|$)", name)
    return (int(found.group(1)), int(found.group(2))) if found else None


def guide_photo_wire(photo, stream):
    """What tells LensFX's framing guide which views are photos, from the longer sides of a photo
    and of the stream (0 = unknown): that size, + 0.5 if anything larger is a photo as well.
    0 = can't be told."""
    if not photo or abs(photo - stream) <= 16 or (not stream and photo <= 1920):
        return 0.0
    larger = photo > (stream or 1920)
    if larger and photo > 3840 > stream + 16:           # 8K last time, maybe 4K now
        photo = 3840
    return min(photo, 8190) / 16384 + (0.5 if larger else 0.0)


def last_photo_size():
    """The size of the newest VRChat photo, this month's or an earlier one's, or None."""
    folder, split = vrchat_photo_root()
    folders = [folder]
    if split:
        try:
            folders = [os.path.join(folder, n) for n in sorted(os.listdir(folder), reverse=True)
                       if re.fullmatch(r"\d{4}-\d{2}", n)]
        except OSError:
            return None
    for f in folders[:12]:                              # names start with the date: the last is the newest
        for name in sorted(HdrWatcher.names(f), reverse=True):
            if photo_size(name):
                return photo_size(name)
    return None


def reminder_size(w, h):
    """A picture size as the camera reminders' number for it (see _PreCapNote in the shader)."""
    return {540: 1, 720: 2, 1080: 3, 1440: 4, 2160: 5, 4320: 6}.get(min(w, h), 7)      # 7 = not named


def hdr_wire(size):
    """HDR Photo's value for LensFX: just under the photo's longer side, over 8192. LensFX takes
    any camera view larger than that for a photo, as VRChat doesn't mark every photo as one."""
    return (max(size) - 8) / 8192.0


class HdrWatcher(threading.Thread):
    """While HDR Photo is on (and a little after, for slow photos), turns each new VRChat photo
    into a DNG. report(text) and resized(size) are called from this thread."""
    LINGER = 30.0
    DEFAULT_SIZE = (3840, 2160)                         # until there's a photo to go by

    def __init__(self, report, resized=lambda size: None):
        super().__init__(daemon=True)
        self.report, self.resized = report, resized
        self.on, self.until = False, 0.0
        self.size, self.known = self.DEFAULT_SIZE, False
        self.quit = threading.Event()

    def set_on(self, on):
        if self.on and not on:
            self.until = time.time() + self.LINGER
        self.on = on

    @staticmethod
    def names(folder):
        try:
            with os.scandir(folder) as entries:
                return {e.name for e in entries if is_vrchat_photo(e.name)}
        except OSError:                                 # not there yet (first photo of the month)
            return set()

    @staticmethod
    def complete(path):
        """Has VRChat finished writing it? (A PNG ends with its IEND chunk.)"""
        try:
            with open(path, "rb") as f:
                f.seek(-12, 2)
                return f.read()[4:8] == b"IEND"
        except OSError:
            return False

    def run(self):
        folder, seen, waiting = None, set(), {}
        if sys.platform == "win32":             # unpacking takes seconds: after everything else, the game included
            import ctypes
            ctypes.windll.kernel32.SetThreadPriority(ctypes.c_void_p(-2), -2)     # this thread, lowest
        while not self.quit.wait(0.25):
            if not self.on and time.time() > self.until:
                folder = None
                waiting.clear()
                continue
            current = vrchat_photo_folder()
            if current != folder:
                # photos from before it was switched on aren't touched; a new month starts empty
                seen = self.names(current) if folder is None else set()
                folder = current
            for name in self.names(folder) - seen:
                seen.add(name)
                waiting[os.path.join(folder, name)] = time.time()
            for path, since in list(waiting.items()):
                if self.complete(path):
                    del waiting[path]
                    self.convert(path)
                elif time.time() - since > 60:
                    del waiting[path]

    def convert(self, path):
        name = os.path.basename(path)
        if not self.on and time.time() > self.until:
            return
        size, before = photo_size(name), self.size
        if size:
            self.size, self.known = size, True
            if max(size) != max(before):
                self.resized(size)
        try:
            self.report(f"HDR Photo: unpacking {name}…")
            dng, notes = hdr_convert(path)
            text = f"HDR Photo: saved {os.path.basename(dng)} (light up to {notes['top']:+.1f} stops from white)"
            if not notes["fine"]:
                text += " (this world's effects cost it some precision)"
        except HdrUnpacked:
            state = hdr_avatar_state()
            text = f"HDR Photo: no DNG from {name}: "
            if size and max(size) != max(before):
                text += (f"your photo size is now {size[0]}×{size[1]}, which LensFX didn't know yet. It does now: "
                         "please take the photo again.")
            elif state == "missing":
                text += HDR_MISSING + "."
            elif state is False:
                text += "the avatar's HDR Photo switch was off. Untick and tick HDR Photo, then try again."
            elif state:
                text += ("the switch is on, but the photo isn't packed or can't be recognized. Is Bypass off, and the "
                         "newest package on the avatar? If the photo looks scrambled, it's the app's mistake.")
            else:
                text += "it's an ordinary photo. Is the newest LensFX package on this avatar, and Bypass off?"
        except HdrError as e:
            text = f"HDR Photo: no DNG from {name}: {e}."
        except (OSError, MemoryError, ValueError, np.linalg.LinAlgError) as e:
            text = f"HDR Photo: no DNG from {name} ({e})."
        self.report(text)


# ---------------------------------------------------------------- World Colors
# LensFX shows a color chart on the camera's picture (CalibChart in the shader, whose numbers
# these must match): every combination of 17 levels of red, green and blue. What comes back in the
# Spout stream is what the world's color grading makes of them, and from that follows how the
# picture has to be before the grading to come out right. Phases: 1 = the colors up to white, 2 = the brighter ones, 3 = one
# flat gray (shows the world's vignette, which would otherwise pass for color), 4 = like 1, to
# see that nothing changed meanwhile, 5 = the gray card's reading, 6 = like 1 with the correction
# as it is right now (to show other people).
CAL_COLS, CAL_ROWS, CAL_AREA, CAL_LDR = 102, 51, 0.75, 12
CAL_CODES = np.array([k / 12 for k in range(13)] + [1.17, 1.5, 1.9, 2.4])      # gamma coded; 1 = white
CAL_ADDR = P + "Calib"
WORLD_COLORS_FILE = os.path.join(HERE, "lensfx_world_colors.json")
NEUTRAL_TAG = "_neutral"                # ended the names of corrected copies, which Builds 97-100 made


def is_vrchat_photo(name):
    """One of VRChat's own photos (not a copy an older version of this app made)?"""
    stem, ext = os.path.splitext(name)
    return stem.startswith("VRChat_") and ext.lower() == ".png" and not stem.endswith(NEUTRAL_TAG)


def cal_light(c):
    """Gamma coded level (1 = white, may be more) -> light."""
    c = np.asarray(c, np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)


def cal_code(x):
    x = np.asarray(x, np.float64)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - 0.055)


def cal_cells(img, spread=0.25):
    """The chart's 51 x 102 cells in an upright picture, 0..1: the mean of 5 x 5 spots in each."""
    h, w = img.shape[:2]
    at = np.linspace(-spread, spread, 5)

    def spots(size, n):
        k = (np.arange(n)[:, None] + 0.5 + at) / n
        return np.clip(((1 - CAL_AREA) / 2 + CAL_AREA * k).ravel() * size, 0, size - 1).astype(np.intp)
    got = img[np.ix_(spots(h, CAL_ROWS), spots(w, CAL_COLS))].astype(np.float32)
    return got.reshape(CAL_ROWS, 5, CAL_COLS, 5, 3).mean(axis=(1, 3)) / 255.0


_cal_marks = None
_cal_way = (0, False)                           # how the chart was turned last time


def cal_marks():
    global _cal_marks
    if _cal_marks is None:
        x, y = np.meshgrid(np.arange(17), np.arange(17))
        _cal_marks = (SpoutReceiverThread.wm_hash(x.astype(np.uint32), y.astype(np.uint32)) & 1).astype(bool)
    return _cal_marks


def cal_find(img):
    """(phase, the picture turned upright) if it shows the chart, else (0, None)."""
    global _cal_way
    marks = cal_marks()
    ways = [(turn, flip) for turn in range(4) for flip in (False, True)]
    for way in sorted(ways, key=lambda way: way != _cal_way):       # the way it was last time first
        v = np.rot90(img, way[0])
        v = v[:, ::-1] if way[1] else v
        m = cal_cells(v)[34:51, 85:102].mean(axis=2)
        known = m[:14]
        mid = (known[marks[:14]].mean() + known[~marks[:14]].mean()) / 2
        if known[marks[:14]].mean() - known[~marks[:14]].mean() < 0.06:
            continue
        if ((known > mid) == marks[:14]).mean() < 0.97:
            continue
        same = [((m[14 + k] > mid) == marks[14 + k]).mean() for k in range(3)]
        if any(0.12 < s < 0.88 for s in same):
            return 0, None                              # between two phases
        _cal_way = way
        return sum((s < 0.5) << k for k, s in enumerate(same)), v
    return 0, None


def cal_index():
    """Every chart cell's red, green and blue level (51 x 102 each); red -1 in the marker's place."""
    x, y = np.meshgrid(np.arange(CAL_COLS), np.arange(CAL_ROWS))
    b = y // 17 * 6 + x // 17
    return np.where(b < 17, x % 17, -1), y % 17, b


class WorldColors(HdrColors):
    """What a world does to colors, and the way back."""

    def __init__(self, grid):
        self.map = np.asarray(grid, np.float32)
        nodes = np.minimum(CAL_CODES, 1.0)
        same = np.stack(np.meshgrid(nodes, nodes, nodes, indexing="ij"), -1)
        self.change = float(np.abs(self.map - same)[:13, :13, :13].max() * 255)      # levels, up to white
        self.untouched = self.change < 2.5

    # -------- the correction LensFX applies in the camera, before the world's grading
    # (one for each Exposure: WorldFix works it out again when that changes)
    # 48 numbers: light -> matrix A -> a curve per channel (12 even steps of the gamma coded
    # level, smooth between them) -> matrix B -> light. The rows of A and B add up to 1, so gray
    # depends on the curves alone. Fitted so that what the world then makes of it is the original.
    CURVE, MOST = 12, 1.9               # MOST = brightest level it may ask for (about 4 x white)

    @classmethod
    def camera_apply(cls, p, c):
        """The shader's WorldFix on gamma coded colors (N x 3): p = the 48 numbers."""
        def rows(q):
            q = q.reshape(3, 2)
            return np.array([[1 - q[0, 0] - q[0, 1], q[0, 0], q[0, 1]], [q[1, 0], 1 - q[1, 0] - q[1, 1], q[1, 1]],
                             [q[2, 0], q[2, 1], 1 - q[2, 0] - q[2, 1]]])
        n = cls.CURVE
        x = np.maximum(cal_light(np.clip(c, 0, 1)) @ rows(p[:6]).T, 0)
        t = np.clip(cal_code(x), 0, 1) * (n - 1)
        i = np.minimum(t.astype(int), n - 2)
        f = t - i
        out = np.empty_like(x)
        for k in range(3):
            y = np.concatenate([[2 * p[12 + k * n] - p[13 + k * n]], p[12 + k * n:12 + k * n + n],
                                [2 * p[11 + k * n + n] - p[10 + k * n + n]]])       # one more at each end
            a, b, d, e = (y[i[:, k] + j] for j in range(4))
            g = f[:, k]
            out[:, k] = b + 0.5 * g * (d - a + g * (2 * a - 5 * b + 4 * d - e + g * (3 * (b - d) + e - a)))
        return np.clip(cal_code(np.maximum(cal_light(np.maximum(out, 0)) @ rows(p[6:12]).T, 0)), 0, cls.MOST)

    def camera_fit(self):
        """The 48 numbers for this world, and how far off (levels) colors stay on average."""
        k = np.linspace(0, 1, 8)
        c = np.stack(np.meshgrid(k, k, k, indexing="ij"), -1).reshape(-1, 3)
        gray = np.repeat(np.linspace(0, 1, 45)[:, None], 3, 1)
        c = np.concatenate([c, gray])
        spread = c.max(axis=1) - c.min(axis=1)
        weight = (1.0 / (0.15 + spread))[:, None]               # everyday colors before the most vivid
        weight[len(c) - 45:] *= 1.5
        nodes = np.arange(17.0)
        limit = np.interp(self.MOST, CAL_CODES, nodes)

        def seen(p):
            return self.forward(np.interp(self.camera_apply(p, c), CAL_CODES, nodes).astype(np.float32))[0]

        n = self.CURVE
        p = np.zeros(12 + 3 * n)
        d = np.linspace(0, limit, 200)
        ramp = self.forward(np.repeat(d[:, None], 3, 1).astype(np.float32))[0]
        for q in range(3):
            up = np.maximum.accumulate(ramp[:, q] + np.arange(200) * 1e-7)
            p[12 + q * n:12 + q * n + n] = np.interp(np.linspace(0, 1, n), up, np.interp(d, nodes, CAL_CODES))
        bend = np.zeros((3 * (n - 2), len(p)))                  # keeps the curves from wiggling
        for q in range(3):
            for j in range(n - 2):
                bend[q * (n - 2) + j, 12 + q * n + j:12 + q * n + j + 3] = (0.02, -0.04, 0.02)

        def off(p):
            e = (seen(p) - c) * weight
            return np.concatenate([(e / np.sqrt(1 + (e / 0.2) ** 2)).ravel(), bend @ p, 0.01 * p[:12]])
        r, damp = off(p), 0.1                   # (starting with less, it sometimes got stuck far off)
        cost = r @ r
        for _ in range(40):
            J = np.empty((len(r), len(p)))
            for j in range(len(p)):
                q = p.copy()
                q[j] += 2e-3
                J[:, j] = (off(q) - r) / 2e-3
            H, g = J.T @ J, J.T @ r
            for _ in range(8):
                q = p - np.linalg.solve(H + damp * (np.diag(np.diag(H)) + 1e-6 * np.eye(len(p))), g)
                q[:12] = np.clip(q[:12], -2, 2)
                q[12:] = np.clip(q[12:], 0, 2.4)
                r2 = off(q)
                if r2 @ r2 < cost:
                    break
                damp *= 4
            else:
                break
            better = cost - r2 @ r2
            p, r, cost, damp = q, r2, r2 @ r2, damp / 5
            if better < 1e-4 * cost:
                break
        return p, float(np.abs(seen(p) - c).mean() * 255)


    # -------- what that comes to, for the World Colors section
    PATCHES = (("Dark skin", (115, 82, 68)), ("Light skin", (194, 150, 130)), ("Sky", (98, 122, 157)),
               ("Leaf", (87, 108, 67)), ("Red", (175, 54, 60)), ("Orange", (214, 126, 44)),
               ("Yellow", (231, 199, 31)), ("Green", (70, 148, 73)), ("Blue", (56, 61, 150)),
               ("White", (243, 243, 242)), ("Gray", (122, 122, 121)), ("Black", (52, 52, 52)))
    VIVID = slice(4, 9)

    def shows(self, code):
        """What the world makes of gamma coded colors (N x 3, 1 = white, may be more)."""
        return self.forward(np.interp(code, CAL_CODES, np.arange(17.0)).astype(np.float32))[0]

    def readout(self, fix, strength):
        """Everyday colors as the world shows them, with LensFX's correction and as they are (levels, 12 x 3
        each), how far off the first two are (levels, 12 each), and the world's grading in words."""
        true = np.array([rgb for _, rgb in self.PATCHES], float)
        code = true / 255
        sent = code + (self.camera_apply(np.asarray(fix, float), code) - code) * strength
        rows = [np.rint(np.clip(self.shows(c), 0, 1) * 255) for c in (code, sent)]
        return {"world": rows[0], "lensfx": rows[1], "true": true,
                "off": [np.abs(row - true).max(axis=1) for row in rows], "words": self.words(rows[0], true)}

    def words(self, world, true):
        """What the world's grading adds, as you'd dial it in. What's too little to see is left out."""
        out = []
        lo, hi = self.shows(np.array([[0.34] * 3, [0.68] * 3])) @ [0.2126, 0.7152, 0.0722]
        contrast = (hi - lo) / 0.34 - 1
        vivid = [np.ptp(c[self.VIVID], axis=1) for c in (world, true)]
        for name, much in (("contrast", contrast), ("saturation", float(np.mean(vivid[0] / vivid[1])) - 1)):
            if abs(much) >= 0.03:
                out.append(f"{name} {100 * much:+.0f}%".replace("-", "\u2212"))
        for name, level in (("shadows", 0.1), ("highlights", 0.88)):
            red, green, blue = self.shows(np.full((1, 3), level))[0] * 255
            warm, pink = red - blue, (red + blue) / 2 - green
            if max(abs(warm), 1.5 * abs(pink)) >= 3:
                out.append((("warmer" if warm > 0 else "cooler") if abs(warm) >= 1.5 * abs(pink) else
                            "pinker" if pink > 0 else "greener") + f" {name}")
        return "This world adds:  " + "  \u00b7  ".join(out) if out else ""


class WorldLight:
    """What a world does to colors, by the light in the scene. VRChat applies the camera's Exposure after the world's
    grading, so one of these holds at every Exposure: at(exposure) is the WorldColors there.

    light: gamma coded result (may be more than 1) for the chart's 17 x 17 x 17 levels; dark: the same for the
    13 x 13 x 13 levels up to white of a chart a quarter as bright, which shows the dark end in finer steps."""
    TOP = 4.0                               # the brightest result that's kept (gamma coded)
    DARKER = 2.0                            # stops

    def __init__(self, light, dark=None):
        self.light = np.asarray(light, np.float64)
        self.dark = None if dark is None else np.asarray(dark, np.float64)

    @staticmethod
    def seen(cells, stops):
        """Gamma coded cells of a picture taken `stops` brighter -> the world's own result."""
        return cal_code(cal_light(cells) * 2.0 ** -stops)

    @classmethod
    def measure(cls, got, stops, swings=None):
        """got: the cells of each step (WorldFix.STEPS), stops: how much brighter Exposure made them, swings: how much
        brighter the world had made itself since the first one."""
        swings = swings or {}
        r, g, b = cal_index()
        ok = r >= 0
        bright = (np.maximum(np.maximum(r, g), b) > CAL_LDR)[..., None]

        def share(cells, lo, hi):
            return np.clip((hi - cells) / (hi - lo), 0, 1)
        base, low, high = got["base"], got["low"], got["bright"]
        # near white the darker picture counts
        w = np.where(bright, 0.0, share(base, 0.86, 0.95))
        cells = np.where(bright, cls.seen(high, stops["bright"]), cls.seen(low, stops["low"]))
        over = np.where(bright, high > 0.985, low > 0.985)

        def grid(cells, n=17):
            out = np.empty((17, 17, 17) + cells.shape[2:], cells.dtype)
            out[r[ok], g[ok], b[ok]] = cells[ok]
            return out[:n, :n, :n]
        raw, over = grid(cells), grid(over)
        light = cal_light(CAL_CODES)

        def moved(raw, fixed, dim):
            n = len(raw)
            cell = grid(dim, n)
            slopes, out = np.gradient(fixed, axis=(0, 1, 2)), raw.copy()
            for c in range(3):
                k = np.arange(n).reshape([-1 if a == c else 1 for a in range(3)])
                out -= slopes[c] * (np.interp(cal_code(light[k] * cell), CAL_CODES, np.arange(17.0)) - k)[..., None]
            return out
        for c in range(3):                              # brighter than could be read: goes on in proportion
            a, o = np.moveaxis(raw[..., c], c, 0), np.moveaxis(over[..., c], c, 0)
            for k in range(1, 17):
                a[k] = np.where(o[k], np.maximum(a[k], cal_code(cal_light(a[k - 1]) * light[k] / max(light[k - 1], 1e-3))), a[k])
        if swings.get("low") or swings.get("bright"):   # both at the first one's brightness
            nodes = np.stack(np.meshgrid(light, light, light, indexing="ij"), -1).reshape(-1, 3)
            raw = cls.joined(np.maximum(raw, 0), nodes, swings.get("low", 0.0), swings.get("bright", 0.0)).reshape(raw.shape)
        w = grid(w)
        raw = np.clip(w * grid(cls.seen(base, stops["base"])) + (1 - w) * raw, 0, cls.TOP)
        # The vignette dims a cell's color before the grading sees it. How much, from the flat
        # gray through the gray scale; then every node is moved to what it would be undimmed.
        x, y = np.meshgrid(np.linspace(-1, 1, CAL_COLS), np.linspace(-1, 1, CAL_ROWS))
        terms = np.stack([x ** i * y ** j for i in range(7) for j in range(7 - i)], -1)
        mid = (np.abs(x) < 0.06) & (np.abs(y) < 0.1)
        flat, d = got["flat"].mean(axis=2), np.arange(CAL_LDR + 1)
        fixed, dim = raw, np.ones_like(x)
        for _ in range(5):
            gray = np.maximum.accumulate(fixed[d, d, d].mean(axis=1) + d * 1e-6)
            u = np.interp(flat, gray, d)
            gain = cal_light(np.interp(u, d, CAL_CODES[d])) / cal_light(CAL_CODES[6])
            fit = np.linalg.lstsq(terms[ok], gain[ok], rcond=None)[0]
            dim = terms @ fit
            dim = np.clip(dim / dim[mid].mean(), 0.05, 2.0)
            if np.abs(dim[ok] - 1).max() < 0.012:
                break
            fixed = moved(raw, fixed, dim)
        me = cls(np.clip(fixed, 0, cls.TOP))
        if "dark" in got:
            fine, usual = grid(cls.seen(got["dark"], stops["dark"]), 13), me.result(me.fine_nodes()).reshape(13, 13, 13, 3)
            lost, swing = grid(got["dark"], 13).max(axis=-1, keepdims=True) > 0.97, swings.get("dark", 0.0)
            if swing:
                n = cal_code(light[:13] * 2.0 ** -swing)
                nodes = np.stack(np.meshgrid(n, n, n, indexing="ij"), -1)
                at = np.clip(nodes.reshape(-1, 3), 0, 1) * 12
                fine = cls.between(fine, at).reshape(fine.shape)
                lost = (cls.between(lost.astype(float), at).reshape(lost.shape) > 0.01) | (nodes.max(axis=-1, keepdims=True) > 1)
            fine = np.where(lost, usual, fine)
            if np.abs(dim[ok] - 1).max() >= 0.012:
                fine = moved(fine, fine, dim)
            me.dark = np.clip(fine, 0, cls.TOP)
        me.dim = float(dim[ok].min())
        return me

    @classmethod
    def joined(cls, raw, x, low, high):
        """The world's result for the scene's light x (N x 3), from a grid whose colors up to white were read while the
        world was `low` stops brighter, and the brighter ones at `high` stops."""
        first = float(cal_light(CAL_CODES[CAL_LDR + 1]))
        most = np.maximum(x.max(axis=1, keepdims=True), 1e-6)
        end, start = 2.0 ** low, first * 2.0 ** high            # up to here from the first ones; from here on from the others

        def read(x, swing, lo, hi):
            code = cal_code(x * 2.0 ** -swing)
            return cls.between(raw[:hi, :hi, :hi], np.clip(np.interp(code, CAL_CODES, np.arange(17.0)), lo, hi - 1))
        dark = read(x * np.minimum(1.0, end / most), low, 0, CAL_LDR + 1)
        size = np.clip(most, start, start / first * cal_light(CAL_CODES[-1]))
        bright = read(x * size / most, high, 0, 17)
        bright = np.where(most > size, cal_code(cal_light(bright) * most / size), bright)
        between = np.clip(np.log(most / end) / max(np.log(start / end), 1e-3), 0, 1)        # in proportion
        join = np.exp((1 - between) * np.log(np.maximum(dark, 1e-4)) + between * np.log(np.maximum(bright, 1e-4)))
        return np.where(most <= end * 1.0001, dark, np.where(most >= start, bright, join))

    @classmethod
    def fine_nodes(cls):
        """The scene's gamma coded colors in the darker chart."""
        n = cal_code(cal_light(CAL_CODES[:13]) * 2.0 ** -cls.DARKER)
        return np.stack(np.meshgrid(n, n, n, indexing="ij"), -1).reshape(-1, 3)

    @staticmethod
    def between(grid, u):
        """The grid (n x n x n x 3) at positions (N x 3, 0..n-1)."""
        i = np.clip(u.astype(int), 0, len(grid) - 2)
        f, out = u - i, 0.0
        for k in range(8):
            a = [(k >> n) & 1 for n in range(3)]
            w = np.prod([f[:, n] if a[n] else 1 - f[:, n] for n in range(3)], axis=0)
            out = out + grid[i[:, 0] + a[0], i[:, 1] + a[1], i[:, 2] + a[2]] * w[:, None]
        return out

    def result(self, code):
        """The scene's colors (N x 3, gamma coded, 1 = white at Exposure 0) -> what the world makes of them."""
        light = cal_light(code)
        high = np.maximum(light.max(axis=1, keepdims=True) / cal_light(CAL_CODES[-1]), 1.0)     # brighter than the chart
        out = self.between(self.light, np.interp(cal_code(light / high), CAL_CODES, np.arange(17.0)))
        out = np.where(high > 1, cal_code(cal_light(out) * high), out)
        if self.dark is not None:
            t = cal_code(light * 2.0 ** self.DARKER)
            w = np.clip((1 - t.max(axis=1, keepdims=True)) / 0.2, 0, 1)
            out = np.where(w > 0, w * self.between(self.dark, np.clip(t, 0, 1) * 12) + (1 - w) * out, out)
        return out

    def at(self, exposure):
        """The world as the camera shows it at an Exposure: WorldColors."""
        n = cal_code(cal_light(CAL_CODES) * 2.0 ** -exposure)
        nodes = np.stack(np.meshgrid(n, n, n, indexing="ij"), -1).reshape(-1, 3)
        seen = cal_code(cal_light(self.result(nodes)) * 2.0 ** exposure)
        return WorldColors(np.clip(seen, 0, 1).reshape(17, 17, 17, 3))

    def pack(self):
        """For the file: (light, dark)."""
        return tuple("" if g is None else base64.b64encode(np.rint(g / self.TOP * 65535).astype("<u2").tobytes()).decode()
                     for g in (self.light, self.dark))

    @classmethod
    def unpack(cls, light, dark):
        light, dark = (np.frombuffer(base64.b64decode(g), "<u2") * (cls.TOP / 65535) for g in (light, dark))
        return cls(light.reshape(17, 17, 17, 3), dark.reshape(13, 13, 13, 3) if len(dark) else None)


class WorldLog(threading.Thread):
    """Which world you're in, from VRChat's own log file on this PC. Calls found(id, name)."""
    WORLD = re.compile(r"\[Behaviour\] Joining (wrld_[\w-]+)")
    NAME = re.compile(r"\[Behaviour\] (?:Entering Room|Joining or Creating Room): (.+)")

    def __init__(self, found):
        super().__init__(daemon=True)
        self.found, self.quit = found, threading.Event()

    @staticmethod
    def newest():
        local = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        folder = os.path.join(os.path.dirname(local), "LocalLow", "VRChat", "VRChat")
        try:
            with os.scandir(folder) as entries:
                logs = [(e.stat().st_mtime, e.path) for e in entries
                        if e.name.startswith("output_log") and e.name.endswith(".txt")]
        except OSError:
            return None
        return max(logs)[1] if logs else None

    def run(self):
        path, at, rest, world, told = None, 0, b"", ["", ""], None
        while not self.quit.is_set():
            new = self.newest()
            if new and new != path:             # VRChat was started again
                path, at, rest, world = new, 0, b"", ["", ""]
            try:
                while path and not self.quit.is_set():
                    with open(path, "rb") as f:
                        f.seek(at)
                        data = f.read(4 << 20)
                    if not data:
                        break
                    at += len(data)
                    lines = (rest + data).split(b"\n")
                    rest = lines.pop()
                    for line in lines:
                        if b"[Behaviour] " not in line:
                            continue
                        line = line.decode("utf-8", "replace").strip()
                        hit = self.WORLD.search(line)
                        if hit and hit.group(1) != world[0]:
                            world = [hit.group(1), world[1]]
                        hit = self.NAME.search(line)
                        if hit:
                            world[1] = hit.group(1)
            except OSError:
                pass
            if world[0] and tuple(world) != told:
                told = tuple(world)
                self.found(*told)
            self.quit.wait(2.0)


class WorldSwing:
    """How much brighter the world has made itself since the first chart (stops), from any picture of the chart: some
    worlds have automatic exposure, or a sun that comes and goes. That happens before the grading, the camera's
    Exposure after it, so the two bend the chart's grays differently. from the first chart's cells."""
    MARKS = (slice(34, 48), slice(85, 102))         # the marker, the same two grays in every phase

    def __init__(self, first):
        r, g, b = cal_index()
        gray = (r == g) & (g == b) & (r >= 0) & (r <= CAL_LDR)
        self.gray = tuple(k[np.argsort(r[gray])] for k in np.nonzero(gray))
        self.stops = np.log2(np.maximum(cal_light(CAL_CODES[:CAL_LDR + 1]), 1e-4))
        up = np.maximum.accumulate(first[self.gray], axis=0) + np.arange(CAL_LDR + 1)[:, None] * 1e-5
        fine = np.linspace(0, CAL_LDR, 12 * CAL_LDR + 1)                # in between
        self.at_stops = np.log2(np.maximum(cal_light(np.interp(fine, np.arange(CAL_LDR + 1.0), CAL_CODES[:CAL_LDR + 1])), 1e-4))
        self.up = np.stack([np.interp(fine, np.arange(CAL_LDR + 1.0), up[:, c]) for c in range(3)], 1)
        marks = cal_marks()[:14]
        self.marks = [(float(np.log2(cal_light(code))), marks == on) for code, on in ((0.75, True), (0.25, False))]
        self.zero = [[self.read(first[self.MARKS][at][:, c].mean(), c) for c in range(3)] for _s, at in self.marks]

    def read(self, value, c):
        """The scene's light (stops) that the first chart's world turns into this value; None = off its scale."""
        up = self.up[:, c]
        if not 0.02 < value < min(up[-1] * 0.99, 0.97):
            return None
        return float(np.interp(value, up, self.at_stops))

    def swing(self, cells, darker, exposure, grays):
        """(stops, how far the grays disagree about that) or None. grays: the chart's grays are up, not only the
        marker."""
        got, weight = [], []

        def take(value, c, ref):
            if not 0.03 < value < 0.965 or ref is None:             # as the camera took it
                return
            own = float(WorldLight.seen(value, exposure))
            at = self.read(own, c)
            if at is None:
                return
            i = np.searchsorted(self.at_stops, at)
            lo, hi = max(i - 6, 0), min(i + 6, len(self.at_stops) - 1)
            slope = (self.up[hi, c] - self.up[lo, c]) / max(self.at_stops[hi] - self.at_stops[lo], 1e-3)
            got.append(at - ref + darker)
            weight.append(max(slope, 0.0) * 2.0 ** (exposure / 2.4))
        for (_s, at), zero in zip(self.marks, self.zero):
            for c in range(3):
                take(float(np.median(cells[self.MARKS][at][:, c])), c, zero[c])
        if grays:
            for k in range(2, CAL_LDR + 1):
                for c in range(3):
                    take(float(cells[self.gray][k, c]), c, float(self.stops[k]))
        if len(got) < 2 or max(weight) < 0.01:
            return None
        got, weight = np.array(got), np.array(weight)
        order = np.argsort(got)
        s = float(np.interp(0.5, (np.cumsum(weight[order]) - weight[order] / 2) / weight.sum(), got[order]))
        away = np.abs(got - s)
        order = np.argsort(away)
        return s, float(np.interp(0.5, (np.cumsum(weight[order]) - weight[order] / 2) / weight.sum(), away[order]))

    def moved(self, cells, exposure, by):
        """The cells as they'd be if the world were `by` stops brighter (good for small steps)."""
        own, out = WorldLight.seen(cells, exposure), np.empty_like(cells)
        for c in range(3):
            n = max(int(np.sum(self.up[:, c] < 0.95)), 30)              # (from there on the first chart is white)
            at, up = self.at_stops[:n], np.log2(np.maximum(cal_light(self.up[:n, c]), 1e-6))
            rise = (up[-1] - up[-13]) / (at[-1] - at[-13])              # brighter than that: goes on like this
            to = np.where(at + by > at[-1], up[-1] + rise * (at + by - at[-1]), np.interp(at + by, at, up))
            gain = np.interp(np.log2(np.maximum(cal_light(own[..., c]), 1e-6)), up + np.arange(n) * 1e-7, to - up)
            out[..., c] = cal_code(cal_light(cells[..., c]) * 2.0 ** np.clip(gain, -3.0, 3.0))
        return np.where(cells > 0.985, cells, np.minimum(out, 1.0))


class ChartReader:
    """Reads one phase of the chart from picture after picture. A calm world is done in half a second.
    Film grain, flicker and things passing by are averaged out, for as long as that takes. Exposure that is
    still adapting is waited for."""
    SPAN, EACH = 0.4, 4             # seconds the readings have to cover; how often to look again
    WINDOW = 120                    # the newest readings, at most
    CALM, GOOD, FAIR = 1.5 / 255, 3.0 / 255, 5.0 / 255

    def __init__(self):
        self.got, self.count = [], 0            # (time, cells)
        self.slack = 1.0                        # more = allowed to differ more (a world that changes meanwhile)
        self.off = self.drift = 0.0             # the last look: how far its two halves differ, and the general trend

    def add(self, t, cells):
        """The cells once they're sure enough, else None."""
        self.got = self.got[1 - self.WINDOW:] + [(t, cells)]
        self.count += 1
        new = [c for _, c in self.got[-4:]]
        first = next((c for at, c in reversed(self.got) if t - at >= self.SPAN), None)
        if first is None or len(self.got) < 4:
            return None
        if (max(np.percentile(np.abs(c - cells), 99.5) for c in new) <= self.slack * 2.5 / 255 and
                np.percentile(np.abs(first - cells), 95) <= self.slack * self.CALM):
            return np.mean(new, axis=0)
        return self.settled(self.GOOD) if self.count >= 12 and self.count % self.EACH == 0 else None

    @staticmethod
    def middle(stack):
        """Per cell the mean of the middle half: what passes by or flashes doesn't count."""
        n = len(stack)
        return np.sort(stack, axis=0)[n // 4:n - n // 4].mean(axis=0)

    def settled(self, limit):
        """The newest two thirds of the readings (what came before may still have been adapting), if
        their first and second half agree: grain evens out, a drift doesn't."""
        use = np.stack([c for _, c in self.got[len(self.got) // 3:]])
        a, b = self.middle(use[:len(use) // 2]), self.middle(use[len(use) // 2:])
        lit = (a.max(axis=2) > 0.1) & (a.min(axis=2) < 0.95)
        self.off = float(np.percentile(np.abs(a - b), 95))
        self.drift = float(np.median((b - a)[lit])) if lit.any() else 0.0
        return self.middle(use) if self.off <= self.slack * limit and abs(self.drift) <= self.slack * 0.7 / 255 else None

    def last(self):
        """Out of time: what there is, if it's fair."""
        return self.settled(self.FAIR) if len(self.got) >= 8 else None

    def trouble(self):
        if len(self.got) < 8:
            return ("Too few pictures of the chart came in to read it. Is VRChat's frame rate very low, or was the "
                    "camera closed?")
        if abs(self.drift) > 0.7 / 255:
            return (f"The world's brightness kept changing while the chart was up (by {abs(self.drift) * 255:.0f} levels), "
                    "so it couldn't be read. Try again where the light stays the same.")
        return (f"The chart flickered too much to be read (by {self.off * 255:.0f} levels). Is something moving in front "
                "of it, or does this world have strong film grain?")


class WorldFix(QtCore.QObject):
    """World Colors: runs the chart, keeps what each world does to colors, and has LensFX correct the
    picture before the world's grading, so photos, prints and the preview are neutral."""
    changed = QtCore.Signal()                   # text or state for the window
    result = QtCore.Signal(object, object)      # from the helper threads: what, value
    # The calibration: step, the chart's phase, how many stops darker the chart is drawn, the camera's Exposure.
    # Its light in the scene stays the same (but for "dark"), so Exposure makes the difference, and what the world
    # changes by itself (WorldSwing), which is measured and taken out.
    STEPS = (("base", 1, 0, 0), ("flat", 3, 0, 0), ("low", 4, 0, -3), ("bright", 2, 0, -3), ("dark", 1, 2, 2),
             ("again", 4, 0, 0))
    # The same with Exposure Correction off: everything at your own Exposure, for that one only.
    ONE = (("base", 1, 0, 0), ("flat", 3, 0, 0), ("bright", 2, 0, 0), ("again", 4, 0, 0))
    SHOW = 6                                    # the chart for other people, with the correction
    PHASE_S, SETTLE_S, READ_S = 5.0, 0.15, 9.0  # until the chart shows; left out; for reading it at most
    NEAR, FAR = 0.12, 0.6                       # stops an Exposure may be off: right away; after FOLLOW_S, then it's allowed for
    SWING, AGREE, ODD_S = 0.05, 0.2, 0.3        # the world's own changes: from how many stops; how sure; how long to look
    FOLLOW_S, GUARD_S = 1.2, 1.0                # GUARD_S = VRChat's late reports of our own Exposure steps don't count
    FINE = 20                                   # corrections are worked out for Exposures in steps of 1/20 stop

    def __init__(self, ctl):
        super().__init__(ctl)
        self.ctl, self.note = ctl, ""
        self.world, self.name = "", ""          # where you are, as VRChat's log says
        self.known, self.colors = self.load(), {}
        self.phase, self.cells, self.reader, self.seen_t = 0, {}, ChartReader(), 0.0      # phase = step, from 1
        self.plan, self.stops, self.guard, self.back_due = [], {}, 0.0, False
        self.meter, self.swings, self.now, self.again = None, {}, 0.0, False         # the world's own brightness
        self.single, self.shift = False, 0.0                    # ONE, and at which Exposure
        self.fits, self.wanted, self.fitting, self.last = {}, None, False, None     # corrections by world and Exposure
        self.keep = QtCore.QTimer(self)                         # OSC messages can get lost
        self.keep.setInterval(400)
        self.keep.timeout.connect(self.send_step)
        self.showing = False                    # Show Calibration Chart
        self.busy = False
        self.lock = threading.Lock()
        self.timer = QtCore.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.on_timeout)
        self.result.connect(self.on_result)
        self.log = WorldLog(lambda *w: self.result.emit("world", w))
        self.log.start()

    # ---- settings and storage
    @property
    def on(self):
        s = self.ctl.app_settings
        return bool(s.get("world_on", s.get("world_mode") != "off"))         # world_mode: Builds 97-100

    @property
    def every(self):
        """Exposure Correction: does the correction follow the camera's Exposure?"""
        return bool(self.ctl.app_settings.get("world_every_exposure", True))

    @property
    def strength(self):
        return clamp(float(self.ctl.app_settings.get("world_strength", 100)) / 100.0, 0.0, 1.0)

    @staticmethod
    def load():
        try:
            with open(WORLD_COLORS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {k: v for k, v in data.items() if len(v["fix"]) == 48 and v["map"]}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return {}

    def save(self):
        try:
            with open(WORLD_COLORS_FILE + ".part", "w", encoding="utf-8") as f:
                json.dump({k: v for k, v in self.known.items() if k}, f)      # "" = a world without a name
            os.replace(WORLD_COLORS_FILE + ".part", WORLD_COLORS_FILE)
        except OSError as e:
            self.say(f"Couldn't keep the calibration for next time ({e}).")

    def colors_for(self, world):
        """The world's WorldColors, or None if it isn't calibrated. From any thread."""
        with self.lock:
            entry = self.known.get(world)
            if entry is None:
                return None
            if world not in self.colors:
                if entry.get("light"):
                    self.colors[world] = WorldLight.unpack(entry["light"], entry.get("dark", ""))
                else:                           # before Build 139: only for the Exposure it was made at
                    raw = np.frombuffer(base64.b64decode(entry["map"]), "<u2").reshape(17, 17, 17, 3)
                    self.colors[world] = WorldColors(raw / 65535.0)
            return self.colors[world]

    # ---- the correction for the camera's Exposure
    def exposure(self):
        return round(float(self.ctl.rows[EXPOSURE.addr].wire()) * self.FINE) / self.FINE

    def aim(self):
        """(WorldColors, the 48 numbers) for this world at the camera's Exposure. While those are being worked out:
        the ones before, or None. None for a world that isn't calibrated as well."""
        entry, colors = self.known.get(self.world), self.colors_for(self.world)
        if entry is None:
            return None
        if not isinstance(colors, WorldLight):
            return colors, entry["fix"]
        key = (self.world, entry["when"], self.exposure() if self.every else entry.get("ev", 0.0))
        if key in self.fits:
            self.last = key
            return self.fits[key]
        self.wanted = (key, colors)
        if not self.fitting:
            self.fitting = True
            threading.Thread(target=self.fit, args=self.wanted, daemon=True).start()
        return self.fits.get(self.last) if self.last and self.last[:2] == key[:2] else None

    def fit(self, key, light):
        """(Helper thread, about 0.2 s.)"""
        try:
            colors = light.at(key[2])
            self.result.emit("fit", (key, (colors, colors.camera_fit()[0].tolist())))
        except Exception as e:                  # noqa: BLE001  (report, don't hang)
            self.result.emit("no fit", str(e))

    def on_exposure(self):
        """The camera's Exposure changed."""
        if self.known.get(self.world) and self.on and self.every and not self.phase:
            self.send()

    def say(self, text):
        self.note = text
        self.changed.emit()

    # ---- the correction in the camera
    def send(self, phase=None):
        c = self.ctl.client
        if phase is not None:
            c.send_message(CAL_ADDR, phase / 8.0)
            return
        aim = self.aim() if self.on else None
        if aim is not None:
            for k, v in enumerate(aim[1]):
                c.send_message(f"{P}WF{k:02d}", clamp((v + 2) / 4 if k < 12 else v / 2.4, 0.0, 1.0))
        c.send_message(P + "WorldFix", self.strength if aim is not None else 0.0)

    def apply(self):
        self.send()
        QtCore.QTimer.singleShot(1000, self.send)       # OSC messages can get lost: once more
        self.changed.emit()

    def set_on(self, on):
        self.ctl.app_settings["world_on"] = bool(on)
        if not on:
            self.stop_chart()
        self.apply()

    def set_every(self, on):
        """Exposure Correction. Off: the correction stays as it is for the Exposure you have now."""
        self.ctl.app_settings["world_every_exposure"] = bool(on)
        self.ctl.write_settings()
        entry = self.known.get(self.world)
        if entry and entry.get("light") and not on:
            entry["ev"] = self.exposure()
            self.save()
        self.apply()

    def set_strength(self, percent):
        self.ctl.app_settings["world_strength"] = int(percent)
        if self.on and self.aim() is not None:
            self.ctl.client.send_message(P + "WorldFix", self.strength)

    def reset(self):
        """Reset Grading: forgets this world's calibration."""
        if self.phase or self.busy:
            return
        with self.lock:
            known = self.known.pop(self.world, None)
            self.colors.pop(self.world, None)
        if known is None:
            return
        self.note = ""
        self.save()
        self.apply()

    def shut(self):
        self.stop_chart()
        self.show_chart(False)
        self.ctl.client.send_message(P + "WorldFix", 0.0)
        self.log.quit.set()

    def ungraded(self, rgb, exposure=None):
        """A color picked from the raw picture (light), as LensFX's white balance should see it: with the
        correction on, the world's own cast is already taken care of. exposure: if it was picked at another one."""
        colors = self.colors_for(self.world) if self.on else None
        if isinstance(colors, WorldLight):
            entry = self.known[self.world]
            key = (self.world, entry["when"], entry.get("ev", 0.0) if not self.every else
                   self.exposure() if exposure is None else exposure)
            colors = self.fits[key][0] if key in self.fits else colors.at(key[2])
        if colors is None or colors.untouched:
            return rgb
        seen = np.clip(cal_code(np.array([rgb])), 0, 1)
        with self.lock:
            if not hasattr(colors, "start"):
                colors.start_table()
        code = np.interp(colors.solve(seen.astype(np.float32)) * 16, np.arange(17), CAL_CODES)
        return [float(v) for v in cal_light(seen + (code - seen) * self.strength)[0]]

    # ---- the chart
    def receiver(self):
        mon = self.ctl.spout_window
        return mon.thread if mon is not None else None

    def hold(self, on):
        rx, mon = self.receiver(), self.ctl.spout_window
        if rx is not None:
            rx.chart_want = on
            rx.chart_fast = on
            mon.pre.quiet_until = time.time() + (120.0 if on else 0.6)      # Pre-Capture leaves the chart out

    def start(self):
        if self.receiver() is None or self.busy or self.phase or self.ctl.reading_light():
            return
        if not self.ctl.spout_window.wb_busy:
            self.ctl.spout_window.wb_pick.setChecked(False)      # it bypasses LensFX, chart included
        self.cells, self.stops, self.start_world = {}, {}, (self.world, self.name)
        self.single = not self.every
        self.shift = float(self.ctl.rows[EXPOSURE.addr].wire()) if self.single else 0.0
        self.plan, self.began = list(self.ONE if self.single else self.STEPS), time.monotonic()
        self.meter, self.swings, self.now, self.again = None, {}, 0.0, False
        self.hold(True)
        self.ctl.hold_exposure()                # what VRChat reports from here on isn't yours
        self.ctl.app_settings["exposure_back"] = float(self.ctl.rows[EXPOSURE.addr].wire())
        self.ctl.write_settings()               # should the app end in the middle
        self.next_step(1)

    def next_step(self, n):
        """Step n of the plan, from 1."""
        self.phase, self.reader, self.seen_t, self.right_t, self.odd_t = n, ChartReader(), 0.0, 0.0, 0.0
        self.off, self.start_at, self.step_t, self.wild = 0.0, None, time.time(), False
        if self.plan[n - 1][0] not in ("base", "again"):
            self.reader.SPAN = 0.2              # the first and the last one see to it that nothing drifts
        self.send_step()
        self.keep.start()
        self.timer.start(int(self.PHASE_S * 1000))
        self.say(f"Showing the color chart ({n} of {len(self.plan)}). " +
                 ("" if self.single else "Exposure changes by itself for a moment. ") + "Don't take a photo yet…")

    def send_step(self):
        if not self.phase:
            self.keep.stop()
            return
        _name, chart, darker, exposure = self.plan[self.phase - 1]
        self.ctl.client.send_message(CAM_EXPOSURE_ADDR, exposure_to_match_wire(darker + self.shift))
        self.ctl.send_exposure(exposure + self.shift)
        self.send(chart)

    def steering(self):
        """Is the camera's Exposure ours right now, not yours?"""
        return self.phase > 0 or time.time() < self.guard

    def give_back(self):
        """Your own Exposure again, whatever happened."""
        if self.phase:
            return
        self.back_due = self.ctl.camera_mode == 0       # VRChat only takes it while the camera is open
        ev = float(self.ctl.rows[EXPOSURE.addr].wire())
        self.ctl.restore_exposure(ev)
        self.ctl.client.send_message(CAM_EXPOSURE_ADDR, exposure_to_match_wire(ev))
        if not self.back_due and self.ctl.app_settings.pop("exposure_back", None) is not None:
            self.ctl.write_settings()

    def on_camera(self, opened):
        """The camera was opened or closed."""
        if not opened and self.phase:
            self.stop_chart()
            self.say("The camera was closed, so the calibration stopped. Your Exposure comes back when you open it.")
        elif opened and self.back_due:
            for delay in self.ctl.PRINT_RETRY_MS:       # VRChat can ignore what comes while it's opening
                QtCore.QTimer.singleShot(delay, self.give_back)

    def after_crash(self):
        """The app ended in the middle of a calibration: put the Exposure back that you had."""
        ev = self.ctl.app_settings.get("exposure_back")
        if ev is None or self.phase:
            return
        row = self.ctl.rows[EXPOSURE.addr]
        row.set_wire(float(ev))
        self.give_back()

    def rest(self):
        """What the camera shows while nothing is being measured: the chart for others, or none (0)."""
        return self.SHOW if self.showing else 0

    def show_chart(self, on):
        """Show Calibration Chart. A measurement takes the camera over for a moment; the chart comes back after it."""
        if bool(on) == self.showing:
            return
        self.showing = bool(on)
        self.send_rest()
        QtCore.QTimer.singleShot(700, self.send_rest)       # OSC messages can get lost: once more
        self.changed.emit()

    def send_rest(self):
        if not (self.phase or self.ctl.reading_light()):
            self.send(self.rest())

    def stop_chart(self):
        was = self.phase
        self.phase = 0
        self.timer.stop()
        self.keep.stop()
        if was:
            self.send(self.rest())
            self.hold(False)
            self.guard = time.time() + self.GUARD_S
            self.say("")
            self.give_back()
            QtCore.QTimer.singleShot(700, self.give_back)

    def on_timeout(self):
        if self.phase:
            name, seen, right, reader = self.plan[self.phase - 1][0], self.seen_t > 0, self.right_t > 0, self.reader
            cells = reader.last() if right else None
            if cells is not None:
                self.read(cells)
                return
            if name == "dark" and seen:         # it works without this one, only less finely in the shadows
                self.next_step(self.phase + 1)
                return
            off, wild = self.off, self.wild and seen
            self.stop_chart()
            if wild:
                self.say("This world's brightness changed too fast to read the chart, so nothing was changed. Try again, "
                         "or where the light is steadier.")
                return
            if name == "again" and seen and not right:
                self.say(f"This world's brightness kept changing during the calibration (by {abs(off):.1f} stops), "
                         "so it wasn't used. Try again, or where the light stays the same.")
                return
            if self.single and seen and not right:
                self.say(f"The picture's brightness changed during the calibration (by {abs(off):.1f} stops), so nothing was "
                         "changed. Try again, or where the light stays the same.")
                return
            self.say(reader.trouble() if right else
                     f"The picture didn't follow the camera's Exposure ({off:+.1f} stops off), so nothing was changed. "
                     "Is something else changing Exposure, or this world's brightness?" if seen else
                     "The chart didn't show up in the Spout picture. Is VRChat's camera open and streaming, Bypass "
                     "off, and the newest LensFX package on this avatar?")

    def expected(self, name, cells):
        """How many stops the picture is brighter than it should be at this step's Exposure, by what the first
        chart showed. Tells an Exposure that hasn't come through yet, or not at all."""
        base, step = self.cells.get("base"), next(p for p in self.plan if p[0] == name)
        if base is None:
            return 0.0
        rows, cols = slice(34, 48), slice(85, 102)
        if name == "dark":                      # drawn darker: the first chart's grays in between
            r, g, b = cal_index()
            gray = (r == g) & (g == b) & (r >= 0) & (r <= CAL_LDR)
            order = np.argsort(r[gray])
            levels = np.interp(cal_code(cal_light(CAL_CODES[:CAL_LDR + 1]) * 2.0 ** -step[2]), CAL_CODES[:CAL_LDR + 1],
                               np.arange(CAL_LDR + 1.0))
            grays, now = base[gray][order], cells[gray][order]
            want = np.stack([np.interp(levels, np.arange(CAL_LDR + 1.0), grays[:, c]) for c in range(3)], 1)
        elif name in ("low", "again"):
            want, now = base, cells
        else:                                   # only the marker is the same
            want, now = base[rows, cols], cells[rows, cols]
        want = WorldLight.seen(want, -step[3])
        ok = (want > 0.12) & (want < 0.93) & (now < 0.97) & (now > 0.02)
        if name == "low":
            ok &= base < 0.93
        if ok.sum() < 6:
            return 0.0
        return float(np.median(np.log2(cal_light(now[ok]) / cal_light(want[ok]))))

    def on_chart(self, phase, cells):
        """From the receiver: the chart in the newest picture."""
        now = time.time()
        if not self.phase or phase != self.plan[self.phase - 1][1]:
            return
        name = self.plan[self.phase - 1][0]
        if not self.seen_t:
            self.seen_t = now
        if name == "base" and self.meter is None:
            self.meter = WorldSwing(cells)
        self.off = off = self.expected(name, cells) if name != "base" else 0.0
        if name == "flat" and not (self.again or self.single) and abs(off) > 0.15 and abs(off + self.ctl.app_settings.get(
                "exposure_back", 0.0)) < 0.15:
            self.again, self.meter, self.now = True, None, 0.0          # Exposure came through only after the first chart
            self.next_step(1)
            return
        found = self.world_swing(name, cells)
        if name == "base" and (found is None or abs(found - self.now) > 0.3):
            self.meter, self.now = WorldSwing(cells), 0.0               # a jump: Exposure came through just now
            self.reader.got, self.start_at, self.right_t, found = [], None, 0.0, 0.0
            self.wild = now - self.step_t > 2.0
        if name in ("base", "flat"):
            near = True
        else:
            near = abs(off) < (2 * self.NEAR if name == "dark" else self.NEAR)
            if near and found is None and max(map(abs, self.swings.values()), default=0.0) >= self.SWING:
                near = False                    # by chance: this world does change
        if not near:                            # not there yet, or a little off: then it has to stay so
            self.odd_t = self.odd_t or now
            if found is None or now - self.odd_t < self.ODD_S:
                if (abs(off) > self.FAR or name == "dark" or now - self.odd_t < self.FOLLOW_S or found is not None):
                    self.right_t = 0.0
                    if name == "dark" and now - self.odd_t > self.FOLLOW_S:
                        self.on_timeout()
                    return
        else:
            self.odd_t = 0.0
        if not self.right_t:
            self.right_t = now
            span = self.reader.SPAN
            self.reader = ChartReader()
            self.reader.SPAN = span
            left = self.step_t + self.PHASE_S + self.READ_S - now       # (also if it starts over again and again)
            self.timer.start(int(clamp(left, 0.0, self.READ_S) * 1000))
        if now - self.right_t < self.SETTLE_S:
            return
        if found is None and self.start_at:
            return
        if found is not None:                   # every picture at the brightness of this step's first one
            self.now = found
            if self.start_at is None:
                self.start_at = found if abs(found) >= self.SWING else 0.0
            by = self.start_at - found
            if abs(by) > 0.35:                  # too far for that: from here instead
                self.reader.got, self.start_at, by, self.wild = [], found, 0.0, True
            if abs(by) > 0.1:
                self.reader.slack = 2.5
            if abs(by) > 0.02:
                cells = self.meter.moved(cells, self.plan[self.phase - 1][3], by - 0.02 * (1 if by > 0 else -1))
        cells = self.reader.add(now, cells)
        if cells is not None:
            self.read(cells)

    def world_swing(self, name, cells):
        """How much brighter the world has made itself since the first chart (stops). None: can't be told, or this
        picture is still at the Exposure of the step before."""
        _name, _chart, darker, exposure = self.plan[self.phase - 1]
        grays = name in ("base", "low", "dark", "again")
        got = self.meter.swing(cells, darker, exposure, grays)
        if got is None or got[1] > self.AGREE:
            return None
        if self.phase > 1 and exposure != self.plan[self.phase - 2][3]:
            before = self.meter.swing(cells, darker, self.plan[self.phase - 2][3], grays)
            if before is not None and abs(before[0] - self.now) <= abs(got[0] - self.now):
                return None
            if abs(got[0] - self.now) > 1.2:
                return None
        return got[0]

    def read(self, cells):
        """One phase is done: on to the next, or work out the correction."""
        name, _chart, _darker, exposure = self.plan[self.phase - 1]
        self.cells[name] = cells
        if name == "base":                      # all the others count from here
            self.meter = WorldSwing(cells)      # (steadier than a single picture)
            self.now, self.start_at = self.now - (self.start_at or 0.0), 0.0
        swing = self.swings[name] = self.start_at or 0.0
        self.stops[name] = (exposure if swing else self.stops.get("low", exposure) if name == "bright" else      # (the same Exposure)
                            exposure + (self.expected(name, cells) if name == "low" else 0.0))
        if self.phase < len(self.plan):
            self.next_step(self.phase + 1)
            return
        took = time.monotonic() - self.began
        self.stop_chart()
        again, base = self.cells["again"], self.cells["base"]
        if swing:                               # at another brightness: do the grays fit?
            again, base = self.meter.moved(again, 0, -swing)[self.meter.gray], base[self.meter.gray]
            clear = (base < 0.9) & (again < 0.9)
            again, base = again[clear], base[clear]
        drift = 255 * float(np.percentile(np.abs(again - base), 95))
        if drift > (12 if swing else 5):
            self.say(f"This world kept changing its colors or exposure during the calibration (by {drift:.0f} levels), "
                     "so it wasn't used. Try again, or where the light stays the same.")
            return
        self.busy = True
        self.say("Working out the correction…")
        world, cells, stops, swings = self.start_world, self.cells, self.stops, self.swings
        single, ev = self.single, self.shift if self.single else self.exposure()
        if single:                              # no darker pictures: white is where your Exposure has it
            cells, stops = dict(cells, low=cells["base"]), dict(stops, low=0.0)
        swung = max(swings.values()) - min(swings.values())
        adapts = self.exposure_shift(cells) if swung < self.SWING else 0.0

        def work():
            try:
                whole = WorldLight.measure(cells, stops, swings)
                w = whole.at(0.0)               # (single: at yours, everything is relative to it) "fix" and "map" = at Exposure 0, for older versions of this app
                fix, off = w.camera_fit()
                light, dark = ("", "") if single else whole.pack()
                entry = {"name": world[1], "when": time.time(), "change": w.change, "dim": whole.dim, "off": off,
                         "adapts": adapts, "took": round(took, 1), "stops": {k: round(v, 3) for k, v in stops.items()},
                         "swings": {k: round(v, 3) for k, v in swings.items()}, "swung": round(swung, 2),
                         "light": light, "dark": dark, "ev": round(ev, 2),
                         "fix": [round(float(v), 5) for v in fix],
                         "map": base64.b64encode(np.rint(w.map * 65535).astype("<u2").tobytes()).decode()}
                self.result.emit("done", (world[0], entry))
            except Exception as e:              # noqa: BLE001  (odd readings: report, don't hang)
                self.result.emit("failed", str(e))
        threading.Thread(target=work, daemon=True).start()

    @staticmethod
    def exposure_shift(cells):
        """Levels the marker's cells (the same in every phase) differ between phases: a world with automatic
        exposure shows darker charts brighter."""
        marks = {k: cells[k][34:48, 85:102] for k in ("base", "flat", "low", "bright")}
        off = [float(np.median(np.abs(marks[a] - marks[b]))) for a, b in (("base", "flat"), ("low", "bright"))]
        return 255 * max(off[0], (1.0 if cells["low"] is cells["base"] else 2.2) * off[1])      # (usually 3 stops darker)

    def on_result(self, what, value):
        if what == "world":
            if value[0] != self.world:
                self.world, self.name = value
                self.stop_chart()
                self.show_chart(False)
                self.note = ""
                self.apply()
            else:
                self.name = value[1]
                self.changed.emit()
        elif what == "fit":
            key, aim = value
            self.fitting = False
            if len(self.fits) > 60:
                self.fits.clear()
            self.fits[key] = aim
            if self.phase == 0:
                self.send()                     # (goes on with the next one if Exposure moved on)
            self.changed.emit()
        elif what == "no fit":
            self.fitting = False
            self.say(f"The correction for this Exposure couldn't be worked out ({value}).")
        elif what == "failed":
            self.busy = False
            self.say(f"The calibration didn't work ({value}).")
        elif what == "done":
            self.busy = False
            wid, entry = value
            with self.lock:
                self.known[wid] = entry
                self.colors.pop(wid, None)
            self.note = ""
            if entry["change"] < 2.5:
                self.note = "This world doesn't change colors, so there's nothing to correct."
            elif entry.get("swung", 0.0) >= 0.15:
                self.note = (f"This world changes its own brightness (by {entry['swung']:.1f} stops during the calibration). "
                             "That was taken out, so colors fit. Pictures still get brighter and darker with the world.")
            elif entry["adapts"] > 6:
                self.note = ("This world adjusts its exposure to what the camera sees, so colors are corrected only "
                             "roughly.")
            elif entry["dim"] < 0.93:
                self.note = "This world also darkens the edges (vignette); that part isn't corrected."
            self.save()
            self.apply()

    def readout(self):
        """What the correction does here at the current Strength (WorldColors.readout), None = nothing to show."""
        aim = self.aim()
        if aim is None or aim[0].untouched:
            return None
        return aim[0].readout(aim[1], self.strength)

    def status(self):
        """The line under the buttons."""
        where = self.name or ("this world" if self.world else "")
        entry = self.known.get(self.world)
        if self.phase or self.busy:
            return self.note
        if entry is None:
            text = f"{where}: not calibrated yet." if where else "Not calibrated yet."
        else:
            when = time.strftime("%b %d, %H:%M", time.localtime(entry["when"]))
            ev = f"{entry['ev'] + 0.0:+.1f}".replace("-", "\u2212") if "ev" in entry else ""
            only = bool(ev) and not (self.every and entry.get("light"))
            text = f"{where or 'This world'}: calibrated {when}{f', for Exposure {ev} only' if only else ''}. "
            text += "Photos, prints and the preview are corrected in the camera."
            if ev and self.every and only:
                text += "\nPress Neutralize World Grading once more, and it fits every Exposure."
            elif not ev and not entry.get("light") and self.every:
                text += ("\nThis calibration is from an older version and only fits the Exposure it was made at. Press "
                         "Neutralize World Grading once more, and it fits every Exposure.")
        return f"{text}\n{self.note}" if self.note else text


CARD_PHASE = 5


def card_decode(cells):
    """The light on LensFX's gray card from the chart's cells (phase 5): (red, green, blue) as light,
    None = the chart is fine but the card isn't in the picture, False = not readable."""
    marks, tile = cal_marks()[:14], cells[34:51, 85:102].mean(axis=2)[:14]
    mid = (tile[marks].mean() + tile[~marks].mean()) / 2
    gray = cells.mean(axis=2)
    bits = np.zeros(64)
    for k in range(16):                                     # 4 tiles hold it all, 4 times over
        y, x = k // 6 * 17, k % 6 * 17
        bits[k % 4 * 16:k % 4 * 16 + 16] += gray[y:y + 16, x:x + 16].reshape(4, 4, 4, 4).mean(axis=(1, 3)).ravel()
    word = sum(1 << n for n in range(64) if bits[n] / 4 > mid)
    data = word.to_bytes(8, "little")
    if (sum(data[:7]) + 90) & 255 != data[7] or data[6] >> 1 != 42:
        return False
    if not data[6] & 1:
        return None
    return [2.0 ** (v / 65535 * 24 - 16) for v in struct.unpack("<3H", data[:6])]


class GrayCard(QtCore.QObject):
    """Auto WB at Head, white balance from LensFX's gray card: the card is lit by the world at your head,
    LensFX sends the color of that light over its chart, and Temperature and Tint are set so the card is gray."""
    changed = QtCore.Signal()
    WAIT_S, AGREE = 4.0, 3

    def __init__(self, ctl):
        super().__init__(ctl)
        self.ctl, self.note = ctl, ""
        self.on = False
        self.got, self.seen, self.missing = [], False, False
        self.timer = QtCore.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.on_timeout)

    def say(self, text):
        self.note = text
        self.changed.emit()

    def measure(self):
        fix, mon = self.ctl.world_fix, self.ctl.spout_window
        if self.ctl.reading_light() or mon is None or mon.wb_busy or fix.phase:
            return
        mon.wb_pick.setChecked(False)
        self.on, self.got, self.seen, self.missing = True, [], False, False
        fix.hold(True)
        self.send(1)
        QtCore.QTimer.singleShot(700, lambda: self.on and self.send(1))      # OSC messages can get lost
        self.timer.start(int(self.WAIT_S * 1000))
        self.say("Reading the light at your head…")

    def send(self, on):
        self.ctl.client.send_message(CAL_ADDR, (CARD_PHASE if on else self.ctl.world_fix.rest()) / 8.0)

    def stop(self):
        if self.on:
            self.on = False
            self.timer.stop()
            self.send(0)
            QtCore.QTimer.singleShot(400, self.send_off)
            self.ctl.world_fix.hold(False)

    def send_off(self):
        """Once more, unless a chart is wanted again by now."""
        fix = self.ctl.world_fix
        if not (self.ctl.reading_light() or fix.phase):
            self.send(0)

    def on_chart(self, phase, cells):
        if not self.on or phase != CARD_PHASE:
            return
        self.seen = True
        light = card_decode(cells)
        if light is False:
            return
        self.missing = light is None
        if light is None:
            self.got = []
            return
        self.got = self.got[1 - self.AGREE:] + [light]
        g = np.log2(self.got)
        if len(g) == self.AGREE and np.ptp(g - g.mean(axis=1, keepdims=True), axis=0).max() < 0.06:     # one color
            self.done([float(v) for v in 2.0 ** g.mean(axis=0)])

    def done(self, light):
        self.stop()
        lum = sum(v * w for v, w in zip(light, WB_LUMA))
        if lum < 2e-4:
            self.say("It's too dark at your head. Try a place with some light.")
            return
        if min(light) < 0.004 * lum:
            self.say("The light at your head is a single pure color, so it can't be balanced.")
            return
        kelvin, tint, extra, clamped = solve_wide_balance(light)
        self.ctl.apply_wb(kelvin, tint, extra)
        self.say(f"White balance at your head: {self.ctl.wb_text()}" +
                 (" (at the limit: the light is too strongly colored to balance fully)" if clamped else ""))

    def on_timeout(self):
        flicker, missing, seen = len(self.got) > 0, self.missing, self.seen
        self.stop()
        if flicker:
            self.say("The light at your head keeps changing color. Try again when it's steady.")
        elif missing:
            self.say("Your head isn't in the picture. That's where the light is read: point the camera at yourself "
                     "and try again.")
        elif seen:
            self.say("The reading didn't come through. Try a higher stream resolution.")
        else:
            self.say("LensFX didn't show the reading. Is VRChat's camera open and streaming, Bypass off, "
                     "and the newest LensFX package on this avatar?")

    def forget(self):
        """Another avatar, or the same one reloaded."""
        self.stop()
        self.say("")

    def shut(self):
        self.stop()


FOCUS_PHASE, FOCUS_SPOTS = 7, 105


def focus_decode(cells):
    """What LensFX sends in phase 7 (see FocusBit in the shader), or None if it can't be read: the light's level,
    the focus distance, where the light should aim and stand, where it was told to, and 105 spots around the
    focus point: rgb (light) and kind (3 in focus, 1 close to it, 0 neither)."""
    marks, tile = cal_marks()[:14], cells[34:51, 85:102].mean(axis=2)[:14]
    mid = (tile[marks].mean() + tile[~marks].mean()) / 2
    bit = (cells.mean(axis=2) > mid).reshape(3, 17, 6, 17).transpose(0, 2, 1, 3).reshape(18, 289)
    raw = np.packbits(bit[15:17].ravel()[:480], bitorder="little").tobytes()
    words, total = struct.unpack("<15I", raw), 0
    for w in words[:14]:
        total = (total * 31 + w) & 0xFFFFFFFF
    if words[0] & 255 != 0xA7 or total != words[14]:
        return None
    place = np.array(struct.unpack("<13f", raw[4:56]))
    if not np.isfinite(place).all():
        return None
    s = bit[:15, :287].reshape(FOCUS_SPOTS, 41)
    num = lambda a, n: s[:, a:a + n] @ (1 << np.arange(n))
    v, kind, check = np.stack([num(0, 12), num(12, 12), num(24, 12)], 1), num(36, 2), num(38, 3)
    kind = np.where((v @ [1, 3, 5] + kind + 1) % 7 == check, kind, 0)
    return {"depth": bool(words[0] >> 8 & 1), "af": bool(words[0] >> 9 & 1), "level": (words[0] >> 16) / 65535,
            "dist": place[0], "aim": place[1:4], "stand": place[4:7], "told": place[7:13],
            "rgb": np.where(v > 0, 2.0 ** (v / 4095 * 24 - 16), 0.0), "kind": kind}


def wmedian(v, w):
    """Weighted median."""
    order = np.argsort(v)
    at = np.cumsum(w[order])
    return float(v[order][np.searchsorted(at, 0.5 * at[-1])])


def focus_light(off, lit, adding=None):
    """The color of the world's light on some spots, from what they look like without the private white light
    (spots x 3) and with it at rising levels (levels x spots x 3).

    Most materials add the lights up: the white light alone is lit - off. But lilToon, as it comes, shows only the
    stronger of two lights in each channel, so there the white light alone is lit itself. Both also stop at a
    limit. Each spot is explained both ways over all levels, and the better way counts. Then
    off / (white light alone) is the world's light, whatever the spot's own color.

    adding: which way it is where the readings can't tell (None = find out).

    Returns (log2 of red and blue against green, spread (stops), spots used, share that adds up) or None."""
    err = 0.007 * np.abs(off) + 1e-5                                    # steps of the readings, and a little noise
    top = lit[-1]
    # adding up: every level's gain has the same color
    gain = lit - off
    u, sv, vt = np.linalg.svd((gain / np.maximum(off, 1e-5)).transpose(1, 0, 2), full_matrices=False)
    model = off + (u[:, :, 0] * sv[:, :1]).T[:, :, None] * vt[None, :, 0] * np.maximum(off, 1e-5)
    miss_a = (np.abs(model - lit) / (err + 0.007 * lit)).max(axis=2).mean(axis=0)
    white_a = gain[-1]
    ok_a = white_a > 6 * err + 0.03 * off
    # the stronger light: channels follow the white light once it's the stronger one
    up = lit > off * 1.03 + 3e-5
    flat = (np.abs(lit[-1] - lit[-2]) <= 0.02 * top + 2e-5).all(axis=1)
    white_m = top
    share = np.where(up, lit / np.maximum(top, 1e-6), np.nan)
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        h = np.nanmean(share, axis=2)
    h = np.where(np.isnan(h), 0.0, h)
    model = np.maximum(off, top * h[:, :, None])
    miss_m = (np.abs(model - lit) / (err + 0.007 * lit)).max(axis=2).mean(axis=0)
    ok_m = (up[-1] | (flat & up[-1].any(axis=1))[:, None])
    seen = up[-1].any(axis=1)                                           # the light changed something here
    if seen.sum() < 6:
        return None
    ratio = np.log((miss_a + 0.3) / (miss_m + 0.3))
    most = float(np.median(ratio[seen]))                                # most of the subject
    if adding is None and abs(most) < 0.3:                              # both ways fit: do they agree?
        ways = [focus_light(off, lit, way) for way in (True, False)]
        if None not in ways and np.abs(ways[0][0] - ways[1][0]).max() > 0.35:
            return None
    if adding is not None:
        adds = adding
    else:
        adds = most < 0 if abs(most) > 0.9 else ok_a[seen].all(axis=1).sum() >= ok_m[seen].all(axis=1).sum()
    pick_a = np.where(np.abs(ratio) > 0.9, ratio < 0, adds)
    miss = np.where(pick_a, miss_a, miss_m)
    white = np.where(pick_a[:, None], white_a, white_m)
    ok = np.where(pick_a[:, None], ok_a, ok_m) & (off > 5e-5) & (white > 2e-5)
    use = seen & ok.all(axis=1) & (miss < 8)
    if use.sum() < 6:
        return None
    world = np.log2(off[use] / white[use])
    tint = world[:, [0, 2]] - world[:, [1]]
    sane = (np.abs(tint) < 7).all(axis=1)
    if sane.sum() < 6:
        return None
    tint, weight = tint[sane], (np.minimum(white / (err + 0.02 * off), 40.0).min(axis=1) / (1 + miss))[use][sane]
    mid = np.array([wmedian(tint[:, k], weight) for k in (0, 1)])
    spread = max(1.48 * wmedian(np.abs(tint[:, k] - mid[k]), weight) for k in (0, 1))
    return mid, spread, int(sane.sum()), float(pick_a[use].mean())


class FocusLight(QtCore.QObject):
    """Auto WB at Focus: white balance for whoever is in focus, without anything gray on them. A white spotlight on
    the avatar that only you have switched on blinks at them; how much each spot gains tells its own color, and so
    the color of the world's light on it. LensFX sends the readings over its chart, and where the light has to be."""
    changed = QtCore.Signal()
    SPAN = 4096.0                           # m from the world's origin the light can be placed at (LensFXInstaller.cs)
    HOLD, AHEAD = 2, 2                      # pictures a brightness stays for; how many are sent before they're seen
    STEP_S, WAIT_S = 2.5, 4.0               # longest for the next step / for the first picture, in seconds
    LOW, HIGH = 0.004, 200.0                # how bright: light on the subject, about; 1 = like a full sun
    FULL = 12.0                             # the light's Intensity at level 1
    GUESS = 4.0                             # the first try, against how bright they are
    ENOUGH, BEST, MUCH = 0.6, 2.2, 8.0      # how much brighter it should make them: + 60%, + 220%, + 800%

    def __init__(self, ctl):
        super().__init__(ctl)
        self.ctl, self.note, self.on, self.report = ctl, "", False, None
        self.timer = QtCore.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.on_timeout)
        self.again = QtCore.QTimer(self)    # OSC messages can get lost
        self.again.setInterval(200)
        self.again.timeout.connect(self.send)

    def say(self, text):
        self.note = text
        self.changed.emit()

    def measure(self):
        fix, mon = self.ctl.world_fix, self.ctl.spout_window
        if self.ctl.reading_light() or mon is None or mon.wb_busy or fix.phase:
            return
        mon.wb_pick.setChecked(False)
        self.on, self.seen, self.place, self.level, self.got = True, None, None, 0.0, []
        self.report, self.began = None, time.monotonic()
        self.hist, self.steps, self.slow = [], None, False
        fix.hold(True)
        mon.thread.chart_fast = True
        self.send()
        self.again.start()
        self.timer.start(int(self.WAIT_S * 1000))
        self.say("Looking at what's in focus…")

    @classmethod
    def level_for(cls, bright):
        """The level for a brightness: Unity takes Intensity as a gamma value."""
        return min(bright ** (1 / 2.2) / cls.FULL, 1.0)

    def send(self):
        c = self.ctl.client
        c.send_message(CAL_ADDR, FOCUS_PHASE / 8.0)
        if self.place is not None:
            for k, v in enumerate(self.place):
                c.send_message(f"{P}FL{k}", float((v + self.SPAN) / (2 * self.SPAN)))
        c.send_message(P + "FLLevel", self.level)

    def dark(self):
        """The light off, whatever happened."""
        self.ctl.client.send_message(P + "FLLevel", 0.0)

    def stop(self, note=""):
        if self.on:
            self.on = False
            self.timer.stop()
            self.again.stop()
            self.send_off()
            QtCore.QTimer.singleShot(400, self.send_off)
            self.ctl.world_fix.hold(False)
            if self.ctl.spout_window is not None and self.ctl.spout_window.thread is not None:
                self.ctl.spout_window.thread.chart_fast = False
            self.say(note)

    def send_off(self):
        """(The second time only if no chart is wanted again by now.)"""
        if self.on:
            return
        self.dark()
        if not (self.ctl.reading_light() or self.ctl.world_fix.phase):
            self.ctl.world_fix.send(self.ctl.world_fix.rest())

    def fail(self, text):
        self.stop(text)

    def go(self, bright):
        """Tries a brightness."""
        self.level, self.at, self.got = self.level_for(bright), bright, []
        self.send()
        self.again.start()
        self.timer.start(int(self.STEP_S * 1000))

    def on_chart(self, phase, cells):
        if not self.on or phase != FOCUS_PHASE:
            return
        r = focus_decode(cells)
        self.seen = self.seen or r or False
        if r is None:
            return
        if self.place is None:
            if r["level"] < 3e-5:
                self.find(r)
            return
        if np.abs(r["told"] - self.place).max() > 0.02:
            return                                      # the light isn't there yet
        if abs(math.log2(max(r["dist"], 0.01) / self.dist)) > 0.6:
            self.fail("The focus moved to something else while measuring. Hold the camera still and try again.")
        elif self.steps is not None:
            self.collect(r["level"], r["rgb"][self.use])
        elif abs(r["level"] - self.level) < 3e-5:
            self.got.append(r["rgb"][self.use])
            self.judge(self.got[-1])

    def find(self, r):
        """The first look: what's in focus, and where the light goes."""
        self.got.append(r)
        if (not r["depth"] or (r["kind"] == 3).sum() < 8) and len(self.got) < 12:
            return                                      # the depth and autofocus may need a moment
        if not r["depth"]:
            self.fail("LensFX can't see distances here, so it doesn't know what's in focus.")
            return
        self.use = r["kind"] == 3
        if self.use.sum() < 20:
            self.use = r["kind"] > 0                    # what's about as far away counts too
        if self.use.sum() < 8:
            self.fail("Nothing much is in focus. Focus on your subject first (Pick AF Point, or Focus Distance), and "
                      "get closer if they're small in the picture.")
            return
        self.place, self.dist = np.concatenate([r["aim"], r["stand"]]), r["dist"]
        if np.abs(self.place).max() > self.SPAN - 1:
            self.fail("This is too far from the world's center for the light.")
            return
        self.say(f"Measuring the light at {self.dist:.1f} m…")
        # The first brightness to try, from how bright they are now: as if their lightest spots were white
        self.dark_look = r["rgb"][self.use]
        world = float(np.percentile(self.dark_look.max(axis=1), 90))
        self.go(min(max(self.GUESS * world, self.LOW), self.HIGH))

    def judge(self, lit):
        """Is this the right brightness? When not, the next try jumps to where it should be."""
        off = self.dark_look
        more = (lit - off) / np.maximum(off, 2e-4)
        gain = float(np.median(more.min(axis=1)))       # the channel that gains least
        most = float(np.median(more.max(axis=1)))
        good = self.ENOUGH <= gain <= self.MUCH
        if not good and len(self.got) < 2:
            return                                      # once more, in case the light came a picture late
        at, dim = self.at, [b for b, g, _m in self.hist if g < self.ENOUGH]
        strong = [b for b, g, _m in self.hist if g > self.MUCH]
        capped = [b for b, _g, m in self.hist if b < at and m > 0.1 and abs(most - m) < 0.03 * (1 + m)]
        self.hist.append((at, gain, most))
        jump = self.BEST / gain if gain > 0.03 else 8.0
        if gain > self.MUCH and at > self.LOW and len(self.hist) < 7:
            low = max(dim, default=self.LOW)            # (it's never worse than the brightest that was too dim)
            if at / low > 2:
                self.go(max(at * jump, low if not dim else math.sqrt(low * at)))
                return
        elif gain < self.ENOUGH and at < self.HIGH and not capped and len(self.hist) < 7:
            high = min(strong, default=self.HIGH)
            if high / at > 2 or not strong:
                self.go(min(at * min(jump, 30.0), high if not strong else math.sqrt(high * at)))
                return
        if most < 0.06:
            self.fail("Focused area did not respond to AWB light. Use Manual AWB.")
            return
        levels = [at / 9, at / 3, at]
        if capped:                                      # their shader's limit: some readings at it, and some below
            at = min(at, 3 * min(capped))
            levels = [at / 27, at / 9, at / 3, at]
        self.say(f"Measuring the light at {self.dist:.1f} m with the light at {100 * self.level_for(at):.0f}%…")
        self.series([0.0] + levels + [0.0] + levels + [0.0])

    # ---- the readings: off, dim to bright, twice over, and off again
    def series(self, steps):
        self.steps = steps
        self.pics = [[] for _ in self.steps]
        self.todo, self.hold = list(range(len(self.steps))), self.HOLD * (2 if self.slow else 1)
        self.sent, self.now = -1, -1                    # places in todo: the last one sent, the last one seen
        self.again.start()
        self.next_step()

    def next_step(self):
        """The next brightness goes out before the last one has come back: waiting for each takes most of the time."""
        self.sent, self.since = self.sent + 1, 0
        bright = self.steps[self.todo[self.sent]]
        self.level = self.level_for(bright) if bright else 0.0
        self.ctl.client.send_message(P + "FLLevel", self.level)

    def collect(self, level, rgb):
        """Every picture says at which level it was drawn, so it's clear which reading it belongs to."""
        self.since += 1
        need = 2 + self.slow
        for k in range(max(self.now, 0), self.sent + 1):
            bright = self.steps[self.todo[k]]
            if abs((self.level_for(bright) if bright else 0.0) - level) > 3e-5:
                continue
            if k == self.now < self.sent and self.steps[self.todo[k + 1]] == bright and len(self.pics[self.todo[k]]) >= need:
                continue                                # (the same brightness twice in a row)
            if k > self.now:
                if k > self.now + 1:                    # one never showed: they come too fast for the game
                    self.hold = min(self.hold + 1, 6)
                self.now = k
                self.timer.start(int(self.STEP_S * 1000))
            self.pics[self.todo[k]].append(rgb)
            break
        if self.sent < len(self.todo) - 1:
            if self.since >= self.hold and self.sent - self.now < self.AHEAD:
                self.next_step()
        elif self.now == self.sent and len(self.pics[self.todo[-1]]) >= need:
            missing = [k for k, pics in enumerate(self.pics) if len(pics) < (need if self.slow else 1)]
            if missing:                                 # ask again for these
                for k in missing:
                    self.pics[k] = []
                self.todo, self.sent, self.now = missing, -1, -1
                self.next_step()
            elif not self.slow and self.late():
                self.slow = True
                self.series(self.steps)
            else:
                self.finish()

    def late(self):
        """Does the light itself come a picture later than its level? Then a reading's first picture still shows
        the brightness before it."""
        shares, most = [], 0.0
        for before, pics in zip(self.pics, self.pics[1:]):
            if len(pics) > 1:
                change = pics[-1] - before[-1]
                size = float((change * change).sum())
                # how far back the first picture was towards the brightness before: 1 = all the way, noise alone 0.5
                shares.append((size, float(((pics[-1] - pics[0]) * change).sum()) / max(size, 1e-12)))
                most = max(most, size)
        shares = [share for size, share in shares if size > 0.04 * most]        # (some steps hardly change anything)
        return len(shares) > 2 and float(np.median(shares)) > 0.75

    def finish(self):
        """All readings are there: the world's light, and the white balance for it."""
        self.stop()
        got = [np.mean(pics[self.slow:], axis=0) for pics in self.pics]
        offs, lits = np.stack([rgb for bright, rgb in zip(self.steps, got) if not bright]), {}
        for bright, rgb in zip(self.steps, got):
            if bright:
                lits.setdefault(bright, []).append(rgb)
        levels = sorted(lits)
        off = np.median(offs, axis=0)
        # spots that moved, or whose light flickers
        jump = (np.abs(offs - off) / np.maximum(off, 1e-3)).max(axis=(0, 2))
        change = float(np.median(np.ptp(offs, axis=0) / np.maximum(off, 1e-3)))
        still = jump < 0.05 + 0.5 * change
        if change > 0.12 or still.sum() < 8:
            self.say("Your subject or the light on them kept changing while measuring. Try again when both hold still.")
            return
        both = focus_light(off[still], np.stack([np.mean(lits[b], axis=0)[still] for b in levels]))
        rounds = [both and focus_light(offs[k:k + 2].mean(axis=0)[still], np.stack([lits[b][k][still] for b in levels]),
                                       both[3] > 0.5) for k in (0, 1)]
        if both is None or None in rounds:
            self.say("Your subject's colors don't say enough about the light: they're too dark, too pure, or hardly "
                     "changed by it. Try the AF point on a lighter or less colorful part of them.")
            return
        mid, spread, count, _adds = both
        apart = float(np.abs(rounds[0][0] - rounds[1][0]).max())
        if apart > 0.35 or spread > 1.2:
            self.say(f"The readings didn't agree with each other (off by {max(apart, spread):.1f} EV), so the white balance "
                     "wasn't changed. Different colored lights on your subject, or movement, can cause that.")
            return
        light = [2.0 ** mid[0], 1.0, 2.0 ** mid[1]]
        kelvin, tint, extra, clamped = solve_wide_balance(light)
        self.ctl.apply_wb(kelvin, tint, extra)
        sure = max(apart, 1.25 * spread / math.sqrt(count))
        a, b = off[still].mean(axis=0), np.mean(lits[levels[-1]], axis=0)[still].mean(axis=0)
        self.report = {"off": a, "lit": b, "light": light, "wb": self.ctl.wb_text(), "level": self.level_for(levels[-1]),
                       "spots": count, "of": int(self.use.sum()), "dist": self.dist, "error": sure,
                       "took": time.monotonic() - self.began,
                       "sure": "high" if sure < 0.08 and spread < 0.4 else "medium" if sure < 0.2 else "low"}
        self.say(f"White balance at the focus: {self.ctl.wb_text()}" +
                 (" (at the limit: the light is too strongly colored to balance fully)" if clamped else ""))

    def readings(self):
        """The readings as a small table (rich text), "" = none."""
        r = self.report
        if not r:
            return ""
        top = max(r["lit"].max(), 1e-6)

        def row(name, rgb, scale):
            code = [round(255 * float(np.clip(cal_code(np.array([v / scale]))[0], 0, 1))) for v in rgb]
            nums = "".join(f"<td align=right>&nbsp;&nbsp;{n} {v:.{3 if top > 0.05 else 5}f}</td>" for n, v in zip("RGB", rgb))
            return (f"<tr><td>{name}&nbsp;&nbsp;</td><td bgcolor='#{code[0]:02x}{code[1]:02x}{code[2]:02x}'>"
                    f"&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</td>{nums}</tr>")
        light = np.array(r["light"])
        return ("<table cellspacing=2>" + row("Your light off", r["off"], top) + row("Your light on", r["lit"], top) +
                row("Difference", np.maximum(r["lit"] - r["off"], 0), top) + row("World light", light, light.max()) +
                f"</table>Your light: {100 * r['level']:.0f}%  ·  distance {r['dist']:.1f} m  ·  {r['spots']} of {r['of']} "
                f"spots used  ·  confidence {r['sure']} (± {max(r['error'], 0.01):.2f} EV)  ·  "
                f"{r['took']:.1f} s")

    def on_timeout(self):
        seen, placed = self.seen, self.place is not None
        self.stop()
        if placed:
            self.say("The private light didn't answer. Install the newest LensFX package on this avatar, upload it again, "
                     "and check that VRChat's frame rate isn't very low.")
        elif seen:
            self.say("LensFX couldn't tell what's in focus. Is something in front of the camera?")
        elif seen is False:
            self.say("The reading didn't come through. Try a higher stream resolution.")
        else:
            self.say("LensFX didn't show the reading. Is VRChat's camera open and streaming, Bypass off, "
                     "and the newest LensFX package on this avatar?")

    def forget(self):
        """Another avatar, or the same one reloaded."""
        self.stop()
        self.dark()
        self.report = None
        self.say("")

    def shut(self):
        self.stop()


class CopyEngine:
    """Reads a Spout sender's shared picture through DirectX 12's copy queue.

    SpoutGL reads it with OpenGL, whose work waits in line behind the game's own drawing: with
    VRChat in front, Windows lets VRChat go first, and at 2560x1440 the app got about one picture
    a second. Copies on a copy queue run on the card's separate copy engine, beside the drawing
    (game capture tools such as Looking Glass read the screen this way). The picture is first
    copied to a private one on the card, then to memory, so VRChat has little time to draw into
    it meanwhile. Windows only; anything that fails raises OSError, and the caller goes back to
    SpoutGL."""
    RGBA, BGRA = (27, 28, 29), (87, 90, 91)     # DXGI formats, 8 bits a channel
    LOOK = 0.2                                  # seconds between looks at the sender's details

    def __init__(self):
        if sys.platform != "win32":
            raise OSError("DirectX 12 is only on Windows")
        import ctypes as ct
        from ctypes import wintypes as wt
        self.ct = ct
        U32, U64, P = ct.c_uint32, ct.c_uint64, ct.c_void_p

        def struct(name, *fields):
            return type(name, (ct.Structure,), {"_fields_": list(fields)})
        self.Info = struct("Info", ("handle", U32), ("width", U32), ("height", U32), ("format", U32),
                           ("usage", U32), ("text", ct.c_ubyte * 256), ("partner", U32))
        self.Desc = struct("Desc", ("dimension", U32), ("alignment", U64), ("width", U64), ("height", U32),
                           ("depth", ct.c_uint16), ("mips", ct.c_uint16), ("format", U32), ("samples", U32),
                           ("sample_quality", U32), ("layout", U32), ("flags", U32))
        self.Heap = struct("Heap", ("type", U32), ("page", U32), ("pool", U32), ("made", U32), ("seen", U32))
        self.QueueDesc = struct("QueueDesc", ("type", U32), ("priority", ct.c_int32), ("flags", U32), ("node", U32))
        self.Footprint = struct("Footprint", ("offset", U64), ("format", U32), ("width", U32), ("height", U32),
                                ("depth", U32), ("pitch", U32))
        self.Place = struct("Place", ("resource", P), ("type", U32), ("footprint", self.Footprint))
        self.Barrier = struct("Barrier", ("type", U32), ("flags", U32), ("resource", P), ("sub", U32),
                              ("before", U32), ("after", U32))
        self.GUID = struct("GUID", ("a", U32), ("b", ct.c_uint16), ("c", ct.c_uint16), ("d", ct.c_ubyte * 8))
        self.k32 = k32 = ct.WinDLL("kernel32")
        k32.OpenFileMappingA.argtypes, k32.OpenFileMappingA.restype = [wt.DWORD, wt.BOOL, ct.c_char_p], P
        k32.MapViewOfFile.argtypes, k32.MapViewOfFile.restype = [P, wt.DWORD, wt.DWORD, wt.DWORD, ct.c_size_t], P
        k32.UnmapViewOfFile.argtypes = k32.CloseHandle.argtypes = [P]
        k32.CreateEventW.argtypes, k32.CreateEventW.restype = [P, wt.BOOL, wt.BOOL, ct.c_wchar_p], P
        k32.WaitForSingleObject.argtypes = [P, wt.DWORD]
        self.d3d12 = ct.WinDLL("d3d12")
        self.d3d12.D3D12CreateDevice.argtypes = [P, U32, P, ct.POINTER(P)]
        self.d3d12.D3D12CreateDevice.restype = ct.c_long
        self.dxgi = ct.WinDLL("dxgi")
        self.dxgi.CreateDXGIFactory1.argtypes, self.dxgi.CreateDXGIFactory1.restype = [P, ct.POINTER(P)], ct.c_long
        self.event = k32.CreateEventW(None, False, False, None)
        self.info, self.looked, self.name, self.failed = None, 0.0, None, None
        self.kept, self.size, self.format = [], (0, 0), 0       # kept: every COM object, newest last

    # ---- COM
    def iid(self, text):
        h = text.replace("-", "")
        return self.ct.byref(self.GUID(int(h[:8], 16), int(h[8:12], 16), int(h[12:16], 16),
                                       (self.ct.c_ubyte * 8)(*bytes.fromhex(h[16:]))))

    def call(self, obj, index, *args, types=(), result=None):
        """Method number `index` of a COM object; without `result` it returns an HRESULT."""
        ct = self.ct
        table = ct.cast(obj, ct.POINTER(ct.POINTER(ct.c_void_p))).contents
        out = ct.WINFUNCTYPE(result or ct.c_long, ct.c_void_p, *types)(table[index])(obj, *args)
        if result is None and out < 0:
            raise OSError(f"DirectX 12 call {index} gave 0x{out & 0xFFFFFFFF:08X}")
        return out

    def make(self, obj, index, iid, *args, types=()):
        """A method that hands back a new COM object through its last two arguments."""
        P, out = self.ct.c_void_p, self.ct.c_void_p()
        self.call(obj, index, *args, self.iid(iid), self.ct.byref(out), types=(*types, P, P))
        self.kept.append(out)
        return out

    def release(self, obj):
        self.call(obj, 2, result=self.ct.c_uint32)

    # ---- the sender
    def sender(self, name):
        """Size, format and handle of the sender's shared picture, from Spout's shared memory."""
        k32, info = self.k32, self.Info()
        mapping = k32.OpenFileMappingA(4, False, name.encode("mbcs", "replace"))        # 4 = read
        if not mapping:
            return None
        try:
            view = k32.MapViewOfFile(mapping, 4, 0, 0, 0)
            if not view:
                return None
            self.ct.memmove(self.ct.byref(info), view, self.ct.sizeof(info))
            k32.UnmapViewOfFile(view)
        finally:
            k32.CloseHandle(mapping)
        return (info.handle, info.width, info.height, info.format) if info.handle else None

    def ready(self, name):
        """True if this sender's pictures can be read this way (opens its picture if needed)."""
        now = time.time()
        if name != self.name or now - self.looked > self.LOOK:
            self.looked = now
            info = self.sender(name)
            if name != self.name or info != self.info:
                self.close()
                self.name, self.info = name, info
        if self.info is None or (self.name, self.info) == self.failed:
            return False
        if not self.kept:
            try:
                self.open()
            except OSError:
                self.give_up()
                return False
        return True

    def give_up(self):
        """This sender's picture can't be read this way: don't try again until it changes."""
        self.failed = (self.name, self.info)
        self.close()

    def adapters(self):
        """The graphics cards, one after another (the shared picture lives on one of them)."""
        ct, P = self.ct, self.ct.c_void_p
        factory = P()
        if self.dxgi.CreateDXGIFactory1(self.iid("770aae78-f26f-4dba-a829-253c83d1b387"), ct.byref(factory)) < 0:
            raise OSError("no DXGI")
        try:
            for i in range(16):
                adapter = P()
                try:
                    self.call(factory, 12, i, ct.byref(adapter), types=(ct.c_uint32, P))
                except OSError:
                    return
                try:
                    yield adapter
                finally:
                    self.release(adapter)
        finally:
            self.release(factory)

    def open_shared(self, device, handle):
        return self.make(device, 32, "696442be-a72e-4059-bc79-5b5c98040fad", self.ct.c_void_p(handle),
                         types=(self.ct.c_void_p,))

    def open(self):
        ct, P, U32 = self.ct, self.ct.c_void_p, self.ct.c_uint32
        device = None
        for adapter in self.adapters():
            device = P()
            if self.d3d12.D3D12CreateDevice(adapter, 0xB000,       # feature level 11.0
                                            self.iid("189819f1-1db6-4b57-be54-1821339b85f7"), ct.byref(device)) < 0:
                device = None
                continue
            self.kept.append(device)
            # Spout keeps 32 bits of the handle: filled up with zeros (as Spout reads it back), or
            # with its top bit (how Windows itself widens handles)
            handle = self.info[0]
            for wide in sorted({handle, handle | (0xFFFFFFFF00000000 if handle >> 31 else 0)}):
                try:
                    self.shared = self.open_shared(device, wide)
                    break
                except OSError:
                    self.shared = None
            if self.shared is not None:
                break
            self.close()                        # on another card
            device = None
        if device is None:
            raise OSError("the shared picture can't be opened")
        desc = self.Desc()
        self.call(self.shared, 10, ct.byref(desc), types=(P,), result=P)
        self.format = desc.format
        if desc.format not in self.RGBA + self.BGRA or desc.samples != 1 or not desc.width or not desc.height:
            raise OSError("not a plain 8-bit picture")
        # The copy queue, as far ahead in line as Windows allows (the first needs administrator)
        for priority in (10000, 100, 0):
            try:
                self.queue = self.make(device, 8, "0ec870a6-5d7e-4c22-8cfc-5baae07616ed",
                                       ct.byref(self.QueueDesc(3, priority, 0, 0)), types=(P,))
                break
            except OSError:
                if not priority:
                    raise
        self.allocator = self.make(device, 9, "6102dee4-af59-4b09-b999-b44d73f09b24", 3, types=(U32,))
        self.list = self.make(device, 12, "5b160d0f-ac1b-4185-8ba8-b3ae42a5a455", 0, 3, self.allocator, None,
                              types=(U32, U32, P, P))
        self.call(self.list, 9)                 # Close (lists start open)
        self.fence = self.make(device, 36, "0a753dcf-c4d8-4b91-adf6-be5a60d95a76", 0, 0, types=(ct.c_uint64, U32))
        self.count = 0

        def resource(heap, d, state):
            return self.make(device, 27, "696442be-a72e-4059-bc79-5b5c98040fad", ct.byref(self.Heap(heap, 0, 0, 1, 1)),
                             0, ct.byref(d), state, None, types=(P, U32, P, U32, P))
        private = self.Desc(3, 0, desc.width, desc.height, 1, 1, desc.format, 1, 0, 0, 0)
        self.private = resource(1, private, 0)
        spot, total = self.Footprint(), ct.c_uint64()
        self.call(device, 38, ct.byref(private), 0, 1, 0, ct.byref(spot), None, None, ct.byref(total),
                  types=(P, U32, U32, ct.c_uint64, P, P, P, P), result=ct.c_int)
        self.spot, self.total = spot, total.value
        self.memory = resource(3, self.Desc(1, 0, total.value, 1, 1, 1, 0, 1, 0, 1, 0), 0x400)    # 0x400 = copy target
        self.size = (int(desc.width), int(desc.height))

    def read(self, buf):
        """Copies the shared picture into buf as RGBA rows, top first, and waits for it (other
        threads run meanwhile)."""
        ct, P, U32 = self.ct, self.ct.c_void_p, self.ct.c_uint32
        w, h = self.size
        self.call(self.allocator, 8)
        self.call(self.list, 10, self.allocator, None, types=(P, P))
        whole = self.Place(self.shared, 0), self.Place(self.private, 0)         # 0 = picture 0 of a texture

        def copy(to, source):
            self.call(self.list, 16, ct.byref(to), 0, 0, 0, ct.byref(source), None,
                      types=(P, U32, U32, U32, P, P), result=ct.c_int)
        copy(whole[1], whole[0])
        self.call(self.list, 26, 1, ct.byref(self.Barrier(0, 0, self.private, 0xFFFFFFFF, 0x400, 0x800)),
                  types=(U32, P), result=ct.c_int)                              # copy target -> copy source
        copy(self.Place(self.memory, 1, self.spot), whole[1])
        self.call(self.list, 9)
        lists = (P * 1)(self.list.value)
        self.call(self.queue, 10, 1, lists, types=(U32, P), result=ct.c_int)
        self.count += 1
        self.call(self.queue, 14, self.fence, self.count, types=(P, ct.c_uint64))
        self.call(self.fence, 9, self.count, self.event, types=(ct.c_uint64, P))
        if self.k32.WaitForSingleObject(self.event, 3000):
            self.stuck = True                   # still copying: what it uses mustn't be freed
            raise OSError("the copy didn't finish")
        if self.call(self.fence, 8, result=ct.c_uint64) == 2 ** 64 - 1:
            raise OSError("the graphics driver restarted")
        at = P()
        self.call(self.memory, 8, 0, ct.byref((ct.c_uint64 * 2)(0, self.total)), ct.byref(at), types=(U32, P, P))
        try:
            pitch = self.spot.pitch
            rows = np.ctypeslib.as_array(ct.cast(at, ct.POINTER(U32)), (h, pitch // 4))[:, :w]
            out = np.frombuffer(buf, np.uint32).reshape(h, w)
            if self.format in self.RGBA:
                np.copyto(out, rows)
            else:                               # BGRA: swap red and blue
                np.copyto(out, (rows & 0xFF00FF00) | ((rows >> 16) & 0xFF) | ((rows & 0xFF) << 16))
        finally:
            self.call(self.memory, 9, 0, ct.byref((ct.c_uint64 * 2)(0, 0)), types=(U32, P), result=ct.c_int)

    stuck = False

    def close(self):
        kept, self.kept, self.size = self.kept, [], (0, 0)
        if self.stuck:
            self.stuck = False
            self.event = self.k32.CreateEventW(None, False, False, None)    # the old one may still fire
            return
        for obj in reversed(kept):
            self.release(obj)


class SpoutReceiverThread(QtCore.QThread):
    """Receives frames from a Spout sender and hands them to the GUI, scaled to fit."""
    frame = QtCore.Signal(QtGui.QImage, int, int)   # picture, full (rotated) source width/height
    snapshot = QtCore.Signal(QtGui.QImage)      # one full-resolution frame, on request
    af_readout = QtCore.Signal(float)           # LensFX autofocus distance (0..1 log dial), when sent
    ae_readout = QtCore.Signal(float, bool)     # LensFX auto exposure (EV), smoothed in game or not, every frame
    senders = QtCore.Signal(list, str)          # all sender names, the one being received
    info = QtCore.Signal(str)
    AUTO = ""
    stream_size = (0, 0)                        # the picture being received
    chart = QtCore.Signal(int, object)          # the color chart's phase and its cells
    chart_want = False                          # look for the chart?
    chart_fast = False                          # in every new picture, and never in one that's torn?
    MAX_WAIT = 1.0                              # seconds to look for a whole frame, then take what's there
    PAUSED_GAP = 0.25                           # seconds between readouts while the preview is paused

    def __init__(self, parent=None):
        super().__init__(parent)
        self.wanted = self.AUTO                 # sender name, or AUTO = pick VRChat's
        self.flip = False
        self.target_size = QtCore.QSize(960, 540)
        self.max_fps = 60.0
        self.rotation = 0                       # 0 / 90 / 180 / 270 degrees clockwise
        self.full_res = False                   # send frames unscaled (1:1 view / magnifier)
        self.snapshot_requested = False
        self.pre = None                         # PreCapture, fed every frame
        self.paused = False                     # Pause Stream: no scaling or drawing
        self.job = None                         # frame the worker has now: (pixels, w, h, rotation, paused, snapshot)
        self.job_ready = threading.Event()
        self.spare = None                       # the worker's last buffer, to receive into again
        self.shown = True                       # the window has taken the last preview frame
        self.frame.connect(self.on_shown)
        self._stop = False

    def stop(self):
        self._stop = True
        self.wait(2000)

    # LensFX hides its readouts (autofocus distance, auto exposure, the in-game smoothing's
    # diagnosis: 64 bits) as a faint watermark over the whole camera preview. Each horizontal
    # pixel pair belongs to one bit (a hash of its position) and is nudged +-1 level in opposite
    # directions, signed by the bit and a second hash bit. Adding up (left - right) x sign over
    # each bit's pairs cancels the picture but not the nudge; bars and flat areas add nothing.
    # About 180 rows are read (plenty, and quick). See WMPayload / WMApply in the shader.
    WM_ZMIN = 1.5                       # every bit must stand this many noise sigmas clear (then the check)
    WM_ROW_STEP = 4
    WM_MIN_GAP = 1.0 / 30.0             # read at most 30 frames a second (Auto Exposure samples 15)
    WM_CLIP = 12.0                      # a nudged pair differs by about 6 (R+G+B); larger steps are the picture
    _wm_cache = {}

    @staticmethod
    def wm_hash(x, y):
        """The shader's WMHash on uint32 numpy arrays."""
        with np.errstate(over="ignore"):
            x = x.astype(np.uint32)
            y = y.astype(np.uint32)
            h = (x * np.uint32(0x9E3779B1)) ^ (y * np.uint32(0x85EBCA77) + np.uint32(0x632BE5AB))
            h ^= h >> np.uint32(15)
            h *= np.uint32(0x2C1B3C6D)
            h ^= h >> np.uint32(12)
            h *= np.uint32(0x297A2D39)
            h ^= h >> np.uint32(15)
        return h

    @classmethod
    def _wm_layout(cls, w, h):
        """For each orientation (vertical flip, mirror): the image rows to read and each pair's
        bit and sign. Cached per size."""
        key = (w, h)
        if key not in cls._wm_cache:
            P = w // 2
            img_rows = np.arange(0, h, max(cls.WM_ROW_STEP, h // 180))     # about 180 rows at any size
            variants = []
            for vflip in (False, True):
                r = (h - 1 - img_rows) if vflip else img_rows          # the shader's row (from the picture's top)
                hh = cls.wm_hash(np.arange(P)[None, :], r[:, None])
                bits = (hh & np.uint32(63)).astype(np.intp).ravel()
                sign = np.where((hh >> np.uint32(6)) & np.uint32(1), 1.0, -1.0).ravel()
                for mirror in (False, True):
                    variants.append((vflip, mirror, bits, sign))
            cls._wm_cache[key] = (img_rows, P, variants)
        return cls._wm_cache[key]

    frame_times = collections.deque(maxlen=400)     # (time, frame time, smoothed) while Performance is on

    @staticmethod
    def wm_unpack(lo, hi):
        """Payload words -> (af 0..1 or None, ae EV or None, ae in game, diag or None), or None if
        the tag or check is wrong."""
        tag = (hi >> 20) & 15
        if tag not in (10, 13, 14):
            return None
        c = 90
        for word, n in ((lo, 4), (hi, 3)):
            for k in range(n):
                c ^= (word >> (8 * k)) & 255
        if c != (hi >> 24) & 255:
            return None
        if tag == 13:           # Performance Monitor: this frame's and the smoothed frame time, seconds
            SpoutReceiverThread.frame_times.append(
                (time.time(), (lo & 0xFFFFF) * 1e-6, ((lo >> 20) | ((hi & 255) << 12)) * 1e-6))
            return None, None, False, None
        flags = lo & 15
        af = ((lo >> 4) & 65535) / 65535.0 if flags & 1 else None
        aev = ((lo >> 20) & 4095) | ((hi & 15) << 12)
        ae = aev / 65535.0 * 20.0 - 10.0 if flags & 2 else None
        dg = (hi >> 4) & 65535 if flags & 8 else None
        if tag == 14:           # Before / After had to switch Reflections and the Backdrop off
            dg = (dg or 0) | SIDE_BLOCKED
        return af, ae, bool(flags & 4), dg

    @classmethod
    def decode_watermark(cls, buf, w, h, prefer=None, history=None):
        """Reads the watermark from an RGBA frame (bytes). Returns ((af, ae, in game, diag),
        orientation) or (None, None). Tries the last orientation that worked first. With a
        history list (kept by the caller), a frame that's too busy to read on its own is read
        together with up to 3 frames before it (the payload rarely changes frame to frame; a
        mix of two different payloads fails the check and is ignored)."""
        if w < 64 or h < 16 or len(buf) < w * h * 4:
            return None, None
        img_rows, P, variants = cls._wm_layout(w, h)
        frame = np.frombuffer(buf, dtype=np.uint8, count=w * h * 4).reshape(h, w, 4)
        strip = frame[img_rows, :, :3].astype(np.int32).sum(axis=2)          # (rows, w), sum of R, G, B
        order = list(range(len(variants)))
        if prefer is not None and prefer in order:
            order.remove(prefer)
            order.insert(0, prefer)
        sums = {}
        for vi in order:
            vflip, mirror, bits, sign = variants[vi]
            st = strip[:, ::-1] if mirror else strip
            d = (st[:, 0:2 * P:2] - st[:, 1:2 * P:2]).ravel().astype(np.float64)
            np.clip(d, -cls.WM_CLIP, cls.WM_CLIP, out=d)     # edges in the picture are noise here, cap them
            C = np.bincount(bits, weights=sign * d, minlength=64)
            Q = np.bincount(bits, weights=d * d, minlength=64)
            sums[vi] = (C, Q)
            res = cls._wm_try(C, Q)
            if res is not None:
                if history is not None:
                    history.clear()
                return res, vi
        if history is not None:
            for vi in order:
                C, Q = sums[vi]
                for past in reversed(history[-3:]):
                    if vi not in past:
                        break
                    C, Q = C + past[vi][0], Q + past[vi][1]
                    res = cls._wm_try(C, Q)
                    if res is not None:
                        return res, vi
            history.append(sums)
            del history[:-3]
        return None, None

    @classmethod
    def _wm_try(cls, C, Q):
        z = C / np.sqrt(Q + 1e-9)
        if np.min(np.abs(z)) < cls.WM_ZMIN:
            return None
        b = C > 0
        lo = sum(1 << k for k in range(32) if b[k])
        hi = sum(1 << k for k in range(32) if b[32 + k])
        return cls.wm_unpack(lo, hi)

    last_diag = None                    # the smoothing diagnosis (16 bits), latest frame

    def decode_readouts(self, buf, w, h):
        """(autofocus 0..1 or None, auto exposure EV or None, found, exposure smoothed in game)."""
        now = time.time()
        if now - getattr(self, "wm_last_t", 0.0) < self.WM_MIN_GAP:
            return None, None, None, False
        self.wm_last_t = now
        # without a watermark (Auto Exposure and Autofocus off) look only every 6th frame
        self.wm_misses = getattr(self, "wm_misses", 0)
        if self.wm_misses >= 3 and self.wm_misses % 6:
            self.wm_misses += 1
            return None, None, None, False
        if not hasattr(self, "wm_history"):
            self.wm_history = []
        res, vi = self.decode_watermark(buf, w, h, getattr(self, "wm_orientation", None), self.wm_history)
        if res is None:
            self.wm_misses += 1
            return None, None, None, False
        self.wm_misses = 0
        self.wm_orientation = vi
        af, ae, ingame, dg = res
        SpoutReceiverThread.last_diag = dg
        if dg is not None:
            # running share of readouts where last frame's reading was intact (diagnosis byte:
            # 4 the carried copy smoothing uses, 1 at LensFX's start, 2 at the meter), last 10 s
            if not hasattr(self, "prev_ok_hist"):
                self.prev_ok_hist = collections.deque()
            hist = self.prev_ok_hist
            b8 = (dg >> 8) & 255
            if dg & 0xFF7B:                       # (128 alone is the Backdrop's: no depth here, 4 the Rescue pass)
                hist.append((now, bool(b8 & 4), bool(b8 & 1), bool(b8 & 2)))
            while hist and now - hist[0][0] > 10.0:
                hist.popleft()
        return af, ae, vi, ingame

    @staticmethod
    def pick(names, active):
        for n in names:
            if "vrchat" in n.lower():
                return n
        if active in names:
            return active
        return names[0] if names else ""

    def run(self):
        try:
            import SpoutGL
            from SpoutGL.enums import GL_RGBA
        except Exception as e:                  # noqa: BLE001
            self.info.emit(f"SpoutGL couldn't load: {e}")
            return
        current, buf, size = None, None, (0, 0)
        last_list, last_frame_t, frames, fresh, fps_t = 0.0, 0.0, 0, 0, time.time()
        settle, look_t, last, since, asked = 0, 0.0, None, 0.0, 0.0
        try:
            engine = CopyEngine()
        except Exception:                       # noqa: BLE001  (no DirectX 12)
            engine = None
        via, busy = False, 0.0                  # reading with the engine; seconds spent reading
        worker = threading.Thread(target=self.work, daemon=True)
        worker.start()
        with SpoutGL.SpoutReceiver() as receiver:
            while not self._stop:
                now = time.time()
                if now - last_list > 1.0:
                    last_list = now
                    try:
                        names = [str(n) for n in receiver.getSenderList()]
                    except Exception:           # noqa: BLE001
                        names = []
                    try:
                        active = receiver.getActiveSender() or ""
                    except Exception:           # noqa: BLE001
                        active = ""
                    target = self.wanted if self.wanted in names else self.pick(names, active)
                    self.senders.emit(names, target)
                    if target != current:
                        if current:
                            receiver.releaseReceiver()
                        current, buf, size = target, None, (0, 0)
                        if target:
                            receiver.setReceiverName(target)
                    if not names:
                        self.info.emit("No Spout sender. In VRChat: open the camera, switch to Stream "
                                       "mode and turn on Spout Stream.")
                if not current:
                    time.sleep(0.25)
                    continue

                now = time.time()
                capture = self.snapshot_requested or (self.pre is not None and self.pre.wants(now))
                fast = self.chart_want and self.chart_fast
                if self.paused and not (capture or self.chart_want) and now - look_t < self.PAUSED_GAP and buf is not None:
                    time.sleep(0.005)           # nobody needs a picture right now: don't read one
                    continue
                was, via = via, engine is not None and engine.ready(current)
                if via != was:                  # start over with the other way of reading
                    buf, size, last, since = None, (0, 0), None, 0.0
                    if not via:
                        engine.close()
                        receiver.releaseReceiver()
                        receiver.setReceiverName(current)
                issued, asked = asked, now      # the pixels a call returns were asked for by the call before it
                # Always asks for the picture upside down: then Spout first makes its own copy on
                # the graphics card (0.05-0.2 ms) and reads that. Asked for as it is, it would be
                # read straight from the picture VRChat is still drawing into, for as long as the
                # trip to main memory takes, which tears. It's turned back over below (`turn`).
                turn = not self.flip
                if via:
                    if buf is None or size != engine.size:
                        size, last, self.spare = engine.size, None, None
                        buf = bytearray(size[0] * size[1] * 4)
                    try:
                        engine.read(buf)
                    except OSError:
                        engine.give_up()        # the next round goes on with SpoutGL
                        continue
                    ok, issued, turn = True, now, self.flip     # these come top first, and right away
                else:
                    ok = receiver.receiveImage(buf, GL_RGBA, True, 0)
                busy += time.time() - now
                if not via and ok and receiver.isUpdated():
                    w, h = receiver.getSenderWidth(), receiver.getSenderHeight()
                    size = (w, h)
                    buf = bytearray(w * h * 4) if w and h else None
                    self.spare = None
                    settle, last = 2, None          # pixels arrive one or two calls late
                    continue
                if ok and buf is not None and size[0] and size[1]:
                    w, h = self.stream_size = size
                    # A sender that counts its frames also locks them while writing: every new one
                    # is whole, and without a new one the call leaves the buffer alone.
                    counted = not via and receiver.getSenderFrame() > 0
                    if settle:
                        settle -= 1
                        continue
                    if counted and not receiver.isFrameNew():
                        time.sleep(0.002)
                        continue
                    # Nothing slow in this loop: it only receives and fills the Pre-Capture
                    # buffer. Readouts, scaling and drawing (work) take the newest frame
                    # when they're free and skip the ones in between.
                    now = time.time()
                    look = np.frombuffer(buf, np.uint32).reshape(h, w)[4::8]
                    same = last is not None and np.array_equal(look, last)
                    if not same:
                        last, looked = look.copy(), False
                        fresh += 1
                    frames += 1
                    # VRChat doesn't lock the shared picture, so a read can catch it halfway
                    # through a new one: old picture at the top, new one below. Two reads in a
                    # row that match can't both be caught like that, so anything that's kept
                    # (Pre-Capture, Take Photo) is read again, right away, until two match.
                    whole = same or counted
                    if whole or not (capture or fast) or since == 0.0:  # (the first picture waits as well)
                        since = now
                    elif now - since > (self.MAX_WAIT if capture else 0.2):       # pictures come faster than two reads
                        whole, since = True, now
                    rot = self.rotation % 360
                    if capture and whole and self.pre is not None:
                        self.pre.add(buf, w, h, rot, issued, now, turn)
                    snap = whole and self.snapshot_requested
                    if fast:                    # a picture that hasn't changed counts again after a while
                        due = whole and (not looked or now - look_t >= 0.04)
                    else:
                        due = now - look_t >= (0.04 if self.chart_want else
                                               self.PAUSED_GAP if self.paused else 0.1 if same else 0.0)
                    if self.job is None and (snap or due):
                        look_t, looked = now, True
                        if snap:
                            self.snapshot_requested = False
                        self.job = (buf, w, h, rot, self.paused, snap, turn)
                        buf = self.spare if self.spare is not None else bytearray(w * h * 4)
                        self.spare = None
                        self.job_ready.set()
                    if now - fps_t >= 1.0:
                        took = now - fps_t
                        text = f"{current}  ·  {w}×{h}  ·  "
                        text += "preview paused" if self.paused else (
                            f"{frames / took:.0f} reads ({1000 * busy / max(frames, 1):.0f} ms each), "
                            f"{fresh / took:.0f} new a second")
                        text += "" if via else "  ·  OpenGL"
                        busy = 0.0
                        # VRChat's own frame rate, while the Performance Monitor reads it: tells
                        # a slow game from a slow stream
                        own = [s for t, _, s in list(SpoutReceiverThread.frame_times) if t > now - 2.0 and s > 0]
                        if own:
                            text += f"  ·  VRChat runs at {len(own) / sum(own):.0f} fps"
                        frames, fresh, fps_t = 0, 0, now
                        d = getattr(self, "diag", None)
                        if d is not None and d[0] & 4 and time.time() - d[1] < 2.0:
                            text += RESCUE_NOTE
                        elif d is not None and d[0] & SIDE_BLOCKED and time.time() - d[1] < 2.0:
                            text += SIDE_NOTE
                        self.info.emit(text)
                    if (capture or fast) and not whole:
                        continue
                elif not ok:
                    self.info.emit(f"Waiting for {current}…")
                    time.sleep(0.1)
                # frame pacing
                wait = (1.0 / self.max_fps) - (time.time() - last_frame_t)
                if wait > 0:
                    time.sleep(wait)
                last_frame_t = time.time()
        if engine is not None:
            engine.close()
        self.job_ready.set()                    # lets the worker see _stop
        worker.join(2.0)

    def on_shown(self, *_):
        self.shown = True

    def work(self):
        """Readouts, snapshots and the preview, beside the receiving loop."""
        last_af = None
        while not self._stop:
            self.job_ready.wait(0.5)
            self.job_ready.clear()
            job = self.job
            if job is None:
                continue
            buf, w, h, rot, paused, snap, turn = job
            try:
                if self.chart_want:
                    phase, seen = cal_find(np.frombuffer(buf, np.uint8, w * h * 4).reshape(h, w, 4)[..., :3])
                    if phase:
                        self.chart.emit(phase, cal_cells(seen, 0.12 if phase == 2 else 0.25))
                    seen = None
                af, ae, where, ae_ingame = self.decode_readouts(buf, w, h)
                dg = SpoutReceiverThread.last_diag
                if dg is not None:
                    self.diag = (dg, time.time())
                if af is not None and af != last_af:
                    self.af_readout.emit(af)
                last_af = af
                if ae is not None:
                    self.ae_readout.emit(ae, ae_ingame)
                # RGBA bytes (VRChat's stream comes back in this order even when BGRA is
                # asked for, so ask for RGBA and read it as such). RGBX ignores alpha, so a
                # transparent background can't make the picture see-through.
                img = QtGui.QImage(buf, w, h, w * 4, QtGui.QImage.Format_RGBX8888)
                if snap:
                    full = img.mirrored(False, True) if turn else img.copy()
                    if rot:
                        full = full.transformed(QtGui.QTransform().rotate(rot))
                    self.snapshot.emit(full)
                if not paused and self.shown:       # the window has taken the last one
                    self.shown = False
                    ts = self.target_size
                    if rot in (90, 270):                 # fit the rotated picture to the view
                        ts = QtCore.QSize(ts.height(), ts.width())
                    if not self.full_res and ts.width() > 0 and ts.height() > 0 and (
                            w > ts.width() or h > ts.height()):
                        img = img.scaled(ts, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                        if turn:
                            img = img.mirrored(False, True)
                    else:
                        img = img.mirrored(False, True) if turn else img.copy()
                    if rot:
                        img = img.transformed(QtGui.QTransform().rotate(rot))
                    sw, sh = (h, w) if rot in (90, 270) else (w, h)
                    self.frame.emit(img, sw, sh)
            finally:
                img = None
                self.spare = buf
                self.job = None


class VideoView(QtWidgets.QWidget):
    """Draws the latest frame.

    Fit: the whole picture, letterboxed. 1:1: one camera pixel per screen pixel, panned by
    dragging with the right (or middle) button or with the scroll wheel. Holding the left button
    magnifies by `zoom` around the pointer (relative to the current view); dragging while held
    moves the magnified spot, and the point under the pointer stays under the pointer.
    All the drawing is done in physical screen pixels, so 1:1 stays exact under Windows scaling."""
    double_clicked = QtCore.Signal()
    resized = QtCore.Signal(QtCore.QSize)       # in device pixels
    needs_full_res = QtCore.Signal(bool)        # 1:1 or magnifying: the thread should not downscale
    picked = QtCore.Signal(float, float)        # pick mode: camera pixel chosen (x, y)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.image = None
        self.src_w = self.src_h = 0             # full camera picture size (after rotation)
        self.one_to_one = False
        self.center = QtCore.QPointF(0.5, 0.5)  # 1:1 view centre, as a fraction of the picture
        self.zoom = 4.0
        self.magnifying = False
        self.mag_pos = QtCore.QPointF()         # pointer, device pixels
        self.pan_from = None                    # (pointer, centre) while panning in 1:1
        self.background = QtGui.QColor(Qt.black)  # around the picture; this window only
        self.setMinimumSize(160, 90)
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        self.pick_mode = False                  # white balance eyedropper
        self.pick_size = 3                      # 1, 3 or 5 camera pixels square
        self.hover = None                       # pointer, device pixels (pick mode)
        self.pick_press = False                 # left button went down in pick mode
        self.frame_count = 0                    # frames received (white balance picker waits on it)
        self.setMouseTracking(False)

    # ---- frames
    def set_image(self, img, src_w=0, src_h=0):
        self.frame_count += 1
        self.image = img
        self.src_w = src_w or img.width()
        self.src_h = src_h or img.height()
        self.update()

    def set_background(self, color):
        self.background = QtGui.QColor(color)
        self.update()

    def want_full(self):
        return self.one_to_one or self.magnifying or self.pick_mode

    def rest_cursor(self):
        self.setCursor(Qt.CrossCursor if self.pick_mode else
                       Qt.OpenHandCursor if self.one_to_one else Qt.ArrowCursor)

    def set_one_to_one(self, on):
        self.one_to_one = bool(on)
        self.pan_from = None
        self.rest_cursor()
        self.needs_full_res.emit(self.want_full())
        self.update()

    def set_pick_mode(self, on):
        self.pick_mode = bool(on)
        self.setMouseTracking(self.pick_mode)
        if not on:
            self.hover = None
        self.rest_cursor()
        self.needs_full_res.emit(self.want_full())
        self.update()

    def camera_pixel_at(self, pos):
        """Camera pixel under a device-pixel position, with the current zoom, or None."""
        if not self.src_w or not self.src_h:
            return None
        s, ox, oy = self.mapping()
        x, y = (pos.x() - ox) / s, (pos.y() - oy) / s
        if 0 <= x < self.src_w and 0 <= y < self.src_h:
            return int(x), int(y)
        return None

    # ---- geometry (device pixels)
    def dpr(self):
        return self.devicePixelRatioF()

    def device_size(self):
        d = self.dpr()
        return self.width() * d, self.height() * d

    def base_mapping(self):
        """(scale, offset x, offset y): camera pixel -> device pixel, without magnification."""
        W, H = self.device_size()
        sw, sh = max(self.src_w, 1), max(self.src_h, 1)
        if self.one_to_one:
            def axis(view, size, c):
                if size <= view:
                    return round((view - size) / 2)
                return round(min(0.0, max(view - size, view / 2 - c * size)))
            return 1.0, axis(W, sw, self.center.x()), axis(H, sh, self.center.y())
        s = min(W / sw, H / sh)
        return s, round((W - sw * s) / 2), round((H - sh * s) / 2)

    def mapping(self):
        s, ox, oy = self.base_mapping()
        if not self.magnifying:
            return s, ox, oy
        # the camera point under the pointer stays under the pointer, drawn zoom times bigger
        px = min(max((self.mag_pos.x() - ox) / s, 0.0), float(self.src_w))
        py = min(max((self.mag_pos.y() - oy) / s, 0.0), float(self.src_h))
        z = s * self.zoom
        return z, round(self.mag_pos.x() - px * z), round(self.mag_pos.y() - py * z)

    def clamp_center(self):
        W, H = self.device_size()
        def c(v, view, size):
            if size <= view:
                return 0.5
            half = view / 2 / size
            return min(max(v, half), 1 - half)
        self.center = QtCore.QPointF(c(self.center.x(), W, max(self.src_w, 1)),
                                     c(self.center.y(), H, max(self.src_h, 1)))

    # ---- drawing
    def paintEvent(self, _event):
        p = QtGui.QPainter(self)
        p.fillRect(self.rect(), self.background)
        img = self.image
        if img is not None and not img.isNull() and self.src_w and self.src_h:
            if self.one_to_one:
                self.clamp_center()
            d = self.dpr()
            p.scale(1 / d, 1 / d)                       # from here on: physical pixels
            W, H = self.device_size()
            s, ox, oy = self.mapping()
            # only the part of the picture that is on screen, in camera pixels
            x0, y0 = max(0.0, -ox / s), max(0.0, -oy / s)
            x1, y1 = min(float(self.src_w), (W - ox) / s), min(float(self.src_h), (H - oy) / s)
            if x1 > x0 and y1 > y0:
                kx, ky = img.width() / self.src_w, img.height() / self.src_h   # frame may be scaled
                src = QtCore.QRectF(x0 * kx, y0 * ky, (x1 - x0) * kx, (y1 - y0) * ky)
                dst = QtCore.QRectF(ox + x0 * s, oy + y0 * s, (x1 - x0) * s, (y1 - y0) * s)
                # enlarged camera pixels stay crisp squares; shrunk or upscaled-from-small stay smooth
                crisp = (self.magnifying or self.one_to_one) and s >= 1.0
                p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform, not crisp)
                p.drawImage(dst, img, src)
            if self.pick_mode:
                at = self.mag_pos if self.magnifying else self.hover
                px = self.camera_pixel_at(at) if at is not None else None
                if px is not None:
                    n = self.pick_size
                    s, ox, oy = self.mapping()
                    side = max(n * s, 7.0)
                    cx, cy = ox + (px[0] + 0.5) * s, oy + (px[1] + 0.5) * s
                    r = QtCore.QRectF(cx - side / 2, cy - side / 2, side, side)
                    p.setBrush(Qt.NoBrush)
                    p.setPen(QtGui.QPen(QtGui.QColor(0, 0, 0), 3))
                    p.drawRect(r.adjusted(-1, -1, 1, 1))
                    p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255), 1))
                    p.drawRect(r.adjusted(-1, -1, 1, 1))
            label = self.overlay_text()
            if label:
                f = p.font()
                f.setPixelSize(max(11, round(12 * d)))
                p.setFont(f)
                fm = QtGui.QFontMetrics(f)
                r = fm.boundingRect(label).adjusted(-6, -3, 6, 3)
                r.moveTopLeft(QtCore.QPoint(round(8 * d), round(8 * d)))
                p.fillRect(r, QtGui.QColor(0, 0, 0, 150))
                p.setPen(QtGui.QColor(235, 235, 235))
                p.drawText(r, Qt.AlignCenter, label)
        p.end()

    def overlay_text(self):
        if self.pick_mode:
            return "White balance: click something that should be white or gray"
        if self.magnifying:
            s, _, _ = self.mapping()
            return f"{self.zoom:g}×  ·  {s * 100:.0f}% of 1:1"
        if self.one_to_one:
            W, H = self.device_size()
            if self.src_w > W or self.src_h > H:
                return "1:1  ·  right-drag or scroll to pan"
            return "1:1"
        return ""

    # ---- mouse
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.pick_mode:
            self.pick_press = True              # picks on release; no magnifier while picking
            self.hover = e.position() * self.dpr()
            self.update()
        elif e.button() == Qt.LeftButton:
            self.magnifying = True
            self.mag_pos = e.position() * self.dpr()
            self.setCursor(Qt.CrossCursor)
            self.needs_full_res.emit(True)
            self.update()
        elif e.button() in (Qt.RightButton, Qt.MiddleButton) and self.one_to_one and not self.magnifying:
            self.pan_from = (e.position() * self.dpr(), QtCore.QPointF(self.center))
            self.setCursor(Qt.ClosedHandCursor)
        else:
            super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self.pick_mode:
            self.hover = e.position() * self.dpr()
            if not self.magnifying:
                self.update()
        if self.magnifying:
            self.mag_pos = e.position() * self.dpr()
            self.update()
        elif self.pan_from is not None:
            start, c0 = self.pan_from
            delta = e.position() * self.dpr() - start
            self.center = QtCore.QPointF(c0.x() - delta.x() / max(self.src_w, 1),
                                         c0.y() - delta.y() / max(self.src_h, 1))
            self.clamp_center()
            self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.pick_press:
            self.pick_press = False
            chosen = self.camera_pixel_at(e.position() * self.dpr()) if self.pick_mode else None
            if chosen is not None:
                self.picked.emit(float(chosen[0]), float(chosen[1]))
        elif e.button() == Qt.LeftButton and self.magnifying:
            self.magnifying = False
            self.rest_cursor()
            self.needs_full_res.emit(self.want_full())
            self.update()
        elif e.button() in (Qt.RightButton, Qt.MiddleButton) and self.pan_from is not None:
            self.pan_from = None
            self.setCursor(Qt.OpenHandCursor)

    def wheelEvent(self, e):
        if not self.one_to_one or self.magnifying:
            return super().wheelEvent(e)
        d = e.angleDelta()
        dx, dy = d.x(), d.y()
        if e.modifiers() & Qt.ShiftModifier and dx == 0:
            dx, dy = dy, 0
        step = 120.0 * self.dpr()               # one notch = 120 physical pixels
        self.center = QtCore.QPointF(self.center.x() - dx / 120 * step / max(self.src_w, 1),
                                     self.center.y() - dy / 120 * step / max(self.src_h, 1))
        self.clamp_center()
        self.update()
        e.accept()

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton and not self.pick_mode:
            self.double_clicked.emit()

    def leaveEvent(self, e):
        if self.pick_mode:
            self.hover = None
            self.update()
        super().leaveEvent(e)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        dpr = self.devicePixelRatioF()
        self.resized.emit(QtCore.QSize(int(self.width() * dpr), int(self.height() * dpr)))


def vrchat_photo_root():
    """Where VRChat saves its own photos: picture_output_folder in VRChat's config.json if
    you set one, else Pictures\\VRChat. Returns (folder, split_by_month)."""
    folder, split = None, True
    local = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
    cfg = os.path.join(os.path.dirname(local), "LocalLow", "VRChat", "VRChat", "config.json")
    try:
        with open(cfg, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        if isinstance(data, dict):
            if isinstance(data.get("picture_output_folder"), str) and data["picture_output_folder"].strip():
                folder = os.path.expandvars(data["picture_output_folder"].strip())
            if data.get("picture_output_split_by_date") is False:
                split = False
    except (OSError, ValueError):
        pass
    if not folder:
        pics = QtCore.QStandardPaths.writableLocation(QtCore.QStandardPaths.PicturesLocation)
        folder = os.path.join(pics or os.path.join(os.path.expanduser("~"), "Pictures"), "VRChat")
    return folder, split


def vrchat_photo_folder(when=None):
    """This month's VRChat photo folder (…\\VRChat\\YYYY-MM), the one VRChat itself saves into."""
    folder, split = vrchat_photo_root()
    if split:
        folder = os.path.join(folder, time.strftime("%Y-%m", time.localtime(when)))
    return folder


PICK_BUTTON_STYLE = (
    "QPushButton { background: #75DDDD; color: #0B2E2E; font-weight: bold; border: 1px solid #4CB5B5;"
    " border-radius: 4px; padding: 4px 10px; }"
    "QPushButton:hover { background: #8DE6E6; }"
    "QPushButton:pressed { background: #5CC9C9; }"
    "QPushButton:checked { background: #e88c28; color: #141414; border-color: #e88c28; }"
    "QPushButton:disabled { background: #4a6a6a; color: #9ab; }")   # picker buttons: easy to spot


class GpuCounter:
    """How busy VRChat keeps the graphics card, from Windows' own counters (what Task Manager's
    GPU column shows): the share of time its 3D work ran between two reads."""
    PATH = "\\GPU Engine(*)\\Utilization Percentage"
    DOUBLE_NOCAP, MORE_DATA = 0x200 | 0x8000, 0x800007D2

    def __init__(self):
        import ctypes
        from ctypes import wintypes

        class Item(ctypes.Structure):           # PDH_FMT_COUNTERVALUE_ITEM_W, as a double
            _fields_ = [("name", ctypes.c_wchar_p), ("status", wintypes.DWORD), ("value", ctypes.c_double)]
        self.ct, self.dword, self.Item = ctypes, wintypes.DWORD, Item
        self.pdh = pdh = ctypes.WinDLL("pdh")
        pdh.PdhOpenQueryW.argtypes = [ctypes.c_wchar_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_void_p)]
        pdh.PdhAddEnglishCounterW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_size_t,
                                              ctypes.POINTER(ctypes.c_void_p)]
        pdh.PdhCollectQueryData.argtypes = pdh.PdhCloseQuery.argtypes = [ctypes.c_void_p]
        pdh.PdhGetFormattedCounterArrayW.argtypes = [
            ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD),
            ctypes.c_void_p]
        self.query, self.counter = ctypes.c_void_p(), ctypes.c_void_p()
        self.check(pdh.PdhOpenQueryW(None, 0, ctypes.byref(self.query)))
        self.check(pdh.PdhAddEnglishCounterW(self.query, self.PATH, 0, ctypes.byref(self.counter)))
        self.pids, self.pids_t = set(), 0.0
        self.mark()

    @staticmethod
    def check(code):
        if code & 0xFFFFFFFF:
            raise OSError(f"Windows' GPU counters gave error 0x{code & 0xFFFFFFFF:08X}")

    def mark(self):
        """Starts a measurement: busy() covers the time since the last mark() or busy()."""
        self.check(self.pdh.PdhCollectQueryData(self.query))

    def vrchat(self):
        """Process ids of VRChat.exe, looked up every 10 seconds."""
        if time.time() - self.pids_t > 10.0 or not self.pids:
            self.pids_t = time.time()
            out = subprocess.run(["tasklist", "/fi", "imagename eq VRChat.exe", "/fo", "csv", "/nh"],
                                 capture_output=True, text=True, errors="replace", timeout=10,
                                 creationflags=subprocess.CREATE_NO_WINDOW).stdout
            self.pids = set(re.findall(r'^"VRChat\.exe","(\d+)"', out, re.M | re.I))
        return self.pids

    def busy(self):
        """Percent of the time since the last read, or None if VRChat isn't in the list."""
        self.mark()
        size, count = self.dword(0), self.dword(0)
        code = self.pdh.PdhGetFormattedCounterArrayW(self.counter, self.DOUBLE_NOCAP, self.ct.byref(size),
                                                     self.ct.byref(count), None)
        if code & 0xFFFFFFFF != self.MORE_DATA:
            self.check(code)
            return None
        buf = self.ct.create_string_buffer(size.value)
        self.check(self.pdh.PdhGetFormattedCounterArrayW(self.counter, self.DOUBLE_NOCAP, self.ct.byref(size),
                                                         self.ct.byref(count), buf))
        items = self.ct.cast(buf, self.ct.POINTER(self.Item))
        return self.total([(items[i].name or "", items[i].status, items[i].value) for i in range(count.value)],
                          self.vrchat())

    @staticmethod
    def total(rows, pids):
        """Adds up the 3D engine rows ("pid_1234_luid_..._engtype_3D") of these processes."""
        mine = [v for name, status, v in rows
                if status in (0, 1) and name.endswith("engtype_3D") and name.split("_")[1:2] and
                name.split("_")[1] in pids]
        return sum(mine) if mine else None

    def close(self):
        self.pdh.PdhCloseQuery(self.query)


class PerfThread(QtCore.QThread):
    """The Performance section's work: the live line once a second, and Measure Effects, which
    switches effects off and on and compares. Every effect is measured right between two spells
    with everything on, so slow drifts (the scene, the card's clock) cancel out."""
    live = QtCore.Signal(object, object)        # frame time in seconds, GPU busy % (None = unknown)
    switch = QtCore.Signal(object)              # effects to hold off now (names); None = finished
    progress = QtCore.Signal(int, int)
    done = QtCore.Signal(object)                # result dict, or a text saying what went wrong
    SETTLE, WINDOW, ROUNDS = 0.5, 0.9, 3

    def __init__(self, parent=None):
        super().__init__(parent)
        self.quit_now, self.cancel = threading.Event(), threading.Event()
        self.todo = None                        # names to measure, set by the window
        self.gpu, self.gpu_error, self.gpu_seen = None, "", False

    def stop(self):
        self.cancel.set()
        self.quit_now.set()
        self.wait(5000)

    def run(self):
        try:
            self.gpu = GpuCounter()
        except Exception as e:                  # noqa: BLE001  (not Windows, or the counters are off)
            self.gpu_error = str(e)
        while not self.quit_now.is_set():
            names, self.todo = self.todo, None
            if names is not None:
                try:
                    result = self.measure(names)
                except RuntimeError as e:
                    result = str(e)
                self.switch.emit(None)
                self.done.emit(result)
                continue
            self.live.emit(*self.window(1.0, self.quit_now))
        if self.gpu is not None:
            self.gpu.close()

    def window(self, seconds, stop):
        """(frame time, GPU busy %) over the next moment; None for what can't be read."""
        busy = None
        try:
            if self.gpu is not None:
                self.gpu.mark()
            t0 = time.time()
            stop.wait(seconds)
            if self.gpu is not None:
                busy = self.gpu.busy()
        except (OSError, subprocess.SubprocessError) as e:
            self.gpu_error = str(e)
        times = [s for t, _, s in list(SpoutReceiverThread.frame_times) if t >= t0 and s > 0]
        return (sum(times) / len(times) if times else None), busy

    def spell(self, off):
        """One spell with these effects held off: (ms per frame, busy %)."""
        self.switch.emit(tuple(off))
        best = None
        for _ in range(3):                      # again if the readout got lost for a moment
            self.cancel.wait(self.SETTLE)
            frame, busy = self.window(self.WINDOW, self.cancel)
            if self.cancel.is_set():
                raise RuntimeError("Stopped.")
            self.gpu_seen = self.gpu_seen or busy is not None
            if frame is not None:
                best = frame * 1000.0, busy
                if busy is not None or not self.gpu_seen:
                    return best
        if best is not None:
            return best
        raise RuntimeError("No frame times from VRChat. Open its camera in Stream mode with Spout Stream on, and "
                           "make sure the avatar was installed with the package from Build 80 or newer.")

    def measure(self, names):
        tests = [(n,) for n in names] + ([tuple(names)] if len(names) > 1 else [])
        total = self.ROUNDS * 2 * len(tests) + 1
        step, spells = 1, [((), *self.spell(()))]
        self.progress.emit(step, total)
        for _ in range(self.ROUNDS):
            for off in tests:
                for state in (off, ()):
                    spells.append((state, *self.spell(state)))
                    step += 1
                    self.progress.emit(step, total)
        return self.work_out(names, spells)

    @staticmethod
    def work_out(names, spells):
        """spells: (effects off, ms per frame, busy %) with "nothing off" before and after each."""
        by_gpu = all(b is not None for _, _, b in spells)
        cost = [f * b / 100.0 if by_gpu else f for _, f, b in spells]
        found = {}
        for i, (off, _, _) in enumerate(spells):
            if off:
                found.setdefault(off, []).append((cost[i - 1] + cost[i + 1]) / 2 - cost[i])
        on = [i for i, s in enumerate(spells) if not s[0]]
        mid = lambda v: float(np.median(v))     # noqa: E731
        rows = [(off[0], mid(v), (max(v) - min(v)) / 2) for off, v in found.items() if len(off) == 1]
        every = found.get(tuple(names)) if len(names) > 1 else next(iter(found.values()))
        return {"by_gpu": by_gpu, "rows": sorted(rows, key=lambda r: -r[1]), "together": mid(every),
                "with": mid([cost[i] for i in on]), "frame": mid([spells[i][1] for i in on]),
                "busy": mid([spells[i][2] for i in on]) if by_gpu else None}


class PerfPanel(QtWidgets.QGroupBox):
    """Performance: VRChat's frame rate and GPU time, and what each LensFX effect adds."""

    def __init__(self, ctl, monitor):
        super().__init__("Performance")
        self.ctl, self.monitor, self.thread = ctl, monitor, None
        col = QtWidgets.QVBoxLayout(self)
        self.box = QtWidgets.QCheckBox("Performance Monitor")
        self.box.setToolTip("Shows how long VRChat takes for each frame and how much of that the graphics card\n"
                            "is working, and measures what each LensFX effect adds. Needs the camera's Spout\n"
                            "picture and an avatar installed with the package from Build 80 or newer.")
        col.addWidget(self.box)
        self.body = QtWidgets.QWidget()
        inner = QtWidgets.QVBoxLayout(self.body)
        inner.setContentsMargins(0, 0, 0, 0)
        self.live = self.text("Waiting for VRChat's frame times…", "")
        inner.addWidget(self.live)
        self.button = QtWidgets.QPushButton("Measure Effects")
        self.button.setToolTip("Switches each effect that's on off and back on, three times, and compares the time\n"
                               "the graphics card needs per frame. Uses your current settings and puts everything\n"
                               "back. Hold the camera still while it runs. Click again to stop.")
        self.button.clicked.connect(self.on_button)
        self.button.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        self.button.setMinimumWidth(150)
        self.bar = QtWidgets.QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        self.bar.hide()
        inner.addWidget(hbox(self.button, self.bar))
        self.table = QtWidgets.QWidget()
        self.grid = QtWidgets.QGridLayout(self.table)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setColumnStretch(1, 1)
        inner.addWidget(self.table)
        self.note = self.text("")
        inner.addWidget(self.note)
        col.addWidget(self.body)
        self.body.hide()
        self.box.toggled.connect(self.on_toggled)

    @staticmethod
    def text(words, style="color: #8a8a8a;"):
        lab = QtWidgets.QLabel(words)
        lab.setWordWrap(True)
        lab.setStyleSheet(style)
        lab.setTextInteractionFlags(Qt.TextSelectableByMouse)
        return lab

    def on_toggled(self, on):
        self.body.setVisible(on)
        self.ctl.app_settings["performance_on"] = on
        if on and self.thread is None:
            self.thread = PerfThread(self)
            self.thread.live.connect(self.on_live)
            self.thread.switch.connect(self.on_switch)
            self.thread.progress.connect(self.on_progress)
            self.thread.done.connect(self.on_done)
            self.ctl.send_perf(0.5)
            self.thread.start()
        elif not on:
            self.shut()

    def shut(self):
        """Stops, with every effect back the way it was."""
        if self.thread is None:
            return
        thread, self.thread = self.thread, None
        thread.stop()
        self.ctl.perf_hold(None)
        self.ctl.send_perf(0.0)
        self.idle()

    def idle(self):
        self.button.setText("Measure Effects")
        self.bar.hide()

    def measuring(self):
        return self.bar.isVisibleTo(self)

    def on_live(self, frame, busy):
        if self.thread is None or self.measuring():
            return
        self.ctl.send_perf(0.5)                 # again, in case the avatar was changed
        if frame is None:
            self.live.setText("No frame times yet. This needs the camera in Stream mode with Spout Stream on, and "
                              "the avatar installed with the package from Build 80 or newer.")
            return
        words = f"VRChat: {1 / frame:.0f} fps, {frame * 1000:.1f} ms a frame"
        if busy is not None:
            words += f"  ·  graphics card: {frame * busy * 10:.1f} ms a frame ({busy:.0f}% busy)"
        self.live.setText(words)
        self.live.setToolTip("" if busy is not None else
                             "Windows' GPU counters can't be read for VRChat. " + self.thread.gpu_error)

    def on_button(self):
        if self.thread is None:
            return
        if self.measuring():
            self.thread.cancel.set()
            return
        names = self.ctl.perf_effects()
        if not names:
            self.note.setText("No effects are on, so there's nothing to measure.")
            return
        if self.ctl.bypass_btn.isChecked():
            self.note.setText("Bypass is on, so LensFX isn't running. Switch it off first.")
            return
        if self.monitor.photo_busy or self.monitor.wb_busy:
            self.note.setText("Wait for the photo or white balance to finish.")
            return
        self.monitor.wb_pick.setChecked(False)      # it bypasses LensFX
        self.monitor.pause_btn.setChecked(False)    # the readouts come more often without it
        self.clear()
        self.note.setText("Measuring. Hold the camera still and leave the sliders alone.")
        self.button.setText("Stop")
        self.bar.setValue(0)
        self.bar.show()
        self.ctl.send_perf(1.0)
        self.ctl.perf_start()
        self.thread.cancel.clear()
        self.thread.todo = names

    def on_switch(self, off):
        if self.thread is not None:
            self.ctl.perf_hold(off)

    def on_progress(self, step, total):
        self.bar.setMaximum(total)
        self.bar.setValue(step)

    def clear(self):
        while self.grid.count():
            self.grid.takeAt(0).widget().deleteLater()

    def on_done(self, result):
        if self.thread is None:
            return
        self.ctl.send_perf(0.5)
        self.idle()
        if isinstance(result, str):
            self.note.setText(result)
            return
        top = max([r[1] for r in result["rows"]] + [0.1])
        for i, (name, ms, spread) in enumerate(result["rows"]):
            bar = QtWidgets.QProgressBar()
            bar.setTextVisible(False)
            bar.setFixedHeight(10)
            bar.setMaximum(1000)
            bar.setValue(int(clamp(ms / top, 0.0, 1.0) * 1000))
            small = ms < max(0.05, spread)
            value = QtWidgets.QLabel(f"under {max(0.05, spread):.2f} ms" if small else f"{ms:.2f} ms  ± {spread:.2f}")
            value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            for k, w in enumerate((QtWidgets.QLabel(name), bar, value)):
                self.grid.addWidget(w, i, k)
        rest = result["with"] - result["together"]
        words = (f"All of these together: {result['together']:.2f} ms a frame. Everything else: {rest:.2f} ms "
                 "(VRChat, the world, and LensFX's fixed steps that always run).")
        if not result["by_gpu"]:
            words += (" Windows' GPU counters couldn't be read, so this compares whole frame times. It only works "
                      "when VRChat isn't held back by a frame rate limit, V-Sync or the processor.")
        elif result["busy"] < 70:
            words += (f" The graphics card was only {result['busy']:.0f}% busy, so it may be running slower to save "
                      "power and the times can read high. Compare the effects with each other.")
        self.note.setText(words)


class PatchRows(QtWidgets.QWidget):
    """What Neutralize World Grading does: 12 everyday colors as the world shows them, with LensFX, and as they
    are. Point at one for its numbers."""
    ROWS = (("World", "world"), ("With LensFX", "lensfx"), ("True color", "true"))
    STEP, HIGH, GAP, WIDE = 19, 16, 10, 32

    def __init__(self):
        super().__init__()
        self.data = None
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)

    def show_data(self, data):
        self.data = data
        self.setAccessibleDescription("" if data is None else f"{self.match(0)}, with LensFX {self.match(1)}")
        self.update()

    def match(self, row):
        """How close a row is to the true colors."""
        if row == 2:
            return "100% reference"
        return f"{100 * (1 - float(self.data['off'][row].mean()) / 255):.1f}% match"

    def sides(self):
        """Room for the names on the left and the errors on the right."""
        wide = self.fontMetrics().horizontalAdvance
        return max(wide(name) for name, _ in self.ROWS) + self.GAP, self.GAP + wide("100% reference")

    def step(self):
        """From one patch to the next."""
        return max(min((self.width() - sum(self.sides())) // 12, self.WIDE), 6)

    def sizeHint(self):
        return QtCore.QSize(sum(self.sides()) + 12 * self.WIDE, 3 * self.STEP)

    def minimumSizeHint(self):
        return QtCore.QSize(sum(self.sides()) + 12 * 10, 3 * self.STEP)

    def paintEvent(self, _event):
        if self.data is None:
            return
        p = QtGui.QPainter(self)
        left, step = self.sides()[0], self.step()
        p.setPen(self.palette().color(QtGui.QPalette.WindowText))
        for k, (name, key) in enumerate(self.ROWS):
            y, middle = k * self.STEP, Qt.AlignLeft | Qt.AlignVCenter
            p.drawText(QtCore.QRect(0, y, left, self.HIGH), middle, name)
            for n, rgb in enumerate(self.data[key]):
                p.fillRect(left + n * step, y, step - 2, self.HIGH, QtGui.QColor(*(int(v) for v in rgb)))
            if k == 2:
                p.setPen(QtGui.QColor("#8a8a8a"))
            p.drawText(QtCore.QRect(left + 12 * step + self.GAP - 2, y, self.width(), self.HIGH), middle, self.match(k))
        p.end()

    def tip(self, x, y):
        """The text for a point."""
        if self.data is None:
            return ""
        n, k = (x - self.sides()[0]) // self.step(), min(max(y // self.STEP, 0), 2)
        if n >= 12 and k < 2:
            return (f"{self.match(k)}: off by {self.data['off'][k].mean():.1f} levels of 255 on average, over the 12 patches.\n"
                    "Roughly: 99% and up is hard to tell from the true colors, 97% shows side by side,\n"
                    "below 93% is clearly different")
        if not 0 <= n < 12:
            return ("Everyday colors as this world shows them, with LensFX's correction at your Strength, and as they really are.\n"
                    "Some colors a world can't show at all; those stay off.\n"
                    "Worked out from the calibration, not measured again")
        name = WorldColors.PATCHES[n][0]
        lines = [f"{name}"]
        for i, (row, key) in enumerate(self.ROWS):
            text = f"{row}: " + " ".join(f"{int(v)}" for v in self.data[key][n])
            text += f"  (off by {self.data['off'][i][n]:.0f})" if i < 2 else ""
            lines.append(text)
        return "\n".join(lines)

    def event(self, e):
        if e.type() == QtCore.QEvent.ToolTip:
            QtWidgets.QToolTip.showText(e.globalPos(), self.tip(e.pos().x(), e.pos().y()), self)
            return True
        return super().event(e)


class SpoutMonitor(QtWidgets.QWidget):
    """Floating window showing VRChat's camera Spout stream."""
    closed = QtCore.Signal()
    photo_saved = QtCore.Signal(str)
    pre_report = QtCore.Signal(str)

    RAW_DELAY_MS = 500      # time for VRChat to switch the effect off before the raw frame
    METER_DELAY_MS = 350    # time for VRChat to drop the metering overlays

    def focusNextPrevChild(self, forward):
        return (self.ctl is not None and self.ctl.tab_taken()) or super().focusNextPrevChild(forward)

    def __init__(self, settings, parent=None, metering=None, ctl=None, bypass=None, bypass_on=None):
        super().__init__(parent, Qt.Window)
        self.settings = settings
        self.metering = metering            # (suspend, resume) callables from the main window
        self.bypass = bypass                # callable(True/False, or None = back to the main switch)
        self.bypass_on = bypass_on          # callable: is the main window's Bypass switch on?
        self.ctl = ctl                      # main window (white balance picker uses its sliders)
        self.was_shown = False              # never on screen (only at work for VR Mode): no layout to save
        self.photo_busy = False
        self.capture_stage = None           # None, "photo", "fx" or "raw": what the next snapshot is for
        self.capture_fx = None              # the FX frame, held until the raw one arrives
        self.capture_gen = 0                # bumps on every capture, so old timeouts do nothing
        self.saved_metering = None
        self.setWindowTitle("Spout Monitor - LensFX")
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        bar = FlowLayout(hspacing=10, vspacing=6)    # wraps onto more rows in a narrow window
        self.sender_box = QtWidgets.QComboBox()
        self.sender_box.setMinimumWidth(130)
        self.sender_box.setSizeAdjustPolicy(QtWidgets.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.sender_box.setMinimumContentsLength(12)
        self.sender_box.addItem("Auto (VRChat)", SpoutReceiverThread.AUTO)
        self.sender_box.activated.connect(self.on_sender_picked)
        bar.addWidget(hbox(QtWidgets.QLabel("Sender"), self.sender_box))
        self.pause_btn = QtWidgets.QPushButton("Pause Stream")
        self.pause_btn.setCheckable(True)
        self.pause_btn.setToolTip(
            "Stops drawing the picture here to save the work. The stream is still received, so\n"
            "Pre-Capture and Take Photo carry on, and the exposure and autofocus readouts update\n"
            "4 times a second. The pickers need the picture, so they switch it back on.")
        self.pause_btn.toggled.connect(self.on_pause)
        bar.addWidget(self.pause_btn)
        self.flip = QtWidgets.QCheckBox("Flip")
        self.flip.setToolTip("Turn on if the picture shows upside down")
        self.flip.setChecked(bool(settings.get("spout_flip", False)))
        bar.addWidget(self.flip)
        self.on_top = QtWidgets.QCheckBox("Always on top")
        self.on_top.setChecked(bool(settings.get("spout_on_top", True)))
        bar.addWidget(self.on_top)
        self.print_box = QtWidgets.QCheckBox("Open camera as Print")
        self.print_box.setToolTip(
            "Whenever the VRChat camera opens, switch it to Print mode. You can still change\n"
            "modes by hand after it opens. Print saving needs VRC+. The Spout picture here\n"
            "only comes from Stream mode, so it goes blank while the camera is in Print.\n"
            "Works while LensFX Controller is running, even with this window closed.")
        self.print_box.setChecked(bool(settings.get("open_as_print", False)))
        self.print_box.toggled.connect(lambda on: self.settings.__setitem__("open_as_print", on))
        bar.addWidget(self.print_box)
        lay.addLayout(bar)

        # Monitor View: how this window shows the picture (never changes the camera)
        view_box = QtWidgets.QGroupBox("Monitor View")
        view_box.setToolTip("Only changes how this window shows the picture - not the camera, "
                            "your photos or the letterbox in VRChat")
        vbar = FlowLayout(view_box, hspacing=10, vspacing=6)
        self.one_btn = QtWidgets.QPushButton("1:1 Pixels")
        self.one_btn.setCheckable(True)
        self.one_btn.setToolTip("Show the camera picture at its real size: one camera pixel per screen\n"
                                "pixel. Drag with the right mouse button, or scroll, to look around.")
        vbar.addWidget(self.one_btn)
        mag_label = QtWidgets.QLabel("Hold-click zoom")
        self.mag_box = QtWidgets.QDoubleSpinBox()
        self.mag_box.setRange(1.5, 32.0)
        self.mag_box.setSingleStep(0.5)
        self.mag_box.setDecimals(1)
        self.mag_box.setSuffix("×")
        self.mag_box.setValue(float(settings.get("spout_magnify", 4.0)))
        tip = ("Hold the left mouse button on the picture to magnify this many times around the\n"
               "pointer; drag while holding to move the magnified spot. Let go to zoom back out.\n"
               "It's relative to what's on screen, so in 1:1 it's camera pixels × this number.")
        mag_label.setToolTip(tip)
        self.mag_box.setToolTip(tip)
        vbar.addWidget(hbox(mag_label, self.mag_box))
        rot_left = QtWidgets.QPushButton("⟲ 90°")
        rot_left.setToolTip("Rotate the picture 90° left (for the camera's vertical mode)")
        rot_left.clicked.connect(lambda: self.rotate(-90))
        rot_right = QtWidgets.QPushButton("90° ⟳")
        rot_right.setToolTip("Rotate the picture 90° right (for the camera's vertical mode)")
        rot_right.clicked.connect(lambda: self.rotate(90))
        vbar.addWidget(hbox(rot_left, rot_right))
        self.bg_box = QtWidgets.QComboBox()
        self.bg_box.setToolTip("Color around the picture in this window, like Lightroom's background\n"
                               "options. Doesn't change the camera or the letterbox in VRChat.")
        for name, hexcol in self.BACKGROUNDS:
            self.bg_box.addItem(self.swatch(hexcol), name, hexcol)
        self.bg_box.addItem("Custom…", "custom")
        bg_label = QtWidgets.QLabel("Background")
        bg_label.setToolTip(self.bg_box.toolTip())
        vbar.addWidget(hbox(bg_label, self.bg_box))

        photo = QtWidgets.QGroupBox("Photo")
        bar2 = FlowLayout(photo, hspacing=8, vspacing=6)
        self.photo_btn = QtWidgets.QPushButton("Take Photo")
        self.photo_btn.setMinimumHeight(32)
        self.photo_btn.setMinimumWidth(110)
        self.photo_btn.setToolTip("Save the current Spout frame at full resolution as a PNG")
        self.photo_btn.clicked.connect(self.take_photo)
        bar2.addWidget(self.photo_btn)
        self.capture_btn = QtWidgets.QPushButton("Take Photo + Raw")
        self.capture_btn.setMinimumHeight(32)
        self.capture_btn.setToolTip(
            "Saves two PNGs of the same moment: one with every effect (…_FX.png) and one with\n"
            "LensFX switched off for an instant, like the plain VRChat camera (…_RAW.png).\n"
            "Needs the avatar installed with this version's installer (LensFX/Bypass).")
        self.capture_btn.clicked.connect(self.capture_both)
        self.capture_btn.setEnabled(bypass is not None)
        bar2.addWidget(self.capture_btn)
        self.vrc_folder = QtWidgets.QCheckBox("Save to VRChat photo folder")
        bar2.addWidget(self.vrc_folder)
        folder_btn = QtWidgets.QPushButton("Photo Folder…")
        folder_btn.setToolTip("Choose where photos are saved")
        folder_btn.clicked.connect(self.choose_folder)
        self.folder_btn = folder_btn
        open_btn = QtWidgets.QPushButton("Open Folder")
        open_btn.clicked.connect(self.open_folder)
        self.photo_note = QtWidgets.QLabel()
        self.photo_note.setStyleSheet("color: #8a8a8a;")
        # long file names must not widen the panel
        self.photo_note.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Preferred)
        self.photo_note.setMinimumWidth(120)
        bar2.addWidget(hbox(folder_btn, open_btn))
        self.build_precapture(bar2)
        bar2.addWidget(self.photo_note)
        self.vrc_folder.setChecked(bool(settings.get("spout_photo_vrchat", False)))
        self.on_vrc_folder(self.vrc_folder.isChecked())
        self.photo_note.setText("")
        self.vrc_folder.toggled.connect(self.on_vrc_folder)
        self.view = VideoView()
        self.view.double_clicked.connect(self.toggle_fullscreen)
        # Video with the Photo controls and Monitor View pinned under it; below the divider,
        # White Balance, Depth of Field, Metering and Camera Pose scroll together
        self.pose_panel = PosePanel(ctl)
        self.pose_side = self.pose_panel
        bottom_inner = QtWidgets.QWidget()
        bottom_col = QtWidgets.QVBoxLayout(bottom_inner)
        bottom_col.setContentsMargins(0, 0, 0, 0)
        bottom_col.addWidget(self.build_wb_box())   # scrolls with Depth of Field and Camera Pose
        bottom_col.addWidget(self.build_world_box())
        dof = self.attach_dof()
        if dof is not None:
            bottom_col.addWidget(dof)
            bottom_col.addWidget(ctl.metering_box)      # also the main window's, parked like it
            ctl.metering_box.show()
        self.perf = PerfPanel(ctl, self) if ctl is not None else None
        if self.perf is not None:
            bottom_col.addWidget(self.perf)
        bottom_col.addWidget(self.pose_panel)
        bottom_col.addStretch(1)
        bottom = QtWidgets.QScrollArea()
        bottom.setWidgetResizable(True)
        bottom.setFrameShape(QtWidgets.QFrame.NoFrame)
        bottom.setWidget(bottom_inner)
        bottom.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)   # rows wrap instead
        # never narrower than the widest single block (the Pitch / Yaw / Roll sliders)
        bottom.setMinimumWidth(bottom_inner.minimumSizeHint().width()
                               + bottom.verticalScrollBar().sizeHint().width() + 4)
        bottom.setMinimumHeight(120)
        self.bottom, self.bottom_inner = bottom, bottom_inner
        self.split = QtWidgets.QSplitter(Qt.Vertical)
        top = QtWidgets.QWidget()
        top_col = QtWidgets.QVBoxLayout(top)
        top_col.setContentsMargins(0, 0, 0, 0)
        top_col.setSpacing(6)
        top_col.addWidget(self.view, 1)
        top_col.addWidget(photo)                # pinned: doesn't scroll
        top_col.addWidget(view_box)             # pinned too, under Photo
        self.split.addWidget(top)
        self.split.addWidget(bottom)
        self.split.setStretchFactor(0, 1)
        self.split.setStretchFactor(1, 0)
        self.split.setChildrenCollapsible(False)
        lay.addWidget(self.split, 1)
        if ctl is not None:
            if ctl.last_pose is not None:
                self.pose_panel.incoming_pose(ctl.last_pose)
            for addr, on in ctl.last_auto_level.items():
                self.pose_panel.incoming_toggle(addr, on)
        self.info = QtWidgets.QLabel("Starting…")
        self.info.setStyleSheet("color: #8a8a8a;")
        lay.addWidget(self.info)

        self.thread = SpoutReceiverThread(self)
        self.thread.flip = self.flip.isChecked()
        self.thread.rotation = int(settings.get("spout_rotation", 0)) % 360
        self.thread.frame.connect(self.view.set_image)
        self.view.needs_full_res.connect(lambda on: setattr(self.thread, "full_res", on))
        self.view.picked.connect(self.on_picked)
        self.view.zoom = self.mag_box.value()
        self.mag_box.valueChanged.connect(self.on_magnify)
        self.one_btn.toggled.connect(self.on_one_to_one)
        self.custom_bg = str(settings.get("spout_bg_custom", "#3c4650"))
        bg = str(settings.get("spout_bg", self.BACKGROUNDS[0][1]))
        i = self.bg_box.findData(bg)
        if i < 0:                               # a custom color
            self.custom_bg = bg
            i = self.bg_box.count() - 1
            self.bg_box.setItemIcon(i, self.swatch(bg))
        self.bg_box.setCurrentIndex(i)
        self.view.set_background(bg)
        self.bg_last = i
        self.bg_box.activated.connect(self.on_background)
        self.one_btn.setChecked(bool(settings.get("spout_one_to_one", False)))
        self.view.resized.connect(lambda size: setattr(self.thread, "target_size", size))
        self.thread.snapshot.connect(self.save_photo)
        self.thread.af_readout.connect(self.on_af_readout)
        if ctl is not None:
            self.thread.ae_readout.connect(ctl.on_ae_readout)
            self.thread.chart.connect(ctl.world_fix.on_chart)
            self.thread.chart.connect(ctl.gray_card.on_chart)
            self.thread.chart.connect(ctl.focus_light.on_chart)
        self.thread.senders.connect(self.on_senders)
        self.photo_saved.connect(self.on_photo_saved)
        self.thread.pre = self.pre
        self.thread.info.connect(self.info.setText)
        self.flip.toggled.connect(self.on_flip)
        self.on_top.toggled.connect(self.apply_on_top)
        self.apply_on_top(self.on_top.isChecked(), show=False)

        geo = settings.get("spout_geometry")
        if geo and settings.get("remember_windows", True):
            self.restoreGeometry(QtCore.QByteArray.fromHex(geo.encode()))
        else:
            self.resize(1100, 880)
        sizes = settings.get("spout_split_v")
        if isinstance(sizes, list) and len(sizes) == 2:
            self.split.setSizes([int(v) for v in sizes])
        else:
            self.split.setSizes([560, 270])
        if spout_available():
            self.thread.start(QtCore.QThread.Priority.HighPriority)   # keeps its pace when the app isn't in front
        else:
            self.info.setText("Spout video is off: the SpoutGL package isn't installed. "
                              "Camera Pose still works.")
            self.photo_btn.setEnabled(False)
            self.capture_btn.setEnabled(False)
            self.pre_box.setEnabled(False)
        if self.perf is not None and spout_available():
            self.perf.box.setChecked(bool(settings.get("performance_on", False)))
        if self.bypass is not None:
            self.bypass(None)               # in case an earlier capture was cut short

    WB_RAW_MIN_MS = 400     # Bypass on: earliest a frame can show the raw picture
    WB_RAW_MAX_MS = 2500    # give up waiting for a steady raw picture after this
    WB_FRAMES = 4           # raw frames averaged (and that must agree) for one measurement

    def build_precapture(self, bar):
        """Pre-Capture: a checkbox, and while it's on how long and how many frames to keep."""
        self.pre = PreCapture(self.photo_folder, self.pre_report.emit)
        self.pre.late = clamp(float(self.settings.get("precapture_late", 0.0)),
                              PreCapture.MIN_LATE, PreCapture.MAX_LATE)
        self.pre_box = QtWidgets.QCheckBox("Pre-Capture")
        self.pre_box.setToolTip(
            "Keeps the last moment of the Spout picture in memory. When you take a photo in VRChat,\n"
            "the frames from just before it are saved too, in a Pre-Capture folder inside the photo\n"
            "folder. Works while this window is open and the Spout picture is running. The frames\n"
            "are what you see here, at the stream's size, so turn off zebras and false color.")
        self.pre_seconds = QtWidgets.QDoubleSpinBox()
        self.pre_seconds.setRange(0.2, 5.0)
        self.pre_seconds.setSingleStep(0.1)
        self.pre_seconds.setDecimals(1)
        self.pre_seconds.setSuffix(" s before")
        self.pre_seconds.setToolTip("How much from before the photo to save")
        self.pre_seconds.setValue(float(self.settings.get("precapture_seconds", 1.0)))
        self.pre_fps = QtWidgets.QComboBox()
        for n in (5, 10, 15, 30):
            self.pre_fps.addItem(f"{n} per second", n)
        self.pre_fps.setToolTip("How many frames to keep. More frames need more memory; if they don't\n"
                                "fit, fewer are kept and the text beside this says so.")
        self.pre_fps.setCurrentIndex(max(0, self.pre_fps.findData(int(self.settings.get("precapture_fps", 10)))))
        self.pre_note = QtWidgets.QLabel()
        self.pre_note.setStyleSheet("color: #8a8a8a;")
        self.pre_opts = hbox(self.pre_seconds, self.pre_fps)
        self.pre_hud = QtWidgets.QCheckBox("HUD Reminder")
        self.pre_hud.setToolTip("Shows \"PRECAPTURE ON\" on the camera preview for a second when the camera opens,\n"
                                "with the stream's size (the size of the saved frames)")
        self.pre_hud.setChecked(bool(self.settings.get("hud_reminder_precapture", True)))
        self.pre_hud.toggled.connect(lambda on: self.settings.update(hud_reminder_precapture=on))
        bar.addWidget(self.pre_box)
        bar.addWidget(self.pre_hud)
        bar.addWidget(self.pre_opts)
        bar.addWidget(self.pre_note)
        self.pre_timer = QtCore.QTimer(self)
        self.pre_timer.setInterval(500)
        self.pre_timer.timeout.connect(self.show_precapture)
        self.pre_report.connect(self.on_pre_report)
        self.on_precapture()
        self.pre_box.toggled.connect(self.on_precapture)
        self.pre_seconds.valueChanged.connect(self.on_precapture)
        self.pre_fps.currentIndexChanged.connect(self.on_precapture)
        self.pre.start()

    def on_pause(self, on):
        self.thread.paused = on
        self.pause_btn.setText("Resume Stream" if on else "Pause Stream")

    def on_precapture(self, *_):
        on = self.pre_box.isChecked()
        self.pre.seconds = self.pre_seconds.value()
        self.pre.fps = float(self.pre_fps.currentData())
        self.pre.set_on(on and spout_available())
        self.settings["precapture_seconds"] = self.pre_seconds.value()
        self.settings["precapture_fps"] = int(self.pre_fps.currentData())
        self.pre_opts.setVisible(on)
        self.pre_note.setVisible(on)
        self.pre_timer.start() if on else self.pre_timer.stop()
        self.show_precapture()

    def show_precapture(self):
        count, used, rate = self.pre.held()
        if not count:
            text = "Waiting for the Spout picture"
        else:
            text = f"Ready ({used / (1 << 30):.1f} GB in memory)"
            if rate < self.pre.fps * 0.95:
                text += f", only {rate:.1f} per second fit"
        self.pre_note.setText(text)

    def on_pre_report(self, text):
        self.settings["precapture_late"] = round(self.pre.late, 1)
        self.photo_note.setText(text)
        self.photo_note.setToolTip(text)

    def build_world_box(self):
        """World Colors: Neutralize World Grading and what goes with it (WorldFix does the work)."""
        box = QtWidgets.QGroupBox("World Colors")
        lay = QtWidgets.QVBoxLayout(box)
        self.world_on = QtWidgets.QCheckBox("World Colors")
        self.world_on.setToolTip(
            "Takes the world's color grading out of the picture, in worlds you've neutralized: photos, prints\n"
            "and the preview. Untick it for the world's own look; what was measured is kept.")
        self.world_btn = QtWidgets.QPushButton("Neutralize World Grading")
        self.world_btn.setStyleSheet(PICK_BUTTON_STYLE)
        self.world_btn.setToolTip(
            "Shows a color chart on the VRChat camera for about 4 seconds (longer in worlds with film grain)\n"
            "and learns from the stream what this world's color grading does to colors, so it can be undone.\n"
            "With Exposure Correction, Exposure moves by itself meanwhile and then goes back to yours: once per\n"
            "world is enough, for every Exposure. Without it, it's for the Exposure you have now.\n"
            "The camera has to be open and streaming. It's remembered, and used again when you come back.\n"
            "Your own LensFX Color settings stay. Vignette, glow and grain aren't corrected.")
        self.world_note = QtWidgets.QLabel()
        self.world_note.setWordWrap(True)
        self.world_note.setStyleSheet("color: #8a8a8a;")
        self.world_body = QtWidgets.QWidget()               # hidden while World Colors is off
        body = QtWidgets.QGridLayout(self.world_body)
        body.setContentsMargins(0, 0, 0, 0)
        body.setColumnStretch(1, 1)
        self.world_reset = QtWidgets.QPushButton("Reset Grading")
        self.world_reset.setAutoDefault(False)
        self.world_reset.setToolTip(
            "Forgets what was measured in this world, so its own color grading shows again. Other worlds\n"
            "keep theirs. Neutralize World Grading measures it anew")
        self.world_every = QtWidgets.QCheckBox("Exposure Correction")
        self.world_every.setToolTip(
            "On: one calibration fits every camera Exposure, and the correction follows when you change it.\n"
            "Off: Neutralize World Grading measures only at the Exposure you have now, without moving it,\n"
            "and the correction stays the same when you change Exposure")
        line = hbox(self.world_btn, self.world_reset, self.world_every, spacing=8)
        line.layout().addStretch(1)
        body.addWidget(line, 0, 0, 1, 4)
        self.world_strength = SliderRow(SliderSpec(
            "", "Strength", 0, 100, 100, 0, "%",
            tip="How much of the world's grading to take out. Lower keeps some of its look"), body, 1, self)
        self.world_chart = QtWidgets.QCheckBox("Show Calibration Chart")
        self.world_chart.setToolTip(
            "Shows the color chart on the camera with the correction as it is right now: at your Strength, or\n"
            "uncorrected with World Colors unticked. Other players can see it on your prints and photos.\n"
            "Stays until you untick it, close this window or change worlds or avatars")
        lay.addWidget(self.world_on)
        lay.addWidget(self.world_body)
        lay.addWidget(self.world_chart)
        lay.addWidget(self.world_note)
        self.world_rows, self.world_words = PatchRows(), QtWidgets.QLabel()
        self.world_words.setWordWrap(True)
        self.world_words.setToolTip("What this world's own color grading does to the picture, and LensFX takes out again.\n"
                                    "Too little to see isn't listed")
        lay.addWidget(self.world_words)
        lay.addWidget(self.world_rows)
        box.setVisible(self.ctl is not None)
        if self.ctl is not None:
            fix = self.ctl.world_fix
            self.world_on.setChecked(fix.on)
            self.world_strength.set_display(round(fix.strength * 100))
            self.world_on.toggled.connect(fix.set_on)
            self.world_btn.clicked.connect(fix.start)
            self.world_reset.clicked.connect(fix.reset)
            self.world_every.setChecked(fix.every)
            self.world_every.toggled.connect(fix.set_every)
            self.world_strength.shown.connect(fix.set_strength)
            self.world_strength.shown.connect(self.show_world_rows)
            self.world_chart.toggled.connect(fix.show_chart)
            fix.changed.connect(self.show_world)
            self.show_world()
        return box

    def show_world(self):
        fix = self.ctl.world_fix
        self.world_btn.setEnabled(not (fix.phase or fix.busy) and spout_available())
        self.world_reset.setEnabled(bool(fix.known.get(fix.world)) and not (fix.phase or fix.busy))
        self.world_every.setEnabled(not (fix.phase or fix.busy))
        self.world_chart.setChecked(fix.showing)
        self.world_note.setText(fix.status())
        self.world_body.setVisible(fix.on)
        self.world_note.setVisible(fix.on)
        self.world_chart.setVisible(fix.on or fix.showing)      # off: still there while the chart is up
        self.show_world_rows()

    def show_world_rows(self, *_):
        """What the correction does to a few colors."""
        fix = self.ctl.world_fix
        data = fix.readout() if fix.on else None
        self.world_rows.show_data(data)
        self.world_rows.setVisible(data is not None)
        self.world_words.setText(data["words"] if data else "")
        self.world_words.setVisible(bool(data and data["words"]))

    def build_wb_box(self):
        box = QtWidgets.QGroupBox("White Balance")
        lay = QtWidgets.QVBoxLayout(box)
        flow = FlowLayout(hspacing=8, vspacing=6)
        lay.addLayout(flow)
        self.wb_usage = QtWidgets.QLabel(
            "Usage Notes: For Auto WB at Head, aim the camera so your head is visible. For Auto WB at Focus, focus on your "
            "subject and hold the camera still. WB may sometimes differ based on viewing angle, due to color cast from external lighting in the world.")
        self.wb_usage.setWordWrap(True)
        self.wb_usage.setStyleSheet("color: #8a8a8a;")
        lay.addWidget(self.wb_usage)
        self.wb_pick = QtWidgets.QPushButton("Pick Manual WB")
        self.wb_pick.setCheckable(True)
        self.wb_pick.setToolTip(
            "Like Lightroom's white balance eyedropper: click something in the picture that\n"
            "should be white or gray, and Temperature and Tint are set so it is.\n"
            "It measures the raw camera picture, so LensFX is bypassed while you're picking and\n"
            "your other color settings don't affect the answer.\n"
            "For small spots, use 1:1 Pixels to see them up close first.\n"
            "Avoid blown-out spots and very dark ones.")
        self.wb_pick.toggled.connect(self.on_wb_pick_toggled)
        self.wb_size = QtWidgets.QComboBox()
        for n in (1, 3, 5):
            self.wb_size.addItem(f"{n}×{n}", n)
        self.wb_size.setToolTip("How many camera pixels to average around the point you pick")
        n = int(self.settings.get("wb_pick_size", 3))
        self.wb_size.setCurrentIndex(max(0, self.wb_size.findData(n)))
        self.wb_size.currentIndexChanged.connect(self.on_wb_size)
        size_label = QtWidgets.QLabel("Manual Sample Size")
        size_label.setToolTip(self.wb_size.toolTip())
        as_shot = QtWidgets.QPushButton("Reset WB")
        as_shot.setToolTip("Back to the camera's own colors: 6500 K, Tint 0")
        as_shot.clicked.connect(self.wb_as_shot)
        self.wb_note = QtWidgets.QLabel("")
        self.wb_note.setStyleSheet("color: #8a8a8a;")
        self.wb_note.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Preferred)
        self.wb_note.setMinimumWidth(120)
        self.wb_autoexp = QtWidgets.QCheckBox("Auto Expose Manual Sample")
        self.wb_autoexp.setToolTip(
            "If the spot is blown out or too dark to measure, change the camera's Exposure just\n"
            "for the measurement (down for bright spots, up for dark ones), then put it back to\n"
            "your setting. Exposure doesn't change a color's cast, so the answer is the same.")
        self.wb_autoexp.setChecked(bool(self.settings.get("wb_auto_exposure", False)))
        self.wb_autoexp.toggled.connect(lambda on: self.settings.__setitem__("wb_auto_exposure", on))
        self.card_btn = QtWidgets.QPushButton("Auto WB at Head")
        self.card_btn.setToolTip(
            "White balance without anything gray in the picture: LensFX has its own gray card, lit by\n"
            "the world like your avatar. Point the camera at yourself and press this; Temperature and\n"
            "Tint are set for the light where you stand (a black and white pattern flashes on the\n"
            "camera for a moment). Press it again wherever the light is different.")
        self.card_btn.setStyleSheet(PICK_BUTTON_STYLE)
        if self.ctl is not None:
            self.card_btn.clicked.connect(self.ctl.gray_card.measure)
            self.ctl.gray_card.changed.connect(self.show_card)
        self.focus_btn = QtWidgets.QPushButton("Auto WB at Focus")
        self.focus_btn.setToolTip(
            "White balance for whoever is in focus, without anything gray on them. A white spotlight\n"
            "that only you can see blinks at them for a second or two, as bright as needed, and LensFX\n"
            "compares them with and without it. Focus first, press this, and hold the camera still\n"
            "(a black and white pattern shows on the camera meanwhile)")
        self.focus_btn.setStyleSheet(PICK_BUTTON_STYLE)
        self.focus_info = QtWidgets.QLabel()
        self.focus_info.setTextFormat(Qt.RichText)
        self.focus_info.setToolTip("What Auto WB at Focus measured last: the average of the spots in focus, as light\n"
                                   "(1 = the camera's white at Exposure 0)")
        self.focus_info.hide()
        if self.ctl is not None:
            self.focus_btn.clicked.connect(self.ctl.focus_light.measure)
            self.ctl.focus_light.changed.connect(self.show_focus_light)
        flow.addWidget(hbox(self.card_btn, self.focus_btn))
        flow.addWidget(hbox(self.wb_pick, as_shot))
        flow.addWidget(hbox(size_label, self.wb_size))
        flow.addWidget(self.wb_autoexp)
        flow.addWidget(self.wb_note)
        lay.insertWidget(1, self.focus_info)
        self.wb_busy = False
        self.wb_gen = 0
        self.wb_spot = (0.0, 0.0)
        self.wb_samples = []
        self.wb_exp0 = None                     # your camera Exposure, while the sample uses another
        self.wb_ev = 0.0
        self.wb_exp_tries = 0
        self.wb_glow = None                     # bloom / flare settings held off while picking
        self.wb_glow_time = 0.0
        self.wb_box = box
        if self.ctl is not None:
            self.show_card()
        box.setVisible(self.ctl is not None)
        return box

    def attach_dof(self):
        """Borrow the main window's Depth of Field group (Pick AF Point sits on its Autofocus
        line). It goes back to the main window when this window closes."""
        if self.ctl is None:
            self.af_pick = QtWidgets.QPushButton("Pick AF Point", self)    # never shown
            self.af_pick.setCheckable(True)
            self.af_pick.hide()
            self.af_pick.toggled.connect(self.on_af_pick_toggled)
            return None
        self.af_pick = self.ctl.af_pick
        self.af_pick.setChecked(False)
        self.af_pick.toggled.connect(self.on_af_pick_toggled)
        box = self.ctl.dof_box
        box.show()
        return box

    def detach_dof(self):
        if self.ctl is None:
            return
        if self.af_pick.isChecked():
            self.af_pick.setChecked(False)
        try:
            self.af_pick.toggled.disconnect(self.on_af_pick_toggled)
        except (RuntimeError, TypeError):
            pass
        self.ctl.park_monitor_boxes()          # Metering goes back with it

    def on_af_pick_toggled(self, on):
        if on:
            self.pause_btn.setChecked(False)
        if on and self.wb_pick.isChecked():
            self.wb_pick.setChecked(False)          # one picker at a time
        if on:
            self.view.pick_size = 1
        else:
            self.view.pick_size = int(self.wb_size.currentData())
        self.view.set_pick_mode(on)

    def picked_to_frame(self, px, py):
        """Camera pixel picked in the (possibly rotated) monitor -> 0..1 across / down the
        camera's own picture."""
        w, h = max(self.view.src_w, 1), max(self.view.src_h, 1)
        x, y = (px + 0.5) / w, (py + 0.5) / h
        rot = self.thread.rotation % 360
        if rot == 90:
            return y, 1.0 - x
        if rot == 180:
            return 1.0 - x, 1.0 - y
        if rot == 270:
            return 1.0 - y, x
        return x, y

    def frame_to_picked(self, u, v):
        """The other way round."""
        w, h = max(self.view.src_w, 1), max(self.view.src_h, 1)
        rot = self.thread.rotation % 360
        x, y = {90: (1.0 - v, u), 180: (1.0 - u, 1.0 - v), 270: (v, 1.0 - u)}.get(rot, (u, v))
        return x * w - 0.5, y * h - 0.5

    def on_af_readout(self, t01):
        if self.ctl is not None:
            self.ctl.on_af_readout(t01)

    def on_af_picked(self, px, py):
        u, v = self.picked_to_frame(px, py)
        if self.ctl is not None:
            self.ctl.set_af_point(*self.ctl.side_point(u, v))
            if self.ctl.focus_hud.isChecked():
                self.ctl.flash_focus(VrWindow.PEEK_MS)      # as in VR Mode
        self.af_pick.setChecked(False)              # one pick per click

    def on_wb_size(self, _index):
        n = int(self.wb_size.currentData())
        self.view.pick_size = n
        self.settings["wb_pick_size"] = n
        self.view.update()

    def on_wb_pick_toggled(self, on):
        if on and self.af_pick.isChecked():
            self.af_pick.setChecked(False)          # one picker at a time
        if on and self.bypass is None:
            self.wb_note.setText("Needs the main window (it switches Bypass on while you pick).")
            self.wb_pick.setChecked(False)
            return
        if on:
            self.pause_btn.setChecked(False)
        self.view.pick_size = int(self.wb_size.currentData())
        self.view.set_pick_mode(on)
        if on:
            self.wb_note.setText("Click something that should be white or gray. LensFX is off while you pick.")
            # LensFX is bypassed for the whole time you're picking, so what you see is what's measured
            self.start_raw()
            if self.ctl is not None and self.wb_glow is None:       # (held off as well: the guide and held views)
                self.wb_glow = self.ctl.suspend_glow()
                self.wb_glow_time = time.time()
        elif not self.wb_busy:
            self.end_raw()
            self.restore_glow()

    wb_raw_at = None                    # since when LensFX has been bypassed for the picker, None = it isn't

    def start_raw(self):
        if self.wb_raw_at is None:
            self.wb_raw_at = time.time()
            self.bypass(True)

    def end_raw(self):
        """The picker is done: back to whatever the Bypass switch says."""
        if self.wb_raw_at is not None:
            self.wb_raw_at = None
            self.bypass(None)

    def restore_glow(self):
        if self.wb_glow is not None and self.ctl is not None:
            self.ctl.resume_metering(self.wb_glow)
        self.wb_glow = None

    def show_card(self):
        """The gray card's buttons and what it last said."""
        self.show_reading(self.ctl.gray_card.note)

    def show_focus_light(self):
        """The same for Auto WB at Focus, and its readings."""
        light = self.ctl.focus_light
        self.show_reading(light.note)
        self.focus_info.setText(light.readings())
        self.focus_info.setVisible(light.report is not None)

    def show_reading(self, note):
        busy = self.ctl.reading_light()
        self.card_btn.setEnabled(not busy)
        self.focus_btn.setEnabled(not busy)
        self.wb_pick.setEnabled(not busy and not self.wb_busy)
        self.wb_note.setText(note)
        self.wb_note.setToolTip(note)

    def wb_as_shot(self):
        if self.ctl is not None:
            self.ctl.set_white_balance(KELVIN_MID)
            self.wb_note.setText("White balance reset: 6500 K, Tint 0")

    def sample_spot(self, px, py):
        """Average linear RGB of the n x n camera pixels around (px, py), plus the brightest
        channel value seen (0..1, as sent). None if there's no picture."""
        img = self.view.image
        if img is None or img.isNull() or not self.view.src_w:
            return None
        kx, ky = img.width() / self.view.src_w, img.height() / self.view.src_h
        cx, cy = int(px * kx), int(py * ky)
        r = int(self.view.pick_size) // 2
        acc, count, peak = [0.0, 0.0, 0.0], 0, 0.0
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if 0 <= x < img.width() and 0 <= y < img.height():
                    c = img.pixelColor(x, y)
                    enc = (c.redF(), c.greenF(), c.blueF())
                    peak = max(peak, *enc)
                    for i in range(3):
                        acc[i] += srgb_to_linear(enc[i])
                    count += 1
        if not count:
            return None
        return [v / count for v in acc], peak

    def on_picked(self, px, py):
        """Measure the spot on the RAW camera picture (LensFX is bypassed since the picker opened), then
        solve Temperature / Tint once. LensFX's white balance is the first color step, so the
        raw picture is exactly what it works on: one solve is exact, whatever contrast, tone,
        saturation or vibrance are set to."""
        if self.af_pick.isChecked():
            self.on_af_picked(px, py)
            return
        if self.wb_busy or self.ctl is None:
            return
        if self.photo_busy:
            self.wb_note.setText("Wait for photo to finish")
            return
        self.wb_busy = True
        self.wb_gen += 1
        self.wb_spot = (px, py)                 # (the raw picture isn't split by Before / After)
        self.wb_pick.setEnabled(False)
        self.photo_btn.setEnabled(False)
        self.capture_btn.setEnabled(False)
        self.wb_note.setText("Measuring the raw picture…")
        self.start_raw()
        self.wb_exp0 = None
        self.wb_exp_tries = 0
        # usually the raw picture has been here for a while already
        self.wb_restart_sampling(max(0, self.WB_RAW_MIN_MS - int((time.time() - self.wb_raw_at) * 1000)))

    def wb_restart_sampling(self, wait=WB_RAW_MIN_MS):
        self.wb_t0 = time.time()
        self.wb_seen = self.view.frame_count
        self.wb_samples = []
        gen = self.wb_gen
        QtCore.QTimer.singleShot(wait, lambda: self.wb_poll(gen))

    def wb_poll(self, gen):
        """Collect the spot from each new frame until WB_FRAMES in a row agree."""
        if gen != self.wb_gen or not self.wb_busy:
            return
        elapsed = (time.time() - self.wb_t0) * 1000.0
        if self.view.frame_count != self.wb_seen:
            self.wb_seen = self.view.frame_count
            got = self.sample_spot(*self.wb_spot)
            if got is not None:
                self.wb_samples.append(got)
            last = self.wb_samples[-self.WB_FRAMES:]
            if len(last) == self.WB_FRAMES and self.samples_agree(last):
                return self.wb_measured(last)
        if elapsed > self.WB_RAW_MAX_MS:
            last = self.wb_samples[-self.WB_FRAMES:]
            if len(last) >= 2:
                return self.wb_measured(last)     # never settled (moving scene?): use the latest
            return self.wb_finish("No picture from Spout while measuring - nothing changed.")
        QtCore.QTimer.singleShot(15, lambda: self.wb_poll(gen))

    @staticmethod
    def samples_agree(samples):
        """True when every channel of every sample is within 1.5% of their average."""
        for i in range(3):
            vals = [rgb[i] for rgb, _ in samples]
            avg = sum(vals) / len(vals)
            if max(abs(v - avg) for v in vals) > 0.015 * avg + 1e-5:   # (all-black agrees too)
                return False
        return True

    def wb_measured(self, samples):
        rgb = [sum(sm[0][i] for sm in samples) / len(samples) for i in range(3)]
        peak = max(sm[1] for sm in samples)
        lum = sum(rgb[i] * WB_LUMA[i] for i in range(3))
        clipped = peak >= 0.995
        dark = lum < 0.002 or min(rgb) <= 1e-5
        cam_note = ""
        if (clipped or dark) and self.wb_autoexp.isChecked() and not self.ctl.camera_open():
            cam_note = ". Open the VRChat camera to auto-expose."
        elif (clipped or dark) and self.wb_autoexp.isChecked() and self.wb_exp_tries < 3:
            # Auto-expose the sample: exposure scales every channel alike, so the cast (and the
            # answer) stays the same while the spot comes into a measurable range
            if self.wb_exp0 is None:
                self.wb_exp0 = self.wb_ev = self.ctl.hold_exposure()
            if clipped:
                delta = -2.0
            else:
                peak_lin = srgb_to_linear(peak)
                delta = min(math.log2(0.18 / max(lum, 1e-6)), math.log2(0.85 / max(peak_lin, 1e-6)), 8.0)
                delta = max(delta, 1.0)
            new_ev = clamp(self.wb_ev + delta, EXPOSURE.dmin, EXPOSURE.dmax)
            if abs(new_ev - self.wb_ev) >= 0.05:
                self.wb_ev = new_ev
                self.wb_exp_tries += 1
                self.ctl.send_exposure(new_ev)
                self.wb_note.setText(f"Measuring the raw picture at {new_ev:+.1f} EV…")
                return self.wb_restart_sampling()
        if clipped:
            return self.wb_finish("Selection too bright" + cam_note)
        if dark:
            return self.wb_finish("Selection too dark" + cam_note)
        rgb = self.ctl.world_fix.ungraded(rgb, self.wb_ev if self.wb_exp0 is not None else None)
        sol = solve_wide_balance(rgb)                       # raw picture: no white balance on it
        if sol is None:
            return self.wb_finish("Could not balance color")
        kelvin, tint, extra, clamped = sol
        self.ctl.apply_wb(kelvin, tint, extra)
        text = self.wb_result_text(self.ctl.wb_text(), clamped)
        if self.wb_exp0 is not None:
            text += f" (sampled at {self.wb_ev:+.1f} EV)"
        self.wb_finish(text)

    @staticmethod
    def wb_result_text(values, clamped):
        text = f"White balance: {values}"
        if clamped:
            text += " (at the limit - the spot may not be a neutral color)"
        return text

    def wb_finish(self, text):
        if self.wb_exp0 is not None and self.ctl is not None:
            self.ctl.restore_exposure(self.wb_exp0)   # back to your Exposure
            self.wb_exp0 = None
        self.wb_busy = False
        self.end_raw()                          # never leave LensFX bypassed
        self.wb_gen += 1
        self.photo_btn.setEnabled(True)
        self.capture_btn.setEnabled(self.bypass is not None)
        self.wb_note.setText(text)
        self.wb_note.setToolTip(text)
        self.wb_pick.setEnabled(True)
        self.wb_pick.setChecked(False)          # one pick per click, like Lightroom's auto-dismiss

    BACKGROUNDS = [("Black", "#000000"), ("Dark Gray", "#282828"), ("Medium Gray", "#595959"),
                   ("Light Gray", "#a0a0a0"), ("White", "#ffffff")]

    @staticmethod
    def swatch(hexcol):
        pm = QtGui.QPixmap(14, 14)
        pm.fill(QtGui.QColor(hexcol))
        p = QtGui.QPainter(pm)
        p.setPen(QtGui.QColor(110, 110, 110))
        p.drawRect(0, 0, 13, 13)
        p.end()
        return QtGui.QIcon(pm)

    def on_background(self, index):
        data = self.bg_box.itemData(index)
        if data == "custom":
            col = QtWidgets.QColorDialog.getColor(QtGui.QColor(self.custom_bg), self,
                                                  "Monitor background")
            if not col.isValid():               # cancelled: keep what it was
                self.bg_box.setCurrentIndex(self.bg_last)
                return
            data = self.custom_bg = col.name()
            self.bg_box.setItemIcon(index, self.swatch(data))
            self.settings["spout_bg_custom"] = data
        self.bg_last = index
        self.view.set_background(data)
        self.settings["spout_bg"] = data

    def showEvent(self, e):
        self.was_shown = True
        super().showEvent(e)

    def fit_bottom(self):
        """Camera Pose pane: never taller than its contents (spare height goes to the video)."""
        vw = self.bottom.viewport().width() or self.bottom.width()
        lay = self.bottom_inner.layout()
        h = lay.heightForWidth(vw) if lay.hasHeightForWidth() else self.bottom_inner.sizeHint().height()
        cap = max(self.bottom.minimumHeight(), h + 2)
        self.bottom.setMaximumHeight(cap)
        top, low = self.split.sizes()
        if low > cap:                           # give the spare height to the video
            self.split.setSizes([top + low - cap, cap])

    def resizeEvent(self, e):
        super().resizeEvent(e)
        QtCore.QTimer.singleShot(0, self.fit_bottom)

    def on_one_to_one(self, on):
        self.view.set_one_to_one(on)
        self.settings["spout_one_to_one"] = on

    def on_magnify(self, value):
        self.view.zoom = value
        self.settings["spout_magnify"] = value

    def on_senders(self, names, current):
        wanted = self.sender_box.currentData()
        self.sender_box.blockSignals(True)
        self.sender_box.clear()
        self.sender_box.addItem(f"Auto (VRChat){': ' + current if current and wanted == '' else ''}",
                                SpoutReceiverThread.AUTO)
        for n in names:
            self.sender_box.addItem(n, n)
        idx = self.sender_box.findData(wanted)
        self.sender_box.setCurrentIndex(max(idx, 0))
        self.sender_box.blockSignals(False)

    # ---- rotation
    def rotate(self, delta):
        self.thread.rotation = (self.thread.rotation + delta) % 360
        self.settings["spout_rotation"] = self.thread.rotation

    # ---- photos
    def own_photo_folder(self):
        return self.settings.get("spout_photo_dir") or os.path.join(
            os.path.expanduser("~"), "Pictures", "VRChat", "LensFX Spout")

    def photo_folder(self):
        if self.settings.get("spout_photo_vrchat", False):
            return vrchat_photo_folder()
        return self.own_photo_folder()

    def choose_folder(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Save photos in", self.own_photo_folder())
        if folder:
            self.settings["spout_photo_dir"] = folder
            self.vrc_folder.setChecked(False)       # you picked a folder: save there

    def on_vrc_folder(self, on):
        self.settings["spout_photo_vrchat"] = on
        self.folder_btn.setEnabled(not on)
        self.vrc_folder.setToolTip(
            "Save this app's photos (Take Photo, Take Photo + Raw) in the folder VRChat saves\n"
            "its own photos in: this month's YYYY-MM folder, made if it isn't there yet.\n"
            "Follows the photo folder set in VRChat's config.json, if you changed it.\n"
            "Now: " + vrchat_photo_folder())
        self.photo_note.setText("Saving to " + self.photo_folder())

    def open_folder(self):
        folder = self.photo_folder()
        os.makedirs(folder, exist_ok=True)
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(folder))

    def take_photo(self):
        self.start_capture("photo")

    def capture_both(self):
        self.start_capture("fx")

    def start_capture(self, stage):
        if self.photo_busy or self.wb_busy or self.view.image is None:
            if self.view.image is None:
                self.photo_note.setText("No picture yet - nothing to save.")
            return
        picking = self.wb_raw_at is not None
        if picking:
            self.wb_pick.setChecked(False)      # its raw picture is no photo with LensFX
        self.photo_busy = True
        self.photo_btn.setEnabled(False)
        self.capture_btn.setEnabled(False)
        self.capture_stage = stage
        self.capture_fx = None
        self.capture_gen += 1
        gen = self.capture_gen
        self.saved_metering = None
        if self.metering:                     # false color, zebras, Show AO / Reflections Only: never in a photo
            self.saved_metering = self.metering[0]()      # turns overlays off, returns what was on
        # give VRChat a moment to drop the overlays before grabbing a frame
        delay = self.METER_DELAY_MS if self.saved_metering else 0
        if self.ctl is not None and self.ctl.end_hud_reminder():     # nor the reminders
            delay = max(delay, self.METER_DELAY_MS)
        if stage == "fx" and self.bypass is not None and self.bypass_on is not None and self.bypass_on():
            self.bypass(False)              # Bypass switch is on: effects back on for this photo
            delay = max(delay, self.RAW_DELAY_MS)
        if picking:
            delay = max(delay, self.RAW_DELAY_MS)
        QtCore.QTimer.singleShot(delay, self.request_snapshot)
        QtCore.QTimer.singleShot(delay + 3000, lambda: self.photo_timeout(gen, "fx"))

    def request_snapshot(self):
        if self.photo_busy:
            self.thread.snapshot_requested = True

    def photo_timeout(self, gen, stage):
        if self.photo_busy and gen == self.capture_gen and (
                self.capture_stage == stage or (stage == "fx" and self.capture_stage == "photo")):
            self.thread.snapshot_requested = False
            fx = self.capture_fx
            self.finish_photo()
            if fx is not None:          # the effects shot made it; keep it
                self.write_photos([(fx, "_FX")], "Raw shot failed (no frame from Spout). ")
            else:
                self.photo_note.setText("Photo failed: no frame arrived from Spout.")

    def finish_photo(self):
        if self.bypass is not None and self.capture_stage in ("fx", "raw"):
            self.bypass(None)               # back to whatever the Bypass switch says
        if self.metering and self.saved_metering is not None:
            self.metering[1](self.saved_metering)
        self.saved_metering = None
        self.capture_stage = None
        self.capture_fx = None
        self.photo_busy = False
        self.photo_btn.setEnabled(True)
        self.capture_btn.setEnabled(self.bypass is not None)

    def save_photo(self, img):
        """A full-resolution snapshot arrived from the receiver thread."""
        if not self.photo_busy:
            return
        stage = self.capture_stage
        if stage == "fx":
            # effects shot in hand: switch LensFX off, wait for VRChat, grab the raw one
            self.capture_fx = img
            self.capture_stage = "raw"
            self.bypass(True)
            gen = self.capture_gen
            QtCore.QTimer.singleShot(self.RAW_DELAY_MS, self.request_snapshot)
            QtCore.QTimer.singleShot(self.RAW_DELAY_MS + 3000, lambda: self.photo_timeout(gen, "raw"))
            return
        if stage == "raw":
            fx = self.capture_fx
            self.finish_photo()                 # effect back on, metering restored
            self.write_photos([(fx, "_FX"), (img, "_RAW")])
            return
        self.finish_photo()
        self.write_photos([(img, "")])

    def write_photos(self, shots, note=""):
        folder = self.photo_folder()
        stamp = time.strftime("VRChatLensFX_%Y-%m-%d_%H-%M-%S")
        paths = [(img, os.path.join(folder, f"{stamp}_{img.width()}x{img.height()}{tag}.png"))
                 for img, tag in shots]

        def work():
            saved = []
            for img, path in paths:
                try:
                    os.makedirs(folder, exist_ok=True)
                    if img.save(path, "PNG"):
                        saved.append(path)
                except OSError:
                    pass
            self.photo_saved.emit(note + "\t" + ("\n".join(saved) if len(saved) == len(paths) else ""))

        threading.Thread(target=work, daemon=True).start()

    def on_photo_saved(self, result):
        note, _, paths = result.rpartition("\t")
        names = [os.path.basename(p) for p in paths.split("\n") if p]
        if not names:
            self.photo_note.setText(note + "Couldn't save the photo.")
        elif len(names) == 1:
            self.photo_note.setText(f"{note}Saved {names[0]}")
        else:
            self.photo_note.setText(f"{note}Saved {names[0]} and …{names[1][-8:]}")
        self.photo_note.setToolTip(paths)

    def on_sender_picked(self, _i):
        self.thread.wanted = self.sender_box.currentData() or SpoutReceiverThread.AUTO

    def on_flip(self, on):
        self.thread.flip = on
        self.settings["spout_flip"] = on

    def apply_on_top(self, on, show=True):
        self.setWindowFlag(Qt.WindowStaysOnTopHint, on)
        self.settings["spout_on_top"] = on
        if show:
            self.show()

    def toggle_fullscreen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape and self.isFullScreen():
            self.showNormal()
        else:
            super().keyPressEvent(e)


    def closeEvent(self, e):
        if self.photo_busy:
            self.finish_photo()             # never leave the effect bypassed or metering off
        if self.wb_busy:
            self.wb_finish("Stopped.")
        if self.wb_pick.isChecked():
            self.wb_pick.setChecked(False)      # puts bloom / flare back
        self.restore_glow()
        if self.was_shown:
            self.settings["spout_geometry"] = bytes(self.saveGeometry().toHex()).decode()
            self.settings["spout_split_v"] = self.split.sizes()
        self.pre_timer.stop()
        self.pre.stop()
        if self.ctl is not None:
            self.ctl.end_hud_reminder()
            self.ctl.gray_card.stop()
            self.ctl.gray_card.changed.disconnect(self.show_card)
            self.ctl.focus_light.stop()
            self.ctl.focus_light.changed.disconnect(self.show_focus_light)
            self.ctl.world_fix.stop_chart()
            self.ctl.world_fix.show_chart(False)
            self.ctl.world_fix.changed.disconnect(self.show_world)
        if self.perf is not None:
            self.perf.shut()                # measuring: puts the effects back
        self.detach_dof()                       # Depth of Field goes back to the main window
        self.thread.stop()
        self.closed.emit()
        super().closeEvent(e)


# ---------------------------------------------------------------------------- no scroll-wheel edits
class NoWheelEdits(QtCore.QObject):
    """Mouse wheel never changes sliders, number boxes or drop-downs; it scrolls the page instead."""
    TYPES = (QtWidgets.QAbstractSlider, QtWidgets.QAbstractSpinBox, QtWidgets.QComboBox)

    def eventFilter(self, obj, event):
        if (event.type() == QtCore.QEvent.Wheel and isinstance(obj, self.TYPES)
                and not isinstance(obj, QtWidgets.QScrollBar)):
            w = obj.parentWidget()
            while w is not None and not isinstance(w, QtWidgets.QAbstractScrollArea):
                w = w.parentWidget()
            if w is not None:
                bar = w.horizontalScrollBar() if event.angleDelta().x() and not event.angleDelta().y() \
                    else w.verticalScrollBar()
                QtCore.QCoreApplication.sendEvent(bar, event)
            return True
        return False


# ---------------------------------------------------------------------------- camera pose
CAMERA_MODE = "/usercamera/Mode"         # 0 Off, 1 Photo, 2 Stream, 3 Emoji, 4 Multilayer, 5 Print, 6 Drone
MODE_PRINT = 5
POSE_ADDR = "/usercamera/Pose"          # x, y, z (m, world) + Euler x, y, z (degrees, Unity)
AUTO_LEVEL_PITCH = "/usercamera/AutoLevelPitch"
AUTO_LEVEL_ROLL = "/usercamera/AutoLevelRoll"
FLY_SPEED = "/usercamera/FlySpeed"
# VRChat says the speed itself (0.1 to 15), but takes how far along its slider that is (0 to 1), and the slider is
# curved. (how far along, the speed VRChat's camera menu shows): measured in VRChat at 0.1, 0.3, 1.1,
# 3.1, 4, 5, 6, 6.1, 8.8, 12.5 and 15, a smooth line between
FLY_CURVE = (
             (0.1062, 0.1), (0.1363, 0.3), (0.2, 0.621), (0.25, 0.879), (0.281, 1.1), (0.3, 1.31), (0.35, 2.172),
             (0.4, 3.02), (0.4066, 3.1), (0.45, 3.501), (0.5, 3.913), (0.5089, 4), (0.55, 4.466), (0.5914, 5),
             (0.6, 5.118), (0.65, 5.864), (0.6594, 6), (0.6667, 6.101), (0.7, 6.667), (0.75, 7.67), (0.8, 8.8),
             (0.85, 10.048), (0.9, 11.46), (0.9333, 12.499), (0.95, 13.067), (1, 15))


def fly_to_share(speed):
    """What to send for a speed."""
    shares, speeds = zip(*FLY_CURVE)
    return float(np.interp(speed, speeds, shares))


def wrap180(a):
    return (a + 180.0) % 360.0 - 180.0


def euler_basis(ex, ey, ez):
    """Camera right / up / forward in world space for Unity Euler angles (degrees).
    Unity applies Z (roll), then X (pitch), then Y (yaw): R = Ry * Rx * Rz."""
    x, y, z = (math.radians(v) for v in (ex, ey, ez))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    ry = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))
    rx = ((1, 0, 0), (0, cx, -sx), (0, sx, cx))
    rz = ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))

    def mul(a, b):
        return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))

    m = mul(mul(ry, rx), rz)
    col = lambda j: (m[0][j], m[1][j], m[2][j])
    return col(0), col(1), col(2)          # right, up, forward


class FlowLayout(QtWidgets.QLayout):
    """Lays widgets out left to right and wraps onto more rows when there isn't room, so a
    narrow window never needs a sideways scrollbar. Spare room on each row goes to items
    whose horizontal size policy can expand."""

    def __init__(self, parent=None, hspacing=8, vspacing=6):
        super().__init__(parent)
        self.items = []
        self.hs, self.vs = hspacing, vspacing
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self.items.append(item)

    def count(self):
        return len(self.items)

    def itemAt(self, i):
        return self.items[i] if 0 <= i < len(self.items) else None

    def takeAt(self, i):
        return self.items.pop(i) if 0 <= i < len(self.items) else None

    def expandingDirections(self):
        return Qt.Orientations(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self.do_layout(QtCore.QRect(0, 0, width, 0), apply=False)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self.do_layout(rect, apply=True)

    def sizeHint(self):
        w = h = 0
        for it in self.visible():
            sh = it.sizeHint()
            w += sh.width() + (self.hs if w else 0)
            h = max(h, sh.height())
        m = self.contentsMargins()
        return QtCore.QSize(w + m.left() + m.right(), h + m.top() + m.bottom())

    def minimumSize(self):
        size = QtCore.QSize()
        for it in self.visible():
            size = size.expandedTo(it.minimumSize())
        m = self.contentsMargins()
        return size + QtCore.QSize(m.left() + m.right(), m.top() + m.bottom())

    def visible(self):
        return [it for it in self.items if not (it.widget() and it.widget().isHidden())]

    def do_layout(self, rect, apply):
        m = self.contentsMargins()
        r = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        rows, row, used = [], [], 0
        for it in self.visible():
            w = max(it.sizeHint().width(), it.minimumSize().width())
            w = min(w, r.width()) if r.width() > 0 else w
            if row and used + self.hs + w > r.width():
                rows.append((row, used))
                row, used = [], 0
            used += (self.hs if row else 0) + w
            row.append((it, w))
        if row:
            rows.append((row, used))
        y = r.y()
        for row, used in rows:
            h = max(it.sizeHint().height() for it, _ in row)
            grow = [it for it, _ in row
                    if it.widget() is not None
                    and (it.widget().sizePolicy().horizontalPolicy().value
                         & QtWidgets.QSizePolicy.PolicyFlag.ExpandFlag.value)]
            extra = max(0, r.width() - used) // len(grow) if grow else 0
            x = r.x()
            if apply:
                for it, w in row:
                    w2 = w + (extra if it in grow else 0)
                    it.setGeometry(QtCore.QRect(x, y + (h - it.sizeHint().height()) // 2,
                                                w2, it.sizeHint().height()))
                    x += w2 + self.hs
            y += h + self.vs
        return y - self.vs - r.y() + m.top() + m.bottom() if rows else 0


def hbox(*widgets, spacing=6):
    """A small widget holding a few widgets side by side, so they wrap together."""
    w = QtWidgets.QWidget()
    lay = QtWidgets.QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(spacing)
    for x in widgets:
        lay.addWidget(x)
    return w


class TwoColumns(QtWidgets.QWidget):
    """Two columns of sections side by side; stacked into one column (left above right) when
    the width can't fit both, so a narrow window scrolls down instead of sideways."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.cols = []
        for _ in range(2):
            w = QtWidgets.QWidget()
            lay = QtWidgets.QVBoxLayout(w)
            lay.setContentsMargins(0, 0, 0, 0)
            self.cols.append(w)
        self.left, self.right = self.cols[0].layout(), self.cols[1].layout()
        self.grid = QtWidgets.QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(10)
        self.stacked = None
        self.arrange(False)

    def arrange(self, stacked):
        if stacked == self.stacked:
            return
        self.stacked = stacked
        for w in self.cols:
            self.grid.removeWidget(w)
        if stacked:
            self.grid.addWidget(self.cols[0], 0, 0)
            self.grid.addWidget(self.cols[1], 1, 0)
            self.grid.setColumnStretch(1, 0)
        else:
            self.grid.addWidget(self.cols[0], 0, 0, Qt.AlignTop)
            self.grid.addWidget(self.cols[1], 0, 1, Qt.AlignTop)
            self.grid.setColumnStretch(1, 1)
        self.grid.setColumnStretch(0, 1)
        for w in self.cols:
            w.show()

    def two_wide(self):
        return (self.cols[0].minimumSizeHint().width() + self.cols[1].minimumSizeHint().width()
                + self.grid.horizontalSpacing())

    def minimumSizeHint(self):
        return QtCore.QSize(max(c.minimumSizeHint().width() for c in self.cols), 0)

    def resizeEvent(self, e):
        self.arrange(e.size().width() < self.two_wide())
        super().resizeEvent(e)


class PosePanel(QtWidgets.QGroupBox):
    """Moves and turns the VRChat camera through /usercamera/Pose (world space)."""
    STEPS = [("1 cm", 0.01), ("5 cm", 0.05), ("25 cm", 0.25), ("1 m", 1.0)]

    def __init__(self, ctl):
        super().__init__("Camera Pose")
        self.ctl = ctl
        self.pose = None                    # [x, y, z, ex, ey, ez] as VRChat reports it
        self.touched = 0.0
        self.frozen_roll = None             # Freeze Roll: the roll (Euler z) to hold, else None
        self.last_fix = 0.0
        self.fix_soon, self.fix_after, self.fix_late = (QtCore.QTimer(self) for _ in range(3))
        for t in (self.fix_soon, self.fix_after, self.fix_late):
            t.setSingleShot(True)
            t.timeout.connect(self.send_fix)
        self.send_timer = QtCore.QTimer(self)
        self.send_timer.setSingleShot(True)
        self.send_timer.setInterval(30)
        self.send_timer.timeout.connect(self.send_pose)

        outer = QtWidgets.QVBoxLayout(self)
        settings = ctl.app_settings if ctl is not None else {}
        self.show_box = QtWidgets.QCheckBox("Show Pose Controls")
        self.show_box.setToolTip("Shows or hides everything in Camera Pose (Freeze Roll keeps working while hidden)")
        outer.addWidget(self.show_box)
        self.body = QtWidgets.QWidget()
        inner = QtWidgets.QVBoxLayout(self.body)
        inner.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.body)
        cols = FlowLayout(hspacing=18, vspacing=10)   # columns wrap when the window is narrow
        inner.addLayout(cols)
        angle_w = QtWidgets.QWidget()
        angle_w.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Preferred)
        grid = QtWidgets.QGridLayout(angle_w)     # angles
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setColumnStretch(1, 1)
        cols.addWidget(angle_w)
        pos_w = QtWidgets.QWidget()
        pgrid = QtWidgets.QGridLayout(pos_w)      # position
        pgrid.setContentsMargins(0, 0, 0, 0)
        pgrid.setColumnStretch(1, 1)
        cols.addWidget(pos_w)
        self.angle = {}
        for r, (key, label, lo, hi, tip) in enumerate([
                ("pitch", "Pitch", -90, 90, "Tilt up (+) or down (-), in degrees"),
                ("yaw", "Yaw", -180, 180, "Turn left / right, in degrees"),
                ("roll", "Roll", -180, 180, "Rotate around the lens, in degrees. 0 = level")]):
            lab = QtWidgets.QLabel(label)
            lab.setToolTip(tip)
            sl = QtWidgets.QSlider(Qt.Horizontal)
            sl.setRange(lo * 10, hi * 10)
            sl.setMinimumWidth(90)
            sl.setToolTip(tip)
            box = QtWidgets.QDoubleSpinBox()
            box.setRange(lo, hi)
            box.setDecimals(1)
            box.setSingleStep(1.0)
            box.setSuffix("°")
            box.setKeyboardTracking(False)
            box.setMinimumWidth(76)
            zero = QtWidgets.QPushButton("0")
            zero.setFixedWidth(30)
            zero.setToolTip(f"{label} to 0°")
            sl.valueChanged.connect(lambda v, k=key: self.on_angle(k, v / 10.0, from_slider=True))
            box.valueChanged.connect(lambda v, k=key: self.on_angle(k, v, from_slider=False))
            zero.clicked.connect(lambda _=False, k=key: self.on_angle(k, 0.0, from_slider=False, update=True))
            grid.addWidget(lab, r, 0)
            grid.addWidget(sl, r, 1)
            grid.addWidget(box, r, 2)
            grid.addWidget(zero, r, 3)
            self.angle[key] = (sl, box)

        self.pos = []
        for i, axis in enumerate("XYZ"):
            b = QtWidgets.QDoubleSpinBox()
            b.setRange(-99999, 99999)
            b.setDecimals(3)
            b.setSingleStep(0.05)
            b.setSuffix(" m")
            # sized for everyday values like "-1234.567 m" rather than the full range
            b.setFixedWidth(b.fontMetrics().horizontalAdvance("-1234.567 m") + 34)
            b.setKeyboardTracking(False)
            b.setToolTip(f"World {axis} position")
            b.valueChanged.connect(self.on_position)
            pgrid.addWidget(QtWidgets.QLabel(axis), i, 0)
            pgrid.addWidget(b, i, 1)
            self.pos.append(b)

        move_w = QtWidgets.QWidget()
        move = QtWidgets.QGridLayout(move_w)
        move.setContentsMargins(0, 0, 0, 0)
        move.setSpacing(4)
        for (text, vec, tip), (r_, c_) in zip(
                [("Fwd", (0, 0, 1), "Forward (where the camera looks)"), ("▲", (0, 1, 0), "Up"),
                 ("Back", (0, 0, -1), "Back"),
                 ("◀", (-1, 0, 0), "Left"), ("▼", (0, -1, 0), "Down"), ("▶", (1, 0, 0), "Right")],
                [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)]):
            b = QtWidgets.QPushButton(text)
            b.setToolTip(f"Move {tip.lower()} relative to the camera")
            b.setAutoRepeat(True)
            b.setAutoRepeatDelay(350)
            b.setAutoRepeatInterval(60)
            b.clicked.connect(lambda _=False, v=vec: self.nudge(v))
            move.addWidget(b, r_, c_)
        self.step = QtWidgets.QComboBox()
        for label, _ in self.STEPS:
            self.step.addItem(label)
        self.step.setCurrentIndex(1)
        self.step.setToolTip("How far each Move click goes")
        step_row = QtWidgets.QHBoxLayout()
        step_row.addWidget(QtWidgets.QLabel("Step"))
        step_row.addWidget(self.step, 1)
        move.addLayout(step_row, 2, 0, 1, 3)
        cols.addWidget(move_w)

        opts_w = QtWidgets.QWidget()
        opts = QtWidgets.QVBoxLayout(opts_w)
        opts.setContentsMargins(0, 0, 0, 0)
        level = QtWidgets.QPushButton("Level")
        level.setToolTip("Pitch and roll to 0°")
        level.clicked.connect(self.level)
        opts.addWidget(level)
        self.auto_pitch = QtWidgets.QCheckBox("Auto-level pitch")
        self.auto_roll = QtWidgets.QCheckBox("Auto-level roll")
        for cb, addr in ((self.auto_pitch, AUTO_LEVEL_PITCH), (self.auto_roll, AUTO_LEVEL_ROLL)):
            cb.setToolTip("VRChat's own setting. Turn it off to set this angle by hand, or the\n"
                          "camera will level itself again.")
            cb.clicked.connect(lambda on, a=addr: self.ctl.client.send_message(a, bool(on)))
            opts.addWidget(cb)
        self.freeze_roll = QtWidgets.QCheckBox("Freeze Roll")
        self.freeze_roll.setToolTip(
            "Holds the camera's roll where it is now. If anything tilts it (moving or turning the\n"
            "camera in VRChat), the app turns it straight back. Change Roll here (or press Level)\n"
            "to hold a different angle. Turns VRChat's Auto-level roll off. Works while this\n"
            "window is open.")
        self.freeze_roll.toggled.connect(self.on_freeze_roll)
        opts.addWidget(self.freeze_roll)
        opts.addStretch(1)
        cols.addWidget(opts_w)

        self.note = QtWidgets.QLabel()
        self.note.setWordWrap(True)
        self.note.setStyleSheet("color: #8a8a8a;")
        inner.addWidget(self.note)
        self.set_enabled(False)
        self.show_box.setChecked(bool(settings.get("show_pose_controls", False)))
        self.body.setVisible(self.show_box.isChecked())
        self.show_box.toggled.connect(self.body.setVisible)
        self.show_box.toggled.connect(lambda on: settings.__setitem__("show_pose_controls", on))

    # ---- state
    def set_enabled(self, on):
        for sl, box in self.angle.values():
            sl.setEnabled(on)
            box.setEnabled(on)
        for b in self.pos:
            b.setEnabled(on)
        self.note.setText(
            "Moves the camera in world space. VRChat only applies it while its camera is open and "
            "showing, and works best when the camera isn't attached to you."
            if on else "Waiting for the camera's position from VRChat - open the camera in VRChat "
                       "(or press Sync in the main window) to enable these.")

    def angles(self):
        ex, ey, ez = self.pose[3:6]
        return {"pitch": -wrap180(ex), "yaw": wrap180(ey), "roll": wrap180(ez)}

    def show_pose(self):
        a = self.angles()
        for key, (sl, box) in self.angle.items():
            for w in (sl, box):
                w.blockSignals(True)
            sl.setValue(round(a[key] * 10))
            box.setValue(a[key])
            for w in (sl, box):
                w.blockSignals(False)
        for b, v in zip(self.pos, self.pose[:3]):
            b.blockSignals(True)
            b.setValue(v)
            b.blockSignals(False)

    def is_editing(self):
        return time.time() - self.touched < USER_HOLD_S or self.send_timer.isActive()

    def incoming_pose(self, values):
        if not isinstance(values, (list, tuple)) or len(values) != 6:
            return
        if self.is_editing():
            return                          # you're moving it right now
        first = self.pose is None
        self.pose = [float(v) for v in values]
        if first:
            self.set_enabled(True)
        self.hold_roll()
        self.show_pose()

    # ---- Freeze Roll
    def on_freeze_roll(self, on):
        if not on:
            self.frozen_roll = None
            for t in (self.fix_soon, self.fix_after, self.fix_late):
                t.stop()
            return
        self.frozen_roll = self.pose[5] % 360.0 if self.pose is not None else None
        if self.auto_roll.isChecked():      # VRChat would keep levelling it
            self.auto_roll.setChecked(False)
            self.ctl.client.send_message(AUTO_LEVEL_ROLL, False)

    def hold_roll(self):
        """Put the roll back if VRChat reports it drifted from the frozen angle."""
        if not self.freeze_roll.isChecked() or self.pose is None:
            return
        if self.frozen_roll is None:        # frozen before VRChat had sent a pose
            self.frozen_roll = self.pose[5] % 360.0
            return
        if abs(wrap180(self.pose[5] - self.frozen_roll)) < 0.05:
            return
        self.pose[5] = self.frozen_roll
        # Send now (at most 20 a second; a correction that comes too soon is delayed, never
        # dropped), then again 0.3 s and 1 s after the reports stop: VRChat can ignore a pose
        # sent while the camera is still being moved, and may not report again afterwards.
        wait = 0.05 - (time.time() - self.last_fix)
        if wait <= 0:
            self.send_fix()
        else:
            self.fix_soon.start(int(wait * 1000) + 1)
        self.fix_after.start(300)
        self.fix_late.start(1000)

    def send_fix(self):
        if not self.freeze_roll.isChecked() or self.pose is None or self.frozen_roll is None:
            return
        if self.is_editing():
            return                          # you're setting it yourself right now
        self.pose[5] = self.frozen_roll
        self.last_fix = time.time()
        self.ctl.client.send_message(POSE_ADDR, [float(v) for v in self.pose])
        self.ctl.last_pose = list(self.pose)

    def incoming_toggle(self, addr, value):
        cb = self.auto_pitch if addr == AUTO_LEVEL_PITCH else self.auto_roll
        cb.blockSignals(True)
        cb.setChecked(bool(value))
        cb.blockSignals(False)
        if addr == AUTO_LEVEL_ROLL and value and self.freeze_roll.isChecked():
            self.freeze_roll.setChecked(False)  # auto-level turned on in VRChat: it wins

    # ---- edits
    def on_angle(self, key, value, from_slider, update=False):
        if self.pose is None:
            return
        sl, box = self.angle[key]
        other = box if from_slider else sl
        other.blockSignals(True)
        if from_slider:
            box.setValue(value)
        else:
            sl.setValue(round(value * 10))
        other.blockSignals(False)
        if update:
            box.blockSignals(True)
            box.setValue(value)
            box.blockSignals(False)
        if key == "pitch":
            self.pose[3] = (-value) % 360.0
        elif key == "yaw":
            self.pose[4] = value % 360.0
        else:
            self.pose[5] = value % 360.0
            if self.frozen_roll is not None:
                self.frozen_roll = self.pose[5]
        self.queue()

    def on_position(self, _v):
        if self.pose is None:
            return
        self.pose[:3] = [b.value() for b in self.pos]
        self.queue()

    def nudge(self, local):
        if self.pose is None:
            return
        dist = self.STEPS[self.step.currentIndex()][1]
        right, up, fwd = euler_basis(*self.pose[3:6])
        for i in range(3):
            self.pose[i] += dist * (local[0] * right[i] + local[1] * up[i] + local[2] * fwd[i])
        self.show_pose()
        self.queue()

    def level(self):
        if self.pose is None:
            return
        self.pose[3] = 0.0
        self.pose[5] = 0.0
        if self.frozen_roll is not None:
            self.frozen_roll = 0.0
        self.show_pose()
        self.queue()

    def queue(self):
        self.touched = time.time()
        if not self.send_timer.isActive():
            self.send_timer.start()

    def send_pose(self):
        if self.pose is not None:
            self.ctl.client.send_message(POSE_ADDR, [float(v) for v in self.pose])
            self.ctl.last_pose = list(self.pose)
            self.touched = time.time()


class HideMe(QtCore.QObject):
    """Hide My Avatar: an ordinary avatar parameter (also in the game's menu). Hidden until it's unticked,
    whether the VRChat camera is open or not. HIDE_APP_ADDR at 0 is what lets it: Builds 151 to 154 used
    it to show the avatar while the camera was closed."""

    def __init__(self, ctl):
        super().__init__(ctl)
        self.ctl, self.row = ctl, ctl.rows[HIDE_ME.addr]
        self.was = False
        self.known = True                       # False: this avatar's LensFX is too old for it
        self.row.shown.connect(self.update)
        self.show_note()

    def on(self):
        return self.row.wire() > 0.5

    def update(self, _on=None):
        """The box changed, here or in game."""
        if self.on() != self.was:
            self.was = self.on()
            if self.was:
                self.ctl.client.send_message(HIDE_APP_ADDR, 0.0)
        self.show_note()

    def on_values(self, values):
        """What the avatar has, read when the app starts and when the avatar changes."""
        if any(a.startswith(P) for a in values):
            self.known = HIDE_ME.addr in values
            self.show_note()

    def show_note(self):
        text = ""
        if self.on() and not self.known:
            text = "The LensFX on this avatar can't do this yet. Install the package of Build 151 or newer and upload."
        if text != self.ctl.hide_note.text() or self.ctl.hide_note.isHidden() != (not text):
            self.ctl.hide_note.setText(text)
            self.ctl.hide_note.setVisible(bool(text))

    def off(self):
        """Unticks it: the avatar changed, or the app is closing."""
        if self.on():
            self.ctl.pending.pop(HIDE_ME.addr, None)
            self.row.set_wire(0.0)
            self.ctl.client.send_message(HIDE_ME.addr, 0.0)


# ---------------------------------------------------------------------------- VR Mode
VR_PICTURES = (("Round", "Round"), ("Square", "4 Blades"), ("Star", "Star"), ("Heart", "Heart"), ("Paw", "Paw Print"),
               ("Fish", "Fish"))        # the bokeh shapes offered there: its name, DOF_SHAPE's name


def vr_exposure(p):
    """Place on the Exposure slider (0..1) -> EV: 0 in the middle, +4 at the right end, -10 at the left.
    Near 0 both directions move equally fast."""
    q = 1.0 - 2.0 * p
    return -4.0 * q if q <= 0 else -(4.0 * q + 6.0 * q ** 3)


def vr_exposure_at(ev):
    if ev >= 0:
        return 0.5 + ev / 8.0
    lo, hi = 0.0, 0.5
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if vr_exposure(mid) < ev else (lo, mid)
    return (lo + hi) / 2


def pip_install(package):
    """(worked, what pip said) for a package put into this Python; it can be imported right after."""
    try:
        result = subprocess.run(pip_command(package), capture_output=True, text=True,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        ok, log = result.returncode == 0, (result.stdout or "") + (result.stderr or "")
    except OSError as e:
        ok, log = False, str(e)
    if ok:
        import site
        importlib.invalidate_caches()
        if site.getusersitepackages() not in sys.path:
            sys.path.append(site.getusersitepackages())
    return ok, log


class GripZoom:
    """R Grip + R Stick to Zoom, LR Grip (both held) + R Stick for Exposure (`want` = which of the two are on):
    reads the controllers through SteamVR, beside VRChat, which gets the same input as always. A thread of its own connects as an overlay app, but only once SteamVR runs (it's
    never started from here), and lets go when SteamVR ends. moved(what, amount) gets "zoom" and how far
    (natural logarithm) or "exposure" and how many EV, changed() is called when `words`, how it's going, changes, installed(ok) after
    installing. All three come from a helper thread."""
    KEY = "lensfx.controller"           # what SteamVR calls this app; its controller settings list it by name
    DEAD = 0.2                          # so far the stick may rest off its middle
    # pushed all the way, for a second: the zoom triples (from 20 to 300 in 2.5 s), the exposure moves 2 EV
    SPEED = {"zoom": 1.1, "exposure": 2.0}
    TICK_S, RETRY_S, AFTER_QUIT_S = 1 / 60, 3.0, 15.0
    SET, HOLD, MOVE = "/actions/zoom", "/actions/zoom/in/hold", "/actions/zoom/in/move"
    HOLD_EV = "/actions/zoom/in/hold_exposure"
    # controller type: (stick, how it's read, grip, how it's read), as in Valve's own bindings for these
    PADS = {"knuckles": ("thumbstick", "joystick", "grab", {"force_hold_threshold": "0.02", "force_release_threshold": "0.01"}),
            "oculus_touch": ("joystick", "joystick", "button", {"click_activate_threshold": "0.6", "click_deactivate_threshold": "0.5"}),
            "vive_controller": ("trackpad", "trackpad", "button", {}),
            "holographic_controller": ("joystick", "joystick", "button", {}),
            "hpmotioncontroller": ("joystick", "joystick", "button", {"click_activate_threshold": "0.6", "click_deactivate_threshold": "0.5"}),
            "vive_cosmos_controller": ("joystick", "joystick", "button", {}),
            "frame_controller": ("thumbstick", "joystick", "button", {"click_activate_threshold": "0.6", "click_deactivate_threshold": "0.5"})}
    lock = threading.Lock()             # one connection at a time, also while an earlier one still ends

    def __init__(self, moved, changed, installed):
        self.moved, self.changed, self.installed = moved, changed, installed
        self.want = frozenset()
        self.words, self.asked, self.installing = "", False, False
        self.thread, self.quit = None, threading.Event()

    def available(self):
        return importlib.util.find_spec("openvr") is not None

    def say(self, words):
        if words != self.words:
            self.words = words
            self.changed()

    def use(self, want):
        """Which binds are on now: "zoom", "exposure", both or none."""
        self.want = frozenset(want)
        if self.want:
            self.start()
        else:
            self.stop()

    def start(self):
        if self.thread is None and self.available():
            self.quit = threading.Event()
            self.thread = threading.Thread(target=self.run, args=(self.quit,), daemon=True)
            self.thread.start()

    def stop(self):
        thread, self.thread = self.thread, None
        self.quit.set()
        self.asked = False
        if thread is not None:
            thread.join(2.0)
        if not self.installing:
            self.words = ""

    def install(self):
        """The first press asks, the second one does it."""
        if self.installing:
            return
        if not self.asked:
            self.asked = True
            return self.say("OpenVR package required to communicate, click to install.")
        self.installing = True
        self.say("Installing the openvr package ...")

        def work():
            ok, _log = pip_install("openvr")
            ok = ok and self.available()
            self.asked = self.installing = False
            self.say("" if ok else "Couldn't install it. Open a terminal and run:  python -m pip install openvr")
            self.installed(ok)
        threading.Thread(target=work, daemon=True).start()

    @classmethod
    def rate(cls, x, y, what="zoom"):
        """Stick position -> change per second. A push more sideways than up or down is a turn."""
        push = (abs(y) - cls.DEAD) / (1 - cls.DEAD)
        if push <= 0 or abs(x) > abs(y):
            return 0.0
        return math.copysign(cls.SPEED[what] * min(push, 1.0) ** 1.5, y)

    # ---- all below runs in the thread
    def files(self):
        """What SteamVR reads: this app's name, its actions, and which buttons they are on each controller."""
        folder = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "LensFX Controller", "SteamVR")
        os.makedirs(folder, exist_ok=True)

        def write(name, data):
            path = os.path.join(folder, name)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=1)
            return path
        hand = "/user/hand/right/input/"
        for pad, (stick, mode, grip, limits) in self.PADS.items():
            holds = [{"path": f"/user/hand/{side}/input/grip", "mode": grip, **({"parameters": limits} if limits else {}),
                      "inputs": {"grab" if grip == "grab" else "click": {"output": action}}}
                     for side, action in (("right", self.HOLD), ("left", self.HOLD_EV))]
            write(f"{pad}.json", {
                "name": "LensFX Controller", "description": "Right grip + right stick zooms the VRChat camera, "
                                                               "both grips + right stick change its exposure",
                "controller_type": pad, "app_key": self.KEY, "bindings": {self.SET: {"sources": [
                    *holds, {"path": hand + stick, "mode": mode, "inputs": {"position": {"output": self.MOVE}}}]}}})
        actions = write("actions.json", {
            "default_bindings": [{"controller_type": pad, "binding_url": f"{pad}.json"} for pad in self.PADS],
            "actions": [{"name": self.HOLD, "type": "boolean"}, {"name": self.HOLD_EV, "type": "boolean"},
                        {"name": self.MOVE, "type": "vector2"}],
            "action_sets": [{"name": self.SET, "usage": "leftright"}],
            "localization": [{"language_tag": "en_US", self.SET: "Camera Zoom and Exposure",
                              self.HOLD: "Hold to Zoom", self.HOLD_EV: "Hold as Well for Exposure",
                              self.MOVE: "Zoom / Exposure Up and Down"}]})
        app = write("lensfx.vrmanifest", {"source": "builtin", "applications": [{
            "app_key": self.KEY, "launch_type": "binary", "binary_path_windows": sys.executable,
            "arguments": f'"{os.path.abspath(__file__)}"', "is_dashboard_overlay": True, "action_manifest_path": actions,
            "strings": {"en_us": {"name": "LensFX Controller", "description": "Controls LensFX and the VRChat camera"}}}]})
        return actions, app

    def run(self, quit_):
        with self.lock:
            try:
                import openvr
            except Exception as e:                      # its DLL doesn't load
                return self.tell(quit_, f"The openvr package doesn't work here: {e}")
            wait = 0.0
            while not quit_.wait(wait):
                wait = self.RETRY_S
                try:
                    if self.running(openvr):
                        wait = self.serve(openvr, quit_)
                    else:
                        self.tell(quit_, "Waiting for SteamVR")
                except Exception as e:                  # (openvr's errors have names like InitError_...)
                    self.tell(quit_, f"SteamVR didn't connect: {str(e) or type(e).__name__}")

    def tell(self, quit_, words):
        if not quit_.is_set():
            self.say(words)

    LET_GO_S = 0.15                     # after the exposure, the zoom waits this long

    @staticmethod
    def held(right, left, want):
        """What the stick moves now. The left grip on top of the right one switches from zoom to exposure."""
        if right and left and "exposure" in want:
            return "exposure"
        return "zoom" if right and "zoom" in want else ""

    @staticmethod
    def state(right, left, want):
        """How it's going, in words. right, left = whether SteamVR sees this controller."""
        if not right or ("exposure" in want and not left):
            return f"SteamVR is on. Waiting for the {'left' if right else 'right'} controller"
        if len(want) > 1:
            return "Ready: right grip + right stick zooms, both grips change exposure"
        return f"Ready: hold {'the right grip' if 'zoom' in want else 'both grips'} and push the right stick forward or back"

    @staticmethod
    def running(openvr):
        """Connecting as a background app never starts SteamVR; as an overlay app it might."""
        try:
            openvr.init(openvr.VRApplication_Background)
        except openvr.OpenVRError:
            return False
        openvr.shutdown()
        return True

    def serve(self, openvr, quit_):
        """Connected: until SteamVR ends or this is switched off. Returns how long to wait before the next try."""
        system = openvr.init(openvr.VRApplication_Overlay)
        try:
            actions, app = self.files()
            try:                                        # only for the name in SteamVR's settings
                openvr.VRApplications().addApplicationManifest(app, True)
                openvr.VRApplications().identifyApplication(os.getpid(), self.KEY)
            except openvr.OpenVRError:
                pass
            vr = openvr.VRInput()
            vr.setActionManifestPath(actions)
            sets = (openvr.VRActiveActionSet_t * 1)()
            sets[0].ulActionSet = vr.getActionSetHandle(self.SET)
            right, left = vr.getActionHandle(self.HOLD), vr.getActionHandle(self.HOLD_EV)
            move, none = vr.getActionHandle(self.MOVE), openvr.k_ulInvalidInputValueHandle
            event, before, what = openvr.VREvent_t(), time.monotonic(), ""
            still = 0.0
            while not quit_.wait(self.TICK_S):
                while system.pollNextEvent(event):
                    if event.eventType == openvr.VREvent_Quit:      # SteamVR closes apps that don't let go in time
                        system.acknowledgeQuit_Exiting()
                        self.tell(quit_, "Waiting for SteamVR")
                        return self.AFTER_QUIT_S
                vr.updateActionState(sets)
                want = self.want
                r, l = (vr.getDigitalActionData(h, none) for h in (right, left))
                stick = vr.getAnalogActionData(move, none)
                now = time.monotonic()
                gone, before = min(now - before, 0.1), now
                if want:
                    self.tell(quit_, self.state(stick.bActive and r.bActive, l.bActive, want))
                was, what = what, self.held(r.bActive and r.bState, l.bActive and l.bState, want)
                if was == "exposure" and what == "zoom":        # both grips let go, the left one a little earlier
                    still = now + self.LET_GO_S
                if what and stick.bActive and now >= still:
                    amount = self.rate(stick.x, stick.y, what) * gone
                    if amount and not quit_.is_set():
                        self.moved(what, amount)
        finally:
            openvr.shutdown()
        return 0.0


class VrSlider:
    """How VR Mode shows one of the main window's sliders."""

    def __init__(self, spec, name, step=1.0, words=None, snap=None, zero=None, scale=None, look=""):
        self.spec, self.name, self.step, self.look = spec, name, step, look
        self.words = words or (lambda v: f"{v:.0f}")
        self.snap = snap                # a value the slider catches on
        self.zero = zero                # the orange part starts here (None = at the left end)
        self.to_pos, self.from_pos = scale or (spec.to_norm, spec.from_norm)


def vr_signed(decimals=0, unit=""):
    return lambda v: (f"{v:+.{decimals}f}" if round(v, decimals) else f"{0:.{decimals}f}") + unit


def vr_shapes():
    """Small outlines of the bokeh shapes, one unit in radius."""
    def ring(n, f):
        return [f(i / n * 2 * math.pi, i) for i in range(n)]

    def pad(x, y, a, b, t):
        return ring(20, lambda q, _i: (x + a * math.cos(q) * math.cos(t) - b * math.sin(q) * math.sin(t),
                                       y + a * math.cos(q) * math.sin(t) + b * math.sin(q) * math.cos(t)))
    outlines = {
        "Round": [ring(40, lambda a, _i: (math.cos(a), math.sin(a)))],
        "Square": [[(-.8, -.8), (.8, -.8), (.8, .8), (-.8, .8)]],
        "Star": [ring(10, lambda a, i: (math.sin(a) * (.45 if i % 2 else 1.05), -math.cos(a) * (.45 if i % 2 else 1.05)))],
        "Heart": [ring(40, lambda a, _i: (math.sin(a) ** 3, -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a)
                                                              - math.cos(4 * a)) / 16))],
        "Paw": [ring(36, lambda q, _i: (.6 * math.cos(q) * (1 + .12 * math.sin(q)),
                                        .5 + .46 * math.sin(q) - .1 * math.cos(2 * q))),
                pad(-.8, -.08, .2, .3, -.45), pad(-.32, -.62, .22, .34, -.12), pad(.32, -.62, .22, .34, .12),
                pad(.8, -.08, .2, .3, .45)],
        "Fish": [[(.62 * math.cos(a) - .3, -.55 * math.sin(a)) for a in
                  [i / 30 * 2 * math.pi for i in range(27, 2, -1)]] + [(.95, .6), (.75, 0), (.95, -.6)]]}
    out = {}
    for name, parts in outlines.items():
        path = QtGui.QPainterPath()
        for part in parts:
            path.addPolygon(QtGui.QPolygonF([QtCore.QPointF(x, y) for x, y in part]))
            path.closeSubpath()
        out[name] = path
    return out


class VrWindow(QtWidgets.QWidget):
    """VR Mode: the camera's picture between two black bars, with large controls for a laser pointer in a
    headset. It works the main window's own controls and takes its picture from the Spout Monitor, which
    stays hidden meanwhile. A single click on a menu button only opens its menu; two quick ones put that
    menu back to what the loaded preset says; dragging it left or right moves its slider. Everything is
    painted on a sheet scaled to the window: 1440 x 810, all picture with the bars see-through over it, or
    with Underscan 1440 x 1040, the bars above and below the picture. `hits` lists what can be pressed on it."""
    W, H = 1440.0, 810.0                # these four as set_layout() has them
    PIC = QtCore.QRectF(0, 0, 1440, 810)
    TOP_H, LOW = 120.0, 700.0           # the top bar's height, and where the bottom bar starts
    TALL = 110.0                        # the bottom bar's height
    SCOPE = 810 * (1 - 16 / 9 / 2.39) / 2       # over the picture both are as high as the 2.39:1 letterbox, for every aspect
    IDLE_MS = 5000                      # without a press the menu closes, and only the picture is left
    DOUBLE_S = 0.5
    FLASH_MS = 1500                     # the AF circle after a click on the picture
    SHAKE = 40                          # so far a laser may wander during a click
    NUDGE = 8                           # a pressed slider moves once the pointer has gone this far ...
    CLICK_S = 0.3                       # ... but let go this soon, without leaving SHAKE, it was only a click
    PEEK_MS = 250                       # Show Focus after the focus was moved, or its slider let go
    PEEKS = ("blur", "af")              # the sliders that show it while they move
    TRACK_H, KNOB_H = 7, 42             # a slider's line and handle
    NOTE_MS = 6000
    LOST_S = 2.5                        # no picture for this long: say why
    HOT, HOT_TEXT, WHITE = QtGui.QColor("#ff6a4a"), QtGui.QColor("#160500"), QtGui.QColor("#ffffff")
    DIM, LINE, SELECTED = QtGui.QColor("#a9afb6"), QtGui.QColor("#34373c"), QtGui.QColor("#24262a")
    OFF, TRACK = QtGui.QColor("#8d949c"), QtGui.QColor("#3a3d42")
    SHADE = QtGui.QColor(0, 0, 0, 115)          # behind the pop-up buttons (45%)
    PANEL = QtGui.QColor(0, 0, 0, 217)
    THIN = QtGui.QColor(255, 255, 255, 38)          # on the see-through bars
    PALE, FAINT = QtGui.QColor("#e3e6ea"), QtGui.QColor("#a4aab1")

    # the menus: what a double click puts back, and the slider
    TOP = ("zoom", "exposure", "blur", "wb", "aspect", "tone", "preset")
    BOTTOM = ("af", "distort", "bloom", "flare", "reflect", "ao", "vignette", "ca")
    NAMES = {"zoom": "Zoom", "exposure": "Exposure", "blur": "Blur", "wb": "White Balance", "aspect": "Aspect",
             "tone": "Tone", "preset": "Preset", "af": "Auto Focus", "distort": "Distort", "bloom": "Bloom",
             "flare": "Flare", "reflect": "Reflect", "ao": "AO", "vignette": "Vignette", "ca": "CA"}
    RESETS = {"zoom": (ZOOM,), "exposure": (EXPOSURE, AE_COMP, AE_ON), "blur": (DOF_APERTURE, DOF_SHAPE, DOF_EXPLODE, DOF_ON),
              "wb": (WB_TEMP, WB_TINT, WB_EXTRA_R, WB_EXTRA_B), "aspect": (POP_OVER_BARS, POP_DEPTH),
              "tone": (DEHAZE, VIBRANCE, SATURATION), "af": (DOF_AF_RADIUS, DOF_AFX, DOF_AFY, DOF_AF), "distort": (DISTORTION,),
              "bloom": (BLOOM_I, BLOOM_ON), "flare": (FLARE_INTENSITY, FLARE_ANGLE, FLARE_SHAPE, FLARE_NEUTRAL, FLARE_ON), "reflect": (SSR_STRENGTH, SSR_ON),
              "ao": (AO_STRENGTH, AO_ON), "vignette": (VIG_AMOUNT,), "ca": (CA,)}
    SWITCH = {"blur": DOF_ON, "bloom": BLOOM_ON, "flare": FLARE_ON, "flare_angle": FLARE_ON, "reflect": SSR_ON, "ao": AO_ON, "af": DOF_AF}
    TONE = ("dehaze", "vibrance", "saturation")         # Tone's sliders, from the top
    FALSE = {"arri": "ARRI", "rainbow": "Rainbow"}       # the toggles under Exposure
    LONG = {"reflect": "Reflections", "ao": "Ambient Occlusion"}
    MORE = (("pause", "Pause Stream"), ("hide", "Hide My Avatar"), ("side", "Before / After"), ("max", "Max Quality"),
            ("bypass", "Bypass"), ("top", "Always on Top"), ("print", "Open as Print"),
            ("full", "Fullscreen"), ("under", "Underscan"),
            ("timeout", "Timeout UI"), ("roll", "Roll Level"), ("pitch", "Pitch Level"),
            ("grip", "R Grip + R Stick to Zoom"), ("grip_ev", "LR Grip + R Stick for Exposure"))    # seven a column
    GRIPS = {"grip": ("zoom", "vr_grip_zoom"), "grip_ev": ("exposure", "vr_grip_exposure")}     # both on at first
    # name, from %, to %, color of the name on black (None = the region's own)
    ARRI = (("Black Clip", 0, 2.5, (208, 90, 255)), ("Near Black", 2.5, 4, (110, 130, 255)),
            ("Middle Gray", 38, 42, None), ("Skin, +1 Stop", 52, 56, None),
            ("Near White", 97, 99, None), ("White Clip", 99, 100, (255, 90, 80)))
    KEY_H, KEY_BAR = 46, 16             # the False Color key: whole height, ARRI's color bar
    RAINBOW = ((0, "Black"), (20, "Dark"), (40, "Middle Gray"), (75, "Bright"), (92, "Near White"))

    def __init__(self, ctl, monitor):
        super().__init__(None, Qt.Window)
        self.ctl, self.mon, self.settings = ctl, monitor, ctl.app_settings
        self.setWindowTitle("LensFX VR Mode")
        self.grips_found, self.grip_asked = False, "grip"       # the openvr package; which bind asked for it
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        self.setMouseTracking(True)
        self.set_layout()
        self.setWindowFlag(Qt.WindowStaysOnTopHint, self.on_top())      # so a click from the headset lands here
        self.sliders = {
            "zoom": VrSlider(ZOOM, "Zoom"),
            "exposure": VrSlider(EXPOSURE, "Exposure", .1, vr_signed(1, " EV"), 0.0, 0.0, (vr_exposure_at, vr_exposure)),
            "comp": VrSlider(AE_COMP, "AE Compensation", .1, vr_signed(1, " EV"), 0.0, 0.0),
            "blur": VrSlider(DOF_APERTURE, "Aperture", .1, lambda v: f"f/{v:.1f}" if v >= .95 else f"f/{v:.2f}"),
            "wb": VrSlider(WB_TEMP, "Temperature", 100, lambda v: f"{v:.0f}K", KELVIN_MID, look="temp"),
            "tint": VrSlider(WB_TINT, "Tint", 1, vr_signed(), 0.0, look="tint"),
            "af": VrSlider(DOF_AF_RADIUS, "Area Radius", 1, lambda v: f"{v:.0f}%"),
            "dehaze": VrSlider(DEHAZE, "Dehaze", 1, vr_signed(), 0.0, 0.0),
            "vibrance": VrSlider(VIBRANCE, "Vibrance", 1, vr_signed(), 0.0, 0.0),
            "saturation": VrSlider(SATURATION, "Saturation", 1, vr_signed(), 0.0, 0.0),
            "distort": VrSlider(DISTORTION, "Distortion", 1, vr_signed(), 0.0, 0.0),
            "bloom": VrSlider(BLOOM_I, "Intensity"),
            "flare": VrSlider(FLARE_INTENSITY, "Intensity", .1, lambda v: f"{v:.1f}%"),
            "flare_angle": VrSlider(FLARE_ANGLE, "Angle", 1, vr_signed(0, "°"), 0.0, 0.0),
            "reflect": VrSlider(SSR_STRENGTH, "Strength", 1, lambda v: f"{v:.0f}%"),
            "ao": VrSlider(AO_STRENGTH, "Strength"),
            "vignette": VrSlider(VIG_AMOUNT, "Amount", 1, vr_signed(), 0.0, 0.0),
            "ca": VrSlider(CA, "Chromatic Aberration")}
        self.shapes = vr_shapes()
        self.sel, self.tint_open = "", False            # the open menu ("" = none), "more" among them
        self.page = 0                                   # of the presets
        self.drag = None                                # the slider being dragged
        self.free = None                                # where on it exactly, between the steps of its value
        self.pull = None                                # that by how far the pointer moves: (from x, from position)
        self.pressed, self.press_at = None, None        # what went down, and where on the sheet
        self.hover = None                               # the pointer, on the sheet
        self.last_click = ("", 0.0, False)              # menu button, when, was Tint open before it
        self.last_slide = None              # the last press on a slider: which, when, where, its switch and value before
        self.flash = False
        self.level = {"roll": False, "pitch": False}    # is that horizon green?
        self.peeking = ""                               # what shows in game because of this window: "focus", "arri", "rainbow"
        self.closed_note = ""                           # the camera menu you used while the camera was closed
        self.note, self.spot = "", None
        self.measuring = ""                             # "", "focus" or "pick"
        self.picking, self.held = False, None           # Pick Manual AWB, and the overlays held off meanwhile
        self.image, self.src_w, self.src_h, self.frame_at = None, 0, 0, 0.0
        self.opened_at = time.monotonic()
        self.pop_mask = False                           # Pop Out here switched the Background Mask on
        self.area_before = None
        self.hits, self.over, self.layer, self.state = [], [], None, None
        self.rims = {}                                  # finished texts, see text()
        self.idle = self.timer(self.IDLE_MS, self.close_menus)
        self.bars, self.woke, self.moved_to = True, 0.0, None       # the button bars: there?, since when, the last pointer place
        self.bars_timer = self.timer(self.IDLE_MS, self.hide_bars)
        self.flash_timer = self.timer(self.FLASH_MS, self.end_flash)
        self.note_timer = self.timer(self.NOTE_MS, self.end_note)
        self.peek_timer = self.timer(self.PEEK_MS, self.end_peek)
        self.watch = QtCore.QTimer(self)                # values can change in game too
        self.watch.setInterval(100)
        self.watch.timeout.connect(self.look)
        geo = self.settings.get("vr_geometry")
        if geo and self.settings.get("remember_windows", True):
            self.restoreGeometry(QtCore.QByteArray.fromHex(geo.encode()))
            if self.settings.get("vr_geometry_underscan", True) != self.underscan():
                self.fit_shape()
        else:
            self.first_size()

    def underscan(self):
        """The bars beside the picture instead of over it."""
        return bool(self.settings.get("vr_underscan", False))

    def set_layout(self):
        on = self.underscan()
        self.TOP_H, self.TALL = (VrWindow.TOP_H, VrWindow.TALL) if on else (self.SCOPE, self.SCOPE)
        self.LOW = self.TOP_H + 810 if on else 810 - self.TALL
        self.H = self.LOW + self.TALL
        self.PIC = QtCore.QRectF(0, self.TOP_H if on else 0, self.W, 810)
        self.layer = None
        self.setMinimumSize(480, round(480 * self.H / self.W))

    def set_underscan(self, on):
        self.settings["vr_underscan"] = bool(on)
        self.set_layout()
        self.fit_shape()
        self.send_size()
        self.wake()
        self.update()

    def fit_shape(self):
        """A normal window takes the sheet's proportions: as wide as it is, if the screen is tall enough."""
        if self.windowState() & (Qt.WindowFullScreen | Qt.WindowMaximized):
            return
        screen = self.screen() or QtGui.QGuiApplication.primaryScreen()
        room = screen.availableGeometry() if screen else QtCore.QRect(0, 0, 1920, 1080)
        w = min(self.width(), int((room.height() - 40) * self.W / self.H))
        self.resize(w, round(w * self.H / self.W))
        low = room.bottom() - self.height()
        if self.y() > low:
            self.move(self.x(), max(room.top() + 30, low))

    def timer(self, ms, slot):
        t = QtCore.QTimer(self)
        t.setSingleShot(True)
        t.setInterval(ms)
        t.timeout.connect(slot)
        return t

    def first_size(self):
        """Full size where it fits, else as large as the screen allows, in the same proportions."""
        screen = QtGui.QGuiApplication.primaryScreen()
        room = screen.availableGeometry() if screen else QtCore.QRect(0, 0, 1920, 1080)
        k = min(1.0, (room.width() - 40) / self.W, (room.height() - 60) / self.H)
        self.resize(round(self.W * k), round(self.H * k))
        self.move(room.center() - QtCore.QPoint(self.width() // 2, self.height() // 2 - 15))

    def on_top(self):
        return bool(self.settings.get("vr_on_top", True))

    def set_on_top(self, on):
        """Without setWindowFlag(): that makes a new window, and an overlay app would lose the one it's showing."""
        self.settings["vr_on_top"] = bool(on)
        flags = self.windowFlags()
        self.overrideWindowFlags(flags | Qt.WindowStaysOnTopHint if on else flags & ~Qt.WindowStaysOnTopHint)
        if self.windowHandle() is not None and not self.isFullScreen():     # (that would end full screen: later)
            self.windowHandle().setFlag(Qt.WindowStaysOnTopHint, on)
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes
            place = ctypes.WinDLL("user32").SetWindowPos
            place.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
            place(int(self.winId()), -1 if on else -2, 0, 0, 0, 0, 0x13)        # (not) topmost; size, place, focus stay

    def set_fullscreen(self, on):
        state = self.windowState()
        self.setWindowState(state | Qt.WindowFullScreen if on else state & ~Qt.WindowFullScreen)
        self.set_on_top(self.on_top())                  # for the window as it is now

    # ---------------------------------------------------------------- opening and closing
    def begin(self):
        """Takes over from the main window: the picture, and what's always so in VR Mode."""
        th = self.mon.thread
        th.frame.connect(self.set_image)
        self.mon.wb_pick.toggled.connect(self.on_pick_toggled)
        self.ctl.focus_light.changed.connect(self.on_focus_light)
        self.send_size()
        self.area_before = self.wire(DOF_AF_AREA)       # the circle is always used here
        self.use_area()
        self.use_grips()
        self.watch.start()
        self.wake()
        self.look()

    def finish(self):
        """Gives everything back."""
        self.end_peek()
        self.stop_pick()
        if self.measuring == "focus":
            self.ctl.focus_light.stop()
        self.mon.pause_btn.setChecked(False)
        for signal, slot in ((self.mon.thread.frame, self.set_image), (self.mon.wb_pick.toggled, self.on_pick_toggled),
                             (self.ctl.focus_light.changed, self.on_focus_light)):
            try:
                signal.disconnect(slot)
            except (RuntimeError, TypeError):
                pass
        for t in (self.watch, self.idle, self.bars_timer, self.flash_timer, self.note_timer, self.peek_timer):
            t.stop()
        if self.area_before is not None and self.wire(DOF_AF_AREA) != self.area_before:
            self.put(DOF_AF_AREA, self.area_before)
        self.settings["vr_geometry"] = bytes(self.saveGeometry().toHex()).decode()
        self.settings["vr_geometry_underscan"] = self.underscan()
        self.ctl.grip.stop()

    def closeEvent(self, e):
        """The window's X: back to the main window, or, started straight in VR Mode, the end of the app."""
        e.ignore()
        QtCore.QTimer.singleShot(0, self.ctl.close_vr)

    def use_area(self):
        if self.wire(DOF_AF_AREA) < 0.5:
            self.put(DOF_AF_AREA, 1.0)

    # ---------------------------------------------------------------- the main window's controls
    def wire(self, spec):
        return self.ctl.rows[spec.addr].wire()

    def on(self, spec):
        return self.wire(spec) > 0.5

    def value(self, key):
        return self.ctl.rows[self.sliders[key].spec.addr].box.value()

    def put(self, spec, wire, final=True):
        row = self.ctl.rows[spec.addr]
        row.set_wire(float(wire))
        self.ctl.on_user_change(spec.addr, row.wire(), final)

    def flip(self, spec):
        self.put(spec, 0.0 if self.on(spec) else 1.0)

    def is_on(self, menu):
        if menu == "vignette":                          # (it has no switch of its own: 0 is off)
            return abs(self.value("vignette")) >= 0.5
        return self.on(self.SWITCH[menu]) if menu in self.SWITCH else True

    def ratio(self):
        r = wire_to_aspect(0.0 if self.ctl.front_on() else self.ctl.rows[ASPECT_ADDR].wire())
        return next((n for n, _name, v in ASPECT_PRESETS if abs(v - r) < 0.005), f"{r:.2f}:1")

    def choice(self, spec):
        w = self.wire(spec)
        return min(spec.options, key=lambda o: abs(o[1] - w))[0]

    def words(self, menu):
        """The value under a menu's name."""
        if menu == "exposure":
            auto = self.on(AE_ON)
            return ("AE " if auto else "") + vr_signed(1)(self.value("comp" if auto else "exposure"))
        if menu == "wb":
            return f"{self.value('wb'):.0f}K"
        if menu == "aspect":
            return self.ratio()
        if menu == "tone":
            return " ".join(f"{key[0].upper()}{round(self.value(key)):+d}" for key in self.TONE)
        if menu == "preset":
            return self.ctl.loaded_preset() or "None"
        return self.sliders[menu].words(self.value(menu)) if self.is_on(menu) else "Off"

    def pop_out(self):
        return self.on(POP_OVER_BARS) and self.on(POP_DEPTH) and not self.ctl.front_on()

    def bypassed(self):
        return self.ctl.bypass_btn.isChecked()

    def main_slider(self, menu):
        """What dragging a menu button moves, "" = nothing (Aspect, Tone and Preset have no single slider)."""
        if menu == "exposure" and self.on(AE_ON):
            return "comp"
        return menu if menu in self.sliders else ""

    REACH = 700                         # dragging a button this far is the whole slider, wherever the button is

    def start_pull(self, at):
        """The button or slider that went down is being dragged: moves its slider from the value it has."""
        kind, name = self.pressed
        key = self.main_slider(name) if kind == "menu" else name
        s, gone = self.sliders[key], self.SHAKE if kind == "menu" else self.NUDGE
        self.drag, self.pressed, self.free = key, None, None
        start = self.press_at.x() + math.copysign(gone, at.x() - self.press_at.x())     # (so it doesn't jump)
        self.pull = (start, clamp(s.to_pos(self.value(key)), 0.0, 1.0), kind == "menu")
        if kind == "menu":
            self.last_click, self.last_slide = ("", 0.0, False), None
            self.sel, self.closed_note = name, ""

    def drag_pos(self, at):
        """Where the slider goes with the pointer there. Dragged itself, its handle moves just as far as the pointer."""
        x, p, button = self.pull
        return p + (at.x() - x) / (self.REACH if button else self.W * .986)

    SNAP = 0.015                        # so close to its middle (or 0) a slider goes there

    def move_slider(self, key, p, final):
        s = self.sliders[key]
        p = clamp(p, 0.0, 1.0)
        if s.snap is not None and abs(p - s.to_pos(s.snap)) < self.SNAP:
            v = s.snap
        else:
            v = s.from_pos(p)
            step = 0.05 if key == "blur" and v < 0.95 else s.step
            v = clamp(round(v / step) * step, s.spec.dmin, s.spec.dmax)
        row = self.ctl.rows[s.spec.addr]
        if final or abs(row.box.value() - v) > 1e-6:
            row.set_display(v)
            self.ctl.on_user_change(s.spec.addr, row.wire(), final)
        if key in self.SWITCH and not self.on(self.SWITCH[key]):
            self.put(self.SWITCH[key], 1.0)             # moving an effect's slider switches it on
        if key == "af":
            self.use_area()
        self.peek(key, final)
        self.need_camera(key)

    # ---- VRChat takes Zoom and Exposure only while its camera is open
    CAMERA_MENUS = ("zoom", "exposure")

    def camera_closed(self):
        """Only if VRChat says so; not heard from it yet isn't closed."""
        return self.ctl.camera_mode == 0

    def need_camera(self, menu):
        """After a change in this menu: says so if VRChat didn't take it. Stays until the menu closes or the camera opens."""
        if menu in self.CAMERA_MENUS and self.camera_closed():
            self.closed_note = menu

    def closed_words(self):
        if self.closed_note and not self.camera_closed():
            self.closed_note = ""
        if not self.closed_note or self.closed_note != self.sel:
            return ""
        return f"Open your VRChat camera first. VRChat ignores {self.NAMES[self.sel]} changes while it's closed."

    # ---- Show Focus in game while the focus is adjusted, a false color while the exposure is; their toggles stay
    def false_state(self, key):
        """ARRI or Rainbow: "Off", "Adjust Only" (while you change the exposure here) or "Always On"."""
        if self.choice(FALSE_COLOR) == self.FALSE[key]:
            return "Always On"
        return "Adjust Only" if self.settings.get("vr_false_adjust", "") == key else "Off"

    def next_false(self, key):
        """One of the two at a time: the other one goes off."""
        state = self.false_state(key)
        self.end_peek()
        self.settings["vr_false_adjust"] = key if state == "Off" else ""
        self.put(FALSE_COLOR, dict(FALSE_COLOR.options)[self.FALSE[key]] if state == "Adjust Only" else 0.0)

    def view_for(self, key):
        """What shows while this slider moves, "" = nothing."""
        if key in ("exposure", "comp"):
            return self.settings.get("vr_false_adjust", "")
        return "focus" if key in self.PEEKS and self.on(DOF_ON) else ""

    def peek(self, key, ending=True):
        """This slider is being adjusted; ending: shows its view only for PEEK_MS from now, else until the next call."""
        view, held = self.view_for(key), self.ctl.held_view
        if not view or self.bypassed() or (held and held != self.peeking):
            return                                      # nothing to show, or a held key shows its own view
        self.ctl.show_view(view)
        self.peeking = view if self.ctl.held_view == view else ""       # not with the camera closed or during a photo
        self.peek_timer.stop()
        if ending:
            self.peek_timer.start()

    def end_peek(self):
        self.peek_timer.stop()
        if self.peeking:
            if self.ctl.held_view == self.peeking:
                self.ctl.show_view(None)
            self.peeking = ""

    def slider_to_preset(self, key, switch):
        """Two quick clicks on a slider: only its own value, and its effect on or off as before the first click."""
        spec = self.sliders[key].spec
        saved = self.ctl.preset_values()
        self.put_slider(key, float(saved.get(spec.addr, spec.default_wire)), switch)

    def put_slider(self, key, wire, switch):
        values = {self.sliders[key].spec.addr: wire}
        if switch is not None:
            values[self.SWITCH[key].addr] = switch
        self.ctl.set_values(values)
        if key == "exposure":
            self.ctl.push_exposure_match()
        self.peek(key)
        self.need_camera(key)

    def second_press(self, key, at):
        """Is this press the second of two quick clicks on the same place of a slider?"""
        last, self.last_slide = self.last_slide, None
        now = time.monotonic()
        if last and last[0] == key and now - last[1] < self.DOUBLE_S and abs(at.x() - last[2]) <= self.SHAKE:
            self.slider_to_preset(key, last[3])
            return True
        self.last_slide = (key, now, at.x(), self.wire(self.SWITCH[key]) if key in self.SWITCH else None,
                           self.wire(self.sliders[key].spec))
        return False

    def to_preset(self, menu):
        """Two quick clicks: everything in this menu as the loaded preset has it (none loaded: as LensFX starts)."""
        if menu == "preset":
            if self.ctl.loaded_preset():
                self.load(self.ctl.loaded_preset())
            return
        saved = self.ctl.preset_values()
        values = {s.addr: float(saved.get(s.addr, s.default_wire)) for s in self.RESETS[menu]}
        if menu == "aspect":
            values[ASPECT_ADDR] = float(saved.get(ASPECT_ADDR, 0.0))
            self.pop_mask = False
        self.ctl.set_values(values)
        if menu == "exposure":
            self.ctl.push_exposure_match()
        self.peek("comp" if menu == "exposure" and self.on(AE_ON) else menu)
        self.need_camera(menu)

    def load(self, name):
        self.ctl.preset_box.setCurrentText(name)
        self.ctl.load_preset()
        self.area_before = self.wire(DOF_AF_AREA)
        self.pop_mask = False
        self.use_area()

    def toggle(self, name):
        """One of the on / off buttons."""
        ctl = self.ctl
        if name == "tint":
            self.tint_open = not self.tint_open
        elif name == "auto":
            if not self.on(AE_ON):
                if self.value("exposure"):
                    self.need_camera("exposure")
                self.put(EXPOSURE, 0.0)                 # Auto Exposure works from 0 EV
            self.flip(AE_ON)
        elif name == "pop":
            if self.ctl.front_on():                     # the shader keeps it off
                pass
            elif self.pop_out():
                self.put(POP_OVER_BARS, 0.0)
                if self.pop_mask:
                    self.put(POP_DEPTH, 0.0)
                self.pop_mask = False
            else:                                       # it needs the Background Mask too
                if not self.on(POP_DEPTH):
                    self.pop_mask = True
                    self.put(POP_DEPTH, 1.0)
                self.put(POP_OVER_BARS, 1.0)
        elif name == "explode":
            self.flip(DOF_EXPLODE)
        elif name == "show":
            self.flip(DOF_VIEW)
        elif name == "keep":
            self.settings["vr_keep_af"] = not self.settings.get("vr_keep_af", False)
        elif name == "vignette":
            now = self.value("vignette")
            if self.is_on("vignette"):
                self.settings["vr_vignette"] = now
                self.put(VIG_AMOUNT, VIG_AMOUNT.default_wire)
            else:
                saved = self.ctl.preset_values().get(VIG_AMOUNT.addr)
                want = self.settings.get("vr_vignette") or (VIG_AMOUNT.from_wire(saved) if saved is not None else 0) or -25
                self.put(VIG_AMOUNT, VIG_AMOUNT.to_wire(want))
        elif name == "neutral":
            self.flip(FLARE_NEUTRAL)
        elif name in self.FALSE:
            self.next_false(name)
        elif name == "top":
            self.set_on_top(not self.on_top())
        elif name == "full":
            self.set_fullscreen(not self.isFullScreen())
        elif name == "under":
            self.set_underscan(not self.underscan())
        elif name == "print":
            self.settings["vr_open_print"] = not self.open_print()
        elif name == "timeout":
            self.settings["vr_timeout_ui"] = not self.timeout_ui()
            self.wake()
        elif name in ("roll", "pitch"):
            now = self.LEVELS.index(self.level_look(name))
            self.settings[f"vr_{name}_level"] = self.LEVELS[(now + 1) % len(self.LEVELS)]
        elif name in self.GRIPS:
            self.toggle_grip(name)
        elif name in self.SWITCH:
            self.flip(self.SWITCH[name])
            if name == "af":
                self.use_area()
        elif name == "pause":
            self.mon.pause_btn.setChecked(not self.mon.pause_btn.isChecked())
        elif name == "hide":
            self.flip(HIDE_ME)
        elif name == "side":
            self.flip(SIDE_ON)
        elif name == "max":
            ctl.max_quality_btn.setChecked(not ctl.max_quality_btn.isChecked())
        elif name == "bypass":
            ctl.bypass_btn.setChecked(not ctl.bypass_btn.isChecked())

    def use_grips(self):
        """Reads the controllers for the binds that are on. Without the openvr package, none is."""
        self.grips_found = self.ctl.grip.available()
        self.ctl.grip.use({what for name, (what, _key) in self.GRIPS.items() if self.grip_on(name)})

    def grip_on(self, name):
        return self.grips_found and bool(self.settings.get(self.GRIPS[name][1], True))

    def toggle_grip(self, name):
        """The small extra package they need is only installed when the button is pressed a second time."""
        if self.ctl.grip.available():
            self.settings[self.GRIPS[name][1]] = not self.grip_on(name)
            self.use_grips()
        else:
            self.grip_asked = name
            self.ctl.grip.install()

    def grip_installed(self, ok):
        if ok:
            self.settings[self.GRIPS[self.grip_asked][1]] = True
            self.use_grips()
        self.bump()
        self.look()

    def grip_moved(self, moved):
        """The right stick was pushed with a grip held: (what, how far)."""
        what, amount = moved
        if not self.ctl.camera_open():
            return
        if what == "zoom" and self.drag != "zoom":
            self.ctl.zoom_by(amount)
        elif what == "exposure" and self.drag not in ("exposure", "comp"):
            key = self.main_slider("exposure")          # AE Compensation while Auto Exposure is on
            self.ctl.expose_by(self.sliders[key].spec, amount)
            self.peek(key)
        self.look()

    # ---------------------------------------------------------------- pressing
    def click(self, hit):
        """A button was pressed and let go. hit = (kind, value)."""
        kind, value = hit
        self.closed_note = ""
        before, self.last_click = self.last_click, ("", 0.0, False)
        if kind == "menu" or hit == ("toggle", "tint"):
            now = time.monotonic()
            if before[0] == value and now - before[1] < self.DOUBLE_S:
                if kind == "menu":
                    self.sel = value
                    self.to_preset(value)
                else:
                    self.tint_open = before[2]
                    saved = self.ctl.preset_values()
                    self.put(WB_TINT, saved.get(WB_TINT.addr, WB_TINT.default_wire))
                return self.look()
            self.last_click = (value, now, self.tint_open)
        if kind == "menu":
            if value == "preset" and self.sel != "preset":
                names = self.preset_names()
                now_on = self.ctl.loaded_preset()
                self.page = names.index(now_on) // self.PER_PAGE if now_on in names and len(names) > self.FULL else 0
            self.sel = value
        elif kind == "more":
            self.sel = "" if self.sel == "more" else "more"
        elif kind == "toggle":
            self.toggle(value)
        elif kind == "ratio":
            if not self.ctl.front_on():                 # (the shader keeps 16:9 then)
                self.ctl.rows[ASPECT_ADDR]._preset(value)
        elif kind == "shape":
            self.put(DOF_SHAPE, value)
        elif kind == "streaks":
            self.put(FLARE_SHAPE, value)
        elif kind == "kelvin":                          # exact, so nothing extra from an earlier measurement
            self.put(WB_TEMP, WB_TEMP.to_wire(value))
            for spec in (WB_EXTRA_R, WB_EXTRA_B):
                self.put(spec, spec.default_wire)
        elif kind == "preset":
            self.load(value)
        elif kind == "page":
            self.page = value
        elif kind == "resume":
            self.mon.pause_btn.setChecked(False)
        elif kind == "awb":
            self.awb(value)
        elif kind == "exit":
            QtCore.QTimer.singleShot(0, self.ctl.exit_vr)
            return None
        return self.look()

    def click_picture(self, at):
        """Aims the autofocus there (or takes the white balance sample there)."""
        px = self.pixel_at(at)
        if px is None:
            return
        if self.picking:
            if self.measuring != "pick":
                self.spot = self.mon.picked_to_frame(*px)
                self.measuring = "pick"
                self.mon.view.pick_size = 5
                self.mon.on_picked(float(px[0]), float(px[1]))
                if not self.mon.wb_busy:                # it couldn't start (a photo is being saved)
                    self.measuring = ""
            return
        self.mon.pause_btn.setChecked(False)
        was = self.wire(DOF_AF)
        u, v = self.ctl.side_point(*self.mon.picked_to_frame(*px))
        self.ctl.set_values({DOF_AFX.addr: DOF_AFX.to_wire(100.0 * u), DOF_AFY.addr: DOF_AFY.to_wire(100.0 * v)})
        if was < 0.5:
            self.put(DOF_AF, 1.0)
        self.use_area()
        self.flash = True
        self.flash_timer.start()
        self.peek("af")

    # ---- white balance
    def awb(self, what):
        light = self.ctl.focus_light
        if what == "focus":
            if self.ctl.reading_light() or self.mon.wb_busy:
                return
            self.mon.pause_btn.setChecked(False)
            self.spot, self.measuring = None, "focus"
            light.measure()
            if not light.on:
                self.measuring = ""
                self.say(light.note or "World Colors is being measured. Try again in a moment.")
        elif what == "pick":
            if self.ctl.reading_light() or self.mon.wb_busy or not self.mon.wb_pick.isEnabled():
                return
            self.note, self.spot = "", None
            self.held = self.ctl.suspend_metering()     # no false color or green while aiming
            self.picking = True
            self.mon.wb_pick.setChecked(True)
            self.mon.view.pick_size = 5
        else:
            self.stop_pick()

    def stop_pick(self):
        """Cancel (or the menu closed)."""
        if not self.picking:
            return
        self.measuring = ""
        if self.mon.wb_busy:
            self.mon.wb_finish("")
        else:
            self.mon.wb_pick.setChecked(False)

    def on_pick_toggled(self, on):
        """The Spout Monitor's picker let go: it's done, or was cancelled."""
        if on or not self.picking:
            return
        self.picking = False
        if self.held is not None:
            self.ctl.resume_metering(self.held)
            self.held = None
        done, self.measuring = self.measuring, ""
        self.mon.view.pick_size = int(self.mon.wb_size.currentData())
        self.sel = "wb"
        if done:
            self.say(self.mon.wb_note.text())
        else:
            self.spot = None
        self.bump()
        self.look()

    def on_focus_light(self):
        """Auto WB at Focus says how it's going."""
        if self.measuring != "focus":
            return
        light = self.ctl.focus_light
        if light.on:
            self.note = light.note
            self.note_timer.stop()
        else:
            QtCore.QTimer.singleShot(0, self.focus_light_done)      # (it stops first and says how it went after)
        self.look()

    def focus_light_done(self):
        light = self.ctl.focus_light
        if self.measuring == "focus" and not light.on:
            self.measuring = ""
            self.say(light.note)
            self.look()

    def say(self, text):
        self.note = text
        self.note_timer.start()
        self.bump()

    def end_note(self):
        self.note, self.spot = "", None
        self.look()

    def end_flash(self):
        self.flash = False
        self.update()

    # ---- the menus close by themselves
    def bump(self):
        self.idle.start()

    # ---- over the picture, the bars with the buttons do too
    WAKE_S = 0.3                        # a press this soon after they came back wasn't meant for a button

    def wake(self):
        """The pointer moved or pressed: the bars are there, for another 5 seconds."""
        self.bars_timer.start(self.IDLE_MS)
        if not self.bars:
            self.bars, self.woke = True, time.monotonic()
            self.look()

    def open_print(self):
        """Whether the VRChat camera is switched to Print when it opens during VR Mode. The Spout Monitor has its own
        setting for the normal window."""
        return bool(self.settings.get("vr_open_print", True))

    def timeout_ui(self):
        return bool(self.settings.get("vr_timeout_ui", True))

    def hide_bars(self):
        if self.underscan() or not self.timeout_ui():
            return
        if self.sel or self.drag or self.pressed or self.picking or self.measuring:
            return self.bars_timer.start(100)           # right after that
        self.bars, self.hover = False, None
        self.look()
        self.update()

    def close_menus(self):
        if self.drag or self.pressed or self.measuring:
            return self.bump()
        self.stop_pick()
        self.sel, self.note, self.spot, self.last_click = "", "", None, ("", 0.0, False)
        self.closed_note = ""
        return self.look()

    # ---------------------------------------------------------------- mouse
    def scale(self):
        """(sheet -> physical pixel scale, left, top)"""
        d = self.devicePixelRatioF()
        w, h = self.width() * d, self.height() * d
        k = min(w / self.W, h / self.H)
        return k, round((w - self.W * k) / 2), round((h - self.H * k) / 2)

    def on_sheet(self, e):
        k, ox, oy = self.scale()
        at = e.position() * self.devicePixelRatioF()
        return QtCore.QPointF((at.x() - ox) / k, (at.y() - oy) / k)

    def hit(self, at):
        if self.layer is None:
            self.draw_layer()
        for rect, what in reversed(self.hits):
            if rect.contains(at):
                return rect, what
        return None

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        self.bump()
        self.wake()
        at = self.hover = self.on_sheet(e)
        if time.monotonic() - self.woke < self.WAKE_S:
            self.pressed, self.last_slide = None, None  # the bars were hidden: this only brings them back
            return self.update()
        found = self.hit(at)
        self.pressed, self.press_at = found and found[1], at
        if self.pressed and self.pressed[0] == "slider":
            self.last_click = ("", 0.0, False)
            if self.second_press(self.pressed[1], at):
                self.pressed = None                     # it stays there, however the laser shakes until you let go
            self.look()
        else:
            self.last_slide = None

    def mouseDoubleClickEvent(self, e):
        self.mousePressEvent(e)                         # (told apart by time, see click)

    def mouseMoveEvent(self, e):
        self.hover = self.on_sheet(e)
        if e.globalPosition() != self.moved_to:         # (Qt also sends moves without one)
            self.moved_to = e.globalPosition()
            self.wake()
        elif not self.bars:
            self.hover = None
        gone = abs(self.hover.x() - self.press_at.x()) if self.pressed and not self.drag else 0.0
        if gone >= self.NUDGE and self.pressed[0] == "slider" or (
                gone >= self.SHAKE and self.pressed[0] == "menu" and self.main_slider(self.pressed[1])):
            self.start_pull(self.hover)
        if self.drag:
            self.bump()
            if self.last_slide and abs(self.hover.x() - self.last_slide[2]) > self.SHAKE:
                self.last_slide = None                  # that was a drag, not a click
            self.free = clamp(self.drag_pos(self.hover), 0.0, 1.0)
            self.move_slider(self.drag, self.free, False)
            self.look()
        elif self.picking:
            self.bump()
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        self.bump()
        at = self.on_sheet(e)
        if self.drag:
            last = self.last_slide
            if last and last[0] == self.drag and time.monotonic() - last[1] < self.CLICK_S:
                self.put_slider(self.drag, last[4], last[3])        # only a click with a shaking laser: as before
            else:
                self.move_slider(self.drag, self.drag_pos(at), True)
            self.drag = self.pull = self.pressed = None
            self.look()
            return
        what, self.pressed = self.pressed, None
        found = self.hit(at)
        if what and found and found[1] == what:
            if what[0] == "picture":
                self.last_click = ("", 0.0, False)
                self.click_picture(self.press_at)       # where the trigger was pulled: a laser shakes
                self.look()
            else:
                self.click(what)

    def leaveEvent(self, e):
        self.hover = None
        self.update()
        super().leaveEvent(e)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            if self.isFullScreen() and not (self.sel or self.picking):
                self.set_fullscreen(False)
            self.close_menus()
        else:
            super().keyPressEvent(e)

    # ---------------------------------------------------------------- the picture
    def send_size(self):
        """How large the receiver should make the picture."""
        k = self.scale()[0]
        self.mon.thread.target_size = QtCore.QSize(max(16, int(self.PIC.width() * k)), max(16, int(self.PIC.height() * k)))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.layer = None
        self.rims.clear()                               # (their size goes with the window's)
        self.send_size()

    def set_image(self, img, src_w=0, src_h=0):
        self.image, self.src_w, self.src_h = img, src_w or img.width(), src_h or img.height()
        self.frame_at = time.monotonic()
        k, ox, oy = self.scale()
        d = self.devicePixelRatioF()
        self.update(QtCore.QRect(math.floor(ox / d), math.floor((oy + self.PIC.y() * k) / d),
                                 math.ceil(self.W * k / d) + 1, math.ceil(self.PIC.height() * k / d) + 2))

    def shown(self):
        """Where the picture is on the sheet: (camera pixel -> sheet scale, left, top)."""
        w, h = max(self.src_w, 1), max(self.src_h, 1)
        s = min(self.PIC.width() / w, self.PIC.height() / h)
        return s, self.PIC.x() + (self.PIC.width() - w * s) / 2, self.PIC.y() + (self.PIC.height() - h * s) / 2

    def pixel_at(self, at):
        if self.image is None:
            return None
        s, ox, oy = self.shown()
        x, y = int((at.x() - ox) // s), int((at.y() - oy) // s)
        return (x, y) if 0 <= x < self.src_w and 0 <= y < self.src_h else None

    def frame_point(self, u, v):
        """A place in the camera's picture (0..1) -> on the sheet."""
        s, ox, oy = self.shown()
        x, y = self.mon.frame_to_picked(u, v)           # the monitor's view has the same picture size
        return QtCore.QPointF(ox + (x + 0.5) * s, oy + (y + 0.5) * s)

    def marks(self):
        """Where the AF circle goes. Before / After shows the place twice."""
        u, v = self.wire(DOF_AFX), self.wire(DOF_AFY)
        if not self.ctl.side_on():
            return [self.frame_point(u, v)]
        near = [(u - .25, v), (u + .25, v), (u, v - .25), (u, v + .25)]
        return [self.frame_point(a, b) for a, b in near if 0 <= a < 1 and 0 <= b < 1
                and max(abs(p - q) for p, q in zip(self.ctl.side_point(a, b), (u, v))) < 1e-6]

    def marking(self):
        """Does the AF circle show? This window only draws it over its own picture."""
        if self.picking or self.bypassed() or self.image is None or self.sel == "more":
            return False
        if self.flash or self.sel in ("af", "wb"):
            return True
        return self.on(DOF_ON) and bool(self.sel or self.settings.get("vr_keep_af", False))

    def waiting(self):
        """What to say instead of a picture, or "" """
        if self.mon.pause_btn.isChecked():
            return ""
        now = time.monotonic()
        if now - max(self.frame_at, self.opened_at) < self.LOST_S:
            return ""
        if not spout_available():
            return "No picture: the SpoutGL package isn't installed"
        return "Please turn on Spout Stream"

    # ---------------------------------------------------------------- drawing
    def look(self):
        """Draws the controls again if anything they show has changed."""
        rows = self.ctl.rows
        state = (self.sel, self.free if self.drag else None, self.tint_open, self.page, self.note, self.closed_words(), self.picking, self.measuring, self.waiting(),
                 self.mon.pause_btn.isChecked(), self.bypassed(), self.ctl.max_quality_btn.isChecked(),
                 self.settings.get("vr_keep_af", False), self.on_top(), self.isFullScreen(), tuple(self.ctl.presets), self.ctl.loaded_preset(),
                 self.grip_on("grip"), self.grip_on("grip_ev"), self.ctl.grip.words if self.sel == "more" else "", self.underscan(), self.bars, self.timeout_ui(), self.ctl.held_view,
                 *(self.settings.get(key) for key in ("vr_false_adjust", "vr_roll_level", "vr_pitch_level", "vr_open_print")),
                 self.ctl.reading_light(), self.mon.wb_note.text() if self.picking else "",
                 tuple(rows[s.addr].wire() for s in self.SHOWN), rows[ASPECT_ADDR].wire(), self.ctl.front_on())
        if state != self.state or self.layer is None:
            self.state, self.layer = state, None
            self.update()

    SHOWN = tuple({s.addr: s for g in RESETS.values() for s in g}.values()) + (FALSE_COLOR, DOF_VIEW, SIDE_ON, HIDE_ME)

    FONTS = ["Segoe UI", "Inter", "Noto Sans", "sans-serif"]

    def font(self, px, weight):
        f = QtGui.QFont()
        f.setFamilies(self.FONTS)
        f.setPixelSize(max(1, round(px)))
        f.setWeight(QtGui.QFont.Weight(weight))
        return f

    def text(self, p, rect, words, px, color, weight=600, align=Qt.AlignCenter, edge=False):
        """One line, made smaller (and then cut) to fit. edge = with a dark rim, over the picture."""
        size = px
        f = self.font(size, weight)
        while size > px * 0.62 and QtGui.QFontMetricsF(f).horizontalAdvance(words) > rect.width():
            size -= 1
            f = self.font(size, weight)
        fm = QtGui.QFontMetricsF(f)
        words = fm.elidedText(words, Qt.ElideRight, rect.width() + 1)
        w = fm.horizontalAdvance(words)
        x = rect.x() if align & Qt.AlignLeft else rect.x() + (rect.width() - w) / 2
        y = rect.y() + (rect.height() - fm.height()) / 2 + fm.ascent()
        if edge:
            to = p.transform()
            key = (words, size, weight, QtGui.QColor(color).rgba(), round(to.m11(), 4))
            if key not in self.rims:
                if len(self.rims) > 600:
                    self.rims.clear()
                self.rims[key] = self.rimmed(words, f, w, fm, color, to.m11())
            place = to.map(QtCore.QPointF(x - self.RIM, y - fm.ascent() - self.RIM))
            p.save()
            p.resetTransform()
            p.drawPixmap(QtCore.QPoint(round(place.x()), round(place.y())), self.rims[key])
            p.restore()
            return
        p.setFont(f)
        p.setPen(color)
        p.drawText(QtCore.QPointF(x, y), words)

    RIM = 6                             # room for it around the text

    def rimmed(self, words, f, w, fm, color, k):
        """A text with its dark rim, for a sheet drawn k times as large. The rim is the text's own shape, moved around in a
        circle: a wide outline (strokePath) takes ten times as long, and these change while you drag."""
        size = QtCore.QSize(math.ceil((w + 2 * self.RIM) * k) + 1, math.ceil((fm.height() + 2 * self.RIM) * k) + 1)
        path = QtGui.QPainterPath()
        path.addText(self.RIM, self.RIM + fm.ascent(), f, words)

        def sheet(draw):
            img = QtGui.QImage(size, QtGui.QImage.Format_ARGB32_Premultiplied)
            img.fill(Qt.transparent)
            q = QtGui.QPainter(img)
            draw(q)
            q.end()
            return img

        def shape(q, c=QtGui.QColor(Qt.black)):
            q.setRenderHint(QtGui.QPainter.Antialiasing)
            q.scale(k, k)
            q.fillPath(path, c)

        def around(img, radius, n):
            turns = [(radius * k * math.cos(2 * math.pi * i / n), radius * k * math.sin(2 * math.pi * i / n)) for i in range(n)]
            spots = {(0, 0)} | {(round(a), round(b)) for a, b in turns}
            return sheet(lambda q: [q.drawImage(QtCore.QPoint(*at), img) for at in spots])
        near = around(sheet(shape), 2.5, 12)
        far = around(near, 2.0, 8)

        def all_of_it(q):
            for img, alpha in ((far, 50), (near, 110)):
                q.setOpacity(alpha / 255)
                q.drawImage(0, 0, img)
            q.setOpacity(1.0)
            shape(q, QtGui.QColor(color))
        return QtGui.QPixmap.fromImage(sheet(all_of_it))

    def two(self, p, r, name, value, px, small, color, value_color=None, value_first=False, edge=False, pad=8):
        """A name with its value under it."""
        a, b = (small, px) if value_first else (px, small)
        gap, inner = 6, r.adjusted(pad, 0, -pad, 0)
        top = r.y() + (r.height() - (a + b) * 1.12 - gap) / 2
        first, second = (color, value_color or color)
        self.text(p, QtCore.QRectF(inner.x(), top, inner.width(), a * 1.12), name, a, first, 500 if value_first else 600, edge=edge)
        self.text(p, QtCore.QRectF(inner.x(), top + a * 1.12 + gap, inner.width(), b * 1.12), value, b, second, 500, edge=edge)

    def draw_layer(self):
        """The controls on a see-through sheet, and the list of what can be pressed."""
        k, ox, oy = self.scale()
        size = QtCore.QSize(max(1, round(self.W * k)), max(1, round(self.H * k)))
        self.layer = QtGui.QPixmap(size)
        self.layer.fill(Qt.transparent)
        self.hits, self.over = [(self.PIC, ("picture", None))], []
        p = QtGui.QPainter(self.layer)
        p.setRenderHints(QtGui.QPainter.Antialiasing | QtGui.QPainter.TextAntialiasing)
        p.scale(k, k)
        bars = self.bars or self.underscan() or self.picking
        for y, tall, stops in () if not bars else ((0, self.TOP_H, ((0, 184), (.75, 102), (1, 0))), (self.LOW, self.TALL, ((0, 0), (.25, 115), (1, 184)))):
            bar = QtCore.QRectF(0, y, self.W, tall)
            if self.underscan():
                p.fillRect(bar, Qt.black)
            elif y or not self.picking:                 # over the picture: darker toward the edge
                g = QtGui.QLinearGradient(0, y, 0, y + tall)
                for at, dark in stops:
                    g.setColorAt(at, QtGui.QColor(0, 0, 0, dark))
                p.fillRect(bar, g)
            else:
                continue                                # all of the picture is there to pick from
            self.hits.append((bar, ("nothing", None)))
        if bars and (self.underscan() or not self.picking):
            self.draw_top(p)
        low = self.draw_scale(p)
        words = self.waiting()
        if words:
            self.text(p, self.panel(p, QtCore.QRectF(self.PIC.x(), self.PIC.center().y() - 55, self.PIC.width(), 110), self.PANEL).adjusted(30, 0, -30, 0), words, 31, self.WHITE)
        if self.mon.pause_btn.isChecked():
            r = self.panel(p, QtCore.QRectF(560, (self.TOP_H if bars else 0) + (self.KEY_H + 24 if low else 28), 320, 100), self.PANEL)
            self.hits.append((r, ("resume", None)))
            self.two(p, r, "Stream Paused", "Click to resume", 31, 25, self.WHITE, self.HOT)
        if self.picking:
            self.draw_ask(p)
        elif bars:
            if self.sel == "wb":
                self.draw_corners(p, low)
            if self.sel == "more":
                self.draw_more(p)
            elif self.sel:
                self.draw_strip(p)
            self.draw_bottom(p)
        p.end()

    def panel(self, p, r, color):
        p.fillRect(r, color)
        self.over.append(r)
        return r

    def draw_top(self, p):
        w = self.W / len(self.TOP)
        for i, menu in enumerate(self.TOP):
            r = QtCore.QRectF(i * w, 0, w, self.TOP_H)
            open_ = self.sel == menu
            over = not self.underscan()
            if i:
                p.fillRect(QtCore.QRectF(r.x(), 0, 2, self.TOP_H), self.THIN if over else self.LINE)
            value = self.words(menu)
            colors = self.PALE if over else self.DIM, self.HOT if open_ else self.WHITE
            if menu == "tone":                          # three values, small, at the height of the other buttons' values
                self.two(p, r, self.NAMES[menu], "", 44, 25, *colors, value_first=True, edge=over)
                top = (self.TOP_H - (25 + 44) * 1.12 - 6) / 2 + 25 * 1.12 + 6
                self.text(p, QtCore.QRectF(r.x() + 5, top, w - 10, 44 * 1.12), value, 25, colors[1], 600, edge=over)
            else:
                self.two(p, r, self.NAMES[menu], value, 44 if len(value) <= 8 else 36, 25, *colors, value_first=True, edge=over)
            if not self.picking:
                self.hits.append((r, ("menu", menu)))

    def draw_bottom(self, p):
        tall, over = self.TALL, not self.underscan()
        shares = (1.32,) + (1.0,) * 7
        x, unit = 0.0, (self.W - tall) / sum(shares)
        for menu, wide in zip(self.BOTTOM + ("more",), [share * unit for share in shares] + [tall]):     # More is square
            r = QtCore.QRectF(x, self.LOW, wide, tall)
            x += wide
            open_ = self.sel == menu
            if menu == "more":
                p.setPen(Qt.NoPen)
                for grow, color in ((3, QtGui.QColor(0, 0, 0, 110)), (0, self.HOT if open_ else self.WHITE))[0 if over else 1:]:
                    p.setBrush(color)
                    for i in (-1, 0, 1):                # three lines
                        line = QtCore.QRectF(r.center().x() - 24, r.center().y() + 15 * i - 2.5, 48, 5)
                        p.drawRoundedRect(line.adjusted(-grow, -grow, grow, grow), 2.5 + grow, 2.5 + grow)
                self.hits.append((r, ("more", None)))
                continue
            live = self.is_on(menu) and not self.bypassed()
            color = self.HOT if open_ else (self.WHITE if live else self.FAINT if over else self.OFF)
            self.two(p, r, self.NAMES[menu], self.words(menu), 31, 26, color, pad=4, edge=over)
            self.hits.append((r, ("menu", menu)))

    def draw_ask(self, p):
        """While Pick Manual AWB waits for its click."""
        r = QtCore.QRectF(0, self.LOW, self.W, self.TALL)
        p.fillRect(r, self.HOT)
        words = (self.mon.wb_note.text() if self.measuring else "") or "Pick something White or Gray"
        self.text(p, r.adjusted(34, 0, -290, 0), words, 36, self.HOT_TEXT, align=Qt.AlignLeft)
        b = QtCore.QRectF(self.W - 260, r.y(), 260, r.height())
        p.fillRect(b, Qt.black)
        self.text(p, b, "Cancel", 36, self.WHITE)
        self.hits.append((b, ("awb", "cancel")))

    def draw_corners(self, p, low):
        busy = self.ctl.reading_light()
        y = self.TOP_H + (self.KEY_H + 24 if low else 28)
        for r, words, what in ((QtCore.QRectF(36, y, 275, 100), "AWB at Focus", "focus"),
                               (QtCore.QRectF(self.W - 36 - 330, y, 330, 100), "Pick Manual AWB", "pick")):
            self.panel(p, r, self.PANEL)
            color = self.HOT if busy and what == "focus" else self.OFF if busy else self.WHITE
            self.text(p, r.adjusted(16, 0, -16, 0), words, 31, color)
            self.hits.append((r, ("awb", what)))

    def draw_more(self, p):
        rows, wide = len(self.MORE) // 2, 550           # Exit under them, and room for the line above them
        h = min(72, int((self.LOW - self.TOP_H - 68) / (rows + 1)))
        tall = (rows + 1) * h
        r = self.panel(p, QtCore.QRectF(self.W - 2 * wide, self.LOW - tall, 2 * wide, tall), QtGui.QColor(0, 0, 0, 230))
        states = {"pause": self.mon.pause_btn.isChecked(), "hide": self.on(HIDE_ME), "side": self.on(SIDE_ON),
                  "max": self.ctl.max_quality_btn.isChecked(), "bypass": self.bypassed(), "top": self.on_top(),
                  "full": self.isFullScreen(), "under": self.underscan(), "timeout": self.timeout_ui(),
                  "print": self.open_print(), "grip": self.grip_on("grip"), "grip_ev": self.grip_on("grip_ev"),
                  "roll": self.level_look("roll"), "pitch": self.level_look("pitch")}
        for i, (key, words) in enumerate(self.MORE):
            b = QtCore.QRectF(r.x() + i // rows * wide + 2, r.y() + i % rows * h, wide - 2, h)
            p.fillRect(QtCore.QRectF(b.x() - 2, b.y(), 2, h), self.LINE)
            p.fillRect(QtCore.QRectF(b.x(), b.y(), b.width(), 2), self.LINE)
            on, idle = states[key], key == "timeout" and self.underscan()       # (the bars beside the picture always stay)
            word, on = (on, on != "Off") if isinstance(on, str) else ("On" if on else "Off", on)
            self.text(p, b.adjusted(22, 0, -100, 0), words, 30, self.OFF if idle else self.WHITE, align=Qt.AlignLeft)
            self.text(p, QtCore.QRectF(b.right() - 92, b.y(), 80, h), word, 30,
                      self.OFF if idle else self.HOT if on else self.DIM, 500)
            self.hits.append((b, ("toggle", key)))
        b = QtCore.QRectF(r.x() + 2, r.bottom() - h, r.width() - 2, h)
        p.fillRect(QtCore.QRectF(r.x(), b.y(), 2, h), self.LINE)
        p.fillRect(QtCore.QRectF(b.x(), b.y(), b.width(), 2), self.LINE)
        self.text(p, b, "Exit VR Mode", 30, self.WHITE)
        self.hits.append((b, ("exit", None)))
        if self.ctl.grip.words:                         # how the grip binds are doing
            note = self.draw_note(p, r.y(), self.ctl.grip.words, r.x())
            self.hits.append((note, ("toggle", "grip") if self.ctl.grip.asked else ("nothing", None)))

    # ---- the pop-up controls of a menu: one slider, and its buttons under it
    KEYS_H = 96.0
    PER_ROW, FULL, PER_PAGE = 6, 18, 17         # presets: up to three rows of six, or pages with a Next button

    def preset_names(self):
        return sorted(self.ctl.presets, key=str.lower)

    def draw_strip(self, p):
        menu, y = self.sel, self.LOW
        buttons = self.buttons(menu)                    # rows of (share of the width, look, what)
        for row in reversed(buttons):
            y -= self.KEYS_H
            self.draw_keys(p, y, row)
        if menu in ("aspect", "preset"):
            if menu == "preset" and not buttons:
                self.text(p, self.panel(p, QtCore.QRectF(0, y - self.KEYS_H, self.W, self.KEYS_H), self.PANEL),
                          "No presets found", 30, self.WHITE)
            return
        second = "tint" if menu == "wb" and self.tint_open else "flare_angle" if menu == "flare" else ""
        slider = "comp" if menu == "exposure" and self.on(AE_ON) else menu
        keys = self.TONE[::-1] if menu == "tone" else (slider, second) if second else (slider,)     # from the bottom
        both = len(keys) > 1
        for key in keys:
            h = 64.0 if both else 120.0
            y -= h
            self.draw_slider(p, QtCore.QRectF(0, y, self.W, h), key, both or key == "comp", both)
        if menu == "wb" and self.note:
            self.draw_note(p, y, self.note)
        elif self.closed_words():                       # right above the handle, or above the slider's name
            self.draw_note(p, y + (120 - 74 if slider == "comp" else 120 - self.KNOB_H - 15), self.closed_words())

    def draw_note(self, p, bottom, words, left=0.0):
        f = self.font(29, 500)
        flags = int(Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignVCenter)
        box = QtGui.QFontMetricsF(f).boundingRect(QtCore.QRectF(0, 0, self.W - left - 44, 400), flags, words)
        r = self.panel(p, QtCore.QRectF(left, bottom - box.height() - 32, self.W - left, box.height() + 32), self.PANEL)
        p.setFont(f)
        p.setPen(self.WHITE)
        p.drawText(r.adjusted(22, 0, -22, 0), flags, words)
        return r

    def buttons(self, menu):
        def tog(name, words, on, value=None):
            return ("toggle", words, value or ("On" if on else "Off"), on, ("toggle", name))
        if menu == "exposure":
            states = [(key, name, self.false_state(key)) for key, name in self.FALSE.items()]
            return [[(1, tog("auto", "Auto Exposure", self.on(AE_ON)))]
                    + [(1, tog(key, name + " False Color", now != "Off", now)) for key, name, now in states]]
        if menu == "blur":
            now, on = self.choice(DOF_SHAPE), self.on(DOF_ON)
            wires = dict(DOF_SHAPE.options)
            return [[(.95, tog("blur", "Blur", on)), (1.1, tog("explode", "Explosive", self.on(DOF_EXPLODE)))]
                    + [(1, ("shape", name, on, now == real, ("shape", wires[real]))) for name, real in VR_PICTURES]]
        if menu == "wb":
            now = self.value("wb")
            return [[(1, ("choice", f"{k}K", "Default" if k == 6500 else "", abs(now - k) < 0.5, ("kelvin", float(k))))
                     for _n, k in WB_PRESETS]
                    + [(1.15, tog("tint", "Tint", self.tint_open, self.sliders["tint"].words(self.value("tint"))))]]
        if menu == "aspect":
            now = self.ratio()
            return [[(1, ("choice", n, "", n == now, ("ratio", i))) for i, (n, _name, _r) in enumerate(ASPECT_PRESETS)]
                    + [(1.35, tog("pop", "Pop Out", self.pop_out(),
                                       "Off: has foreground" if self.ctl.front_on() else None))]]
        if menu == "preset":
            names, now = self.preset_names(), self.ctl.loaded_preset()
            keys = [("choice", n, "", n == now, ("preset", n)) for n in names]
            if len(keys) > self.FULL:
                pages = math.ceil(len(keys) / self.PER_PAGE)
                page = min(self.page, pages - 1)
                keys = keys[page * self.PER_PAGE:(page + 1) * self.PER_PAGE]
                keys.append(("choice", "Next", f"Page {page + 1} of {pages}", False, ("page", (page + 1) % pages)))
            rows = [keys[i:i + self.PER_ROW] for i in range(0, len(keys), self.PER_ROW)]
            return [[(1, k) for k in row] for row in rows]      # a short row fills the width too
        if menu == "af":
            return [[(1, tog("af", "Auto Focus", self.on(DOF_AF))),
                     (1, tog("keep", "Keep AF Zone After Timeout", self.settings.get("vr_keep_af", False))),
                     (1, tog("show", "Show Focus", self.on(DOF_VIEW)))]]
        if menu == "flare":
            now = self.choice(FLARE_SHAPE)
            return [[(1, tog("flare", "Flare", self.on(FLARE_ON))), (1, tog("neutral", "Neutral Color", self.on(FLARE_NEUTRAL)))]
                    + [(1, ("choice", name, "", now == name, ("streaks", wire)))
                       for name, wire in FLARE_SHAPE.options]]
        if menu in ("bloom", "reflect", "ao", "vignette"):
            return [[(1, tog(menu, self.LONG.get(menu, self.NAMES[menu]), self.is_on(menu)))]]
        return []                                       # Zoom, Tone, Distort, CA: only sliders

    def draw_keys(self, p, y, row):
        self.panel(p, QtCore.QRectF(0, y, self.W, self.KEYS_H), self.SHADE)
        x, unit = 0.0, self.W / sum(share for share, _k in row)
        big = 38 if self.sel == "aspect" else 32
        for i, (share, (look, words, under, on, what)) in enumerate(row):
            r = QtCore.QRectF(x, y, share * unit, self.KEYS_H)
            x += share * unit
            gray = (self.sel in ("blur", "flare") and not self.is_on(self.sel) and what != ("toggle", self.sel)
                    or self.sel == "aspect" and self.ctl.front_on())
            if look == "toggle":
                self.two(p, r, words, under, 30, 26, self.OFF if gray else self.HOT if on else self.WHITE, edge=True)
            else:
                picked = on and not gray
                if on:
                    p.fillRect(r, self.SELECTED if gray else self.HOT)
                color = self.OFF if gray else self.HOT_TEXT if picked else self.WHITE
                if look == "shape":
                    fm = QtGui.QFontMetricsF(self.font(big, 600))
                    w = 32 + 9 + fm.horizontalAdvance(words)
                    left = r.x() + (r.width() - w) / 2
                    p.save()
                    p.translate(left + 16, r.center().y())
                    p.scale(14.5, 14.5)
                    if not on:
                        p.strokePath(self.shapes[words], QtGui.QPen(QtGui.QColor(0, 0, 0, 120), .35))
                    p.fillPath(self.shapes[words], color)
                    p.restore()
                    self.text(p, QtCore.QRectF(left + 41, r.y(), r.right() - left - 45, r.height()), words, big, color,
                              align=Qt.AlignLeft, edge=not on)
                elif under:
                    self.two(p, r, words, under, big, 26, color, edge=not on)
                else:
                    self.text(p, r.adjusted(12, 0, -12, 0), words, big, color, edge=not on)
            if i:
                p.fillRect(QtCore.QRectF(r.x(), r.y(), 2, r.height()), QtGui.QColor(255, 255, 255, 64))
            self.hits.append((r, what))

    def draw_slider(self, p, r, key, named, shaded):
        s = self.sliders[key]
        value = self.value(key)
        self.over.append(r)
        if shaded:
            p.fillRect(r, QtGui.QColor(0, 0, 0, 89))
        track = QtCore.QRectF(r.x(), r.bottom() - self.TRACK_H, r.width(), self.TRACK_H)
        pos = clamp(s.to_pos(value), 0.0, 1.0)
        if key == self.drag and self.free is not None and (s.snap is None or abs(self.free - s.to_pos(s.snap)) >= self.SNAP):
            pos = self.free                             # the value goes in steps, the handle doesn't
        if s.look:
            g = QtGui.QLinearGradient(track.left(), 0, track.right(), 0)
            for at, c in zip((0, .5, 1), ("#3f7bff", "#e8e8e8", "#ff9326") if s.look == "temp" else
                             ("#33cc55", "#e8e8e8", "#ee33dd")):
                g.setColorAt(at, QtGui.QColor(c))
            p.fillRect(track, g)
        else:
            p.fillRect(track, self.TRACK)
            zero = s.to_pos(s.zero) if s.zero is not None else 0.0
            p.fillRect(QtCore.QRectF(track.x() + min(pos, zero) * track.width(), track.y(), abs(pos - zero) * track.width(),
                                     track.height()), self.HOT)
        if key in ("exposure", "comp"):                 # a mark at 0
            mark = QtCore.QRectF(r.center().x() - 2, r.bottom() - 17, 4, 17)
            p.fillRect(mark.adjusted(-2, -2, 2, 0), Qt.black)
            p.fillRect(mark, self.WHITE)
        x = r.x() + (.007 + pos * .986) * r.width()
        knob = QtCore.QRectF(x - 9, r.bottom() - self.KNOB_H, 18, self.KNOB_H)
        p.fillRect(knob.adjusted(-3, -3, 3, 3).intersected(r), Qt.black)
        p.fillRect(knob, self.HOT)
        if named:
            self.text(p, QtCore.QRectF(22, r.bottom() - 62, 700, 36), f"{s.name} {s.words(value)}", 28, self.WHITE,
                      align=Qt.AlignLeft, edge=True)
        # one of several can be dragged from anywhere on its strip; a single one up to the handle's (black) edge,
        # because above that is the picture
        self.hits.append((r if shaded else r.adjusted(0, r.height() - self.KNOB_H - 3, 0, 0), ("slider", key)))

    # ---- the False Color key along the top of the picture
    def draw_scale(self, p):
        mode = "Off" if self.picking or self.bypassed() else self.FALSE.get(self.ctl.held_view) or self.choice(FALSE_COLOR)
        if mode == "Off":
            return False
        y, tall = 0.0 if self.PIC.y() == 0 and (self.picking or not self.bars) else self.TOP_H, self.KEY_H
        self.over.append(QtCore.QRectF(0, y, self.W, tall))
        black = QtGui.QColor(Qt.black)
        if mode == "ARRI":
            self.draw_arri_key(p, y)
            return True
        w = self.W - 120
        g = QtGui.QLinearGradient(0, 0, w, 0)
        for i in range(41):
            g.setColorAt(i / 40, QtGui.QColor(*rainbow_false_color(i * 2.5)))
        p.fillRect(QtCore.QRectF(0, y, w, tall), g)
        for at, name in self.RAINBOW:
            long = self.key_width(name, 25)
            x = clamp(at / 100 * w - long / 2, 14, w - long - 8)
            self.text(p, QtCore.QRectF(x, y, long + 4, tall), name, 25, self.WHITE if at <= 20 else black,
                      align=Qt.AlignLeft)
        c = QtCore.QRectF(w, y, 120, tall)
        p.fillRect(c, self.WHITE)
        self.text(p, c, "≥100%", 25, black)
        return True

    def key_width(self, words, px):
        return QtGui.QFontMetricsF(self.font(px, 600)).horizontalAdvance(words)

    def draw_arri_key(self, p, y):
        """A thin bar from 0 to 100% with every region at its true width, the names in a line below."""
        bar, px, gap = self.KEY_BAR, 23, 26
        g = QtGui.QLinearGradient(0, 0, self.W, 0)
        g.setColorAt(0, Qt.black)
        g.setColorAt(1, Qt.white)
        p.fillRect(QtCore.QRectF(0, y, self.W, bar), g)
        p.fillRect(QtCore.QRectF(0, y + bar, self.W, self.KEY_H - bar), QtGui.QColor(0, 0, 0, 217))
        spots = []
        for name, low, high, _color in self.ARRI:
            p.fillRect(QtCore.QRectF(low / 100 * self.W, y, (high - low) / 100 * self.W, bar),
                       QtGui.QColor(*arri_false_color((low + high) / 2)))
            long = self.key_width(name, px)
            spots.append([clamp((low + high) / 200 * self.W - long / 2, 10, self.W - 10 - long), long])
        for a, b in zip(spots, spots[1:]):              # the dark end: push to the right
            if a[0] < self.W / 2:
                b[0] = max(b[0], a[0] + a[1] + gap)
        for a, b in zip(spots[-2::-1], spots[:0:-1]):   # the bright end: push to the left
            if b[0] > self.W / 2:
                a[0] = min(a[0], b[0] - gap - a[1])
        for (x, long), (name, low, high, color) in zip(spots, self.ARRI):
            self.text(p, QtCore.QRectF(x, y + bar - 1, long + 4, self.KEY_H - bar), name, px,
                      QtGui.QColor(*(color or arri_false_color((low + high) / 2))), align=Qt.AlignLeft)

    def paintEvent(self, _e):
        if self.layer is None:
            self.draw_layer()
        k, ox, oy = self.scale()
        d = self.devicePixelRatioF()
        p = QtGui.QPainter(self)
        beside = QtGui.QRegion(self.rect())
        img = self.image
        if img is not None and not img.isNull():
            s, x, y = self.shown()
            beside -= QtCore.QRectF((ox + round(x * k)) / d, (oy + round(y * k)) / d,
                                    round(self.src_w * s * k) / d, round(self.src_h * s * k) / d).toRect().adjusted(1, 1, -1, -1)
        for black in beside:
            p.fillRect(black, Qt.black)
        p.scale(1 / d, 1 / d)                           # from here on: physical pixels
        p.translate(ox, oy)
        if img is not None and not img.isNull():
            s, x, y = self.shown()
            box = QtCore.QRectF(round(x * k), round(y * k), round(self.src_w * s * k), round(self.src_h * s * k))
            p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform, (box.width(), box.height()) != (img.width(), img.height()))
            p.setCompositionMode(QtGui.QPainter.CompositionMode_Source)     # nothing shines through it
            p.drawImage(box, img, QtCore.QRectF(img.rect()))
            p.setCompositionMode(QtGui.QPainter.CompositionMode_SourceOver)
        p.save()
        p.scale(k, k)
        p.setClipRect(self.PIC)
        if self.leveling():
            self.draw_level(p)
        if self.marking():
            self.draw_marks(p)
        p.restore()
        p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform, False)
        part = QtGui.QRegion()                          # only where there's something on it, and nothing twice
        for r in [QtCore.QRectF(0, 0, self.W, self.TOP_H), QtCore.QRectF(0, self.LOW, self.W, self.TALL)] + self.over:
            part += QtCore.QRectF(r.x() * k, r.y() * k, r.width() * k, r.height() * k).toAlignedRect()
        for c in part.intersected(self.layer.rect()):
            p.drawPixmap(c, self.layer, c)
        p.scale(k, k)
        self.draw_pointer(p)
        p.end()

    # ---- the spirit level: two horizons, drawn by this window only, never in game
    LEVEL_AT, LEVEL_KEEP = 0.5, 0.8     # so close (degrees) a horizon turns green, and stays green
    GREEN = QtGui.QColor(70, 235, 80)
    EDGE_ROLL, EDGE_PITCH = .27, .13    # Edge: how long each end is (of the roll scale's radius). Roll: only for the camera
    #                                     held upright; else the ends stop where a 3:2 letterbox begins
    ROLL_END, PITCH_END = 34, 14        # how far the graduations go: a tick every 2 degrees, a longer one every 10

    LEVELS = ("Off", "Edge", "Line", "All")     # Edge = only the line's ends, All = the graduations too

    def level_look(self, name):
        look = self.settings.get(f"vr_{name}_level", "Off")
        return look if look in self.LEVELS else "All" if look is True else "Off"        # (Build 176 knew on and off)

    def level_on(self):
        return self.level_look("roll") != "Off" or self.level_look("pitch") != "Off"

    def leveling(self):
        """Only with a live picture and a camera that told how it's held."""
        return (self.level_on() and self.ctl.last_pose is not None and self.image is not None and not self.picking
                and not self.camera_closed() and not self.mon.pause_btn.isChecked() and not self.waiting())

    def tilt(self):
        """(quarter turns, roll from there, pitch) in degrees. Roll: how far the horizon is turned clockwise in the
        picture. Pitch: + = looking up. Held upright (portrait), the nearest quarter turn counts as level."""
        roll = wrap180(self.ctl.last_pose[5] + self.mon.thread.rotation)
        quarter = round(roll / 90)
        return quarter % 4, roll - 90 * quarter, -wrap180(self.ctl.last_pose[3])

    def is_level(self, name, off):
        self.level[name] = abs(off) <= (self.LEVEL_KEEP if self.level[name] else self.LEVEL_AT)
        return self.level[name]

    def draw_level(self, p):
        p.save()
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        s, x, y = self.shown()
        box = QtCore.QRectF(x, y, self.src_w * s, self.src_h * s)
        p.setClipRect(box, Qt.IntersectClip)
        quarter, roll, pitch = self.tilt()
        wide, tall = (box.height(), box.width()) if quarter % 2 else (box.width(), box.height())
        r = min(0.545 * tall, 0.42 * wide)              # the roll scale's radius
        p.translate(box.center())
        p.rotate(90 * quarter)

        def lines(items, color):
            for width, c in ((4.0, QtGui.QColor(0, 0, 0, 120)), (0.0, color)):
                for px, a, b in items:
                    p.setPen(QtGui.QPen(c, px + width, Qt.SolidLine, Qt.FlatCap))
                    p.drawLine(a, b)
        at = QtCore.QPointF
        ticks, long, thin = [], .036 * r, .0085 * r
        rolls, pitches = self.level_look("roll"), self.level_look("pitch")
        if rolls == "All":
            p.setPen(QtGui.QPen(QtGui.QColor(0, 0, 0, 80), .07 * r, Qt.SolidLine, Qt.FlatCap))
            ring = QtCore.QRectF(-.975 * r, -.975 * r, 1.95 * r, 1.95 * r)
            for side in (0, 180):                       # a dark band behind them
                p.drawArc(ring, round((side - self.ROLL_END - 1) * 16), round((2 * self.ROLL_END + 2) * 16))
            for deg in range(-self.ROLL_END, self.ROLL_END + 1, 2):
                a, big = math.radians(deg), deg % 10 == 0
                inner = r - (long if big else .6 * long)
                for side in (-1, 1):
                    ticks.append((thin * (1.5 if big else 1), at(side * r * math.cos(a), r * math.sin(a)),
                                  at(side * inner * math.cos(a), inner * math.sin(a))))
        half, step = .457 * r, .0175 * r                # the pitch scale: its half width, and one degree
        if pitches == "All":
            for side in (-1, 1):
                end = (self.PITCH_END + 1.5) * step
                g = QtGui.QLinearGradient(0, -end, 0, end)
                for place, dark in ((0, 0), (.15, 80), (.85, 80), (1, 0)):
                    g.setColorAt(place, QtGui.QColor(0, 0, 0, dark))
                p.fillRect(QtCore.QRectF(half - 1.6 * long if side > 0 else -half, -end, 1.6 * long, 2 * end), g)
                for deg in range(-self.PITCH_END, self.PITCH_END + 1, 2):
                    big = deg % 10 == 0
                    ticks.append((thin * (1.5 if big else 1), at(side * half, deg * step),
                                  at(side * (half - long * (1.25 if big else .75)), deg * step)))
        lines(ticks, self.WHITE)
        side = (wide - 1.5 * tall) / 2                  # a 3:2 letterbox's bar
        side = side if side > .02 * wide else self.EDGE_ROLL * r
        goals = []                                      # without graduations: where the ends are when it's level
        if rolls in ("Edge", "Line"):
            goals += [(-wide / 2, -wide / 2 + side), (wide / 2 - side, wide / 2)]
        if pitches in ("Edge", "Line"):
            goals += [(-half, -half + self.EDGE_PITCH * r), (half - self.EDGE_PITCH * r, half)]
        for width, color in ((.0125 * r, QtGui.QColor(255, 255, 255, 150)), (.007 * r, QtGui.QColor(0, 0, 0))):
            p.setPen(QtGui.QPen(color, width, Qt.SolidLine, Qt.FlatCap))
            for x0, x1 in goals:
                p.drawLine(at(x0, 0), at(x1, 0))
        if rolls != "Off":                              # through the middle, from edge to edge
            a = math.radians(roll)
            end = min(wide / 2 / max(abs(math.cos(a)), 1e-6), tall / 2 / max(abs(math.sin(a)), 1e-6))
            p.save()
            p.rotate(roll)
            past = 0.1 * r                              # (a little further: the frame cuts it off)
            tip = min((wide / 2 - side) / max(abs(math.cos(a)), 1e-6), end - side)      # (on the letterbox's edge, however it's tilted)
            parts = ((-end - past, -tip), (tip, end + past)) if rolls == "Edge" else (
                (-end - past, end + past),)
            lines([(.0135 * r, at(x0, 0), at(x1, 0)) for x0, x1 in parts], self.GREEN if self.is_level("roll", roll) else self.WHITE)
            p.restore()
        if pitches != "Off":                            # like the horizon: lower when you look up; stops at the scale's ends
            y, part = clamp(pitch, -self.PITCH_END, self.PITCH_END) * step, self.EDGE_PITCH * r
            parts = ((-half, -half + part), (half - part, half)) if pitches == "Edge" else ((-half, half),)
            lines([(.0165 * r, at(x0, y), at(x1, y)) for x0, x1 in parts], self.GREEN if self.is_level("pitch", pitch) else self.WHITE)
        p.restore()

    def draw_marks(self, p):
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        s = self.shown()[0]
        turned = self.mon.thread.rotation % 180 == 90
        radius = self.value("af") / 100 * (self.src_w if turned else self.src_h) * s
        on = self.on(DOF_AF)
        for c in self.marks():
            p.setPen(QtGui.QPen(QtGui.QColor(0, 0, 0, 130), 10))
            p.drawEllipse(c, radius, radius)
            pen = QtGui.QPen(self.WHITE if on else self.DIM, 7 if self.sel == "af" else 5)
            if not on:
                pen.setDashPattern([3, 2.6])
            p.setPen(pen)
            p.drawEllipse(c, radius, radius)
            for color, width in ((QtGui.QColor(0, 0, 0, 130), 8), (self.WHITE if on else self.DIM, 4)):
                p.setPen(QtGui.QPen(color, width, Qt.SolidLine, Qt.FlatCap))
                p.drawLine(c - QtCore.QPointF(13, 0), c + QtCore.QPointF(13, 0))
                p.drawLine(c - QtCore.QPointF(0, 13), c + QtCore.QPointF(0, 13))

    def draw_pointer(self, p):
        """A frame around the button under the pointer, the spot that was measured, and the magnifier."""
        p.setBrush(Qt.NoBrush)
        if self.spot is not None and self.image is not None:
            c = self.frame_point(*self.spot)
            for color, width in ((Qt.black, 10), (Qt.white, 4)):
                p.setPen(QtGui.QPen(QtGui.QColor(color), width, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
                p.drawRect(QtCore.QRectF(c.x() - 20, c.y() - 20, 40, 40))
        if self.hover is None:
            return
        found = self.hit(self.hover)
        if found and found[1][0] not in ("slider", "picture", "nothing"):
            p.setPen(QtGui.QPen(self.WHITE, 3, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
            p.drawRect(found[0].adjusted(1.5, 1.5, -1.5, -1.5))
        px = self.pixel_at(self.hover) if self.picking and not self.measuring else None
        if px is None:
            return
        # 15 x 15 camera pixels, and in the middle the 5 x 5 that will be measured
        kx, ky = self.image.width() / self.src_w, self.image.height() / self.src_h
        x, y = self.hover.x(), self.hover.y()
        box = QtCore.QRectF(x - 240 if x > 1180 else x + 30, y + 30 if y < self.TOP_H + 250 else y - 240, 210, 210)
        p.fillRect(box, Qt.black)
        part = QtCore.QRectF((px[0] - 7) * kx, (px[1] - 7) * ky, 15 * kx, 15 * ky)
        seen = part.intersected(QtCore.QRectF(self.image.rect()))
        zx, zy = 210 / part.width(), 210 / part.height()
        p.drawImage(QtCore.QRectF(box.x() + (seen.x() - part.x()) * zx, box.y() + (seen.y() - part.y()) * zy,
                                  seen.width() * zx, seen.height() * zy), self.image, seen)
        for color, grow, width in ((Qt.black, 5, 3), (Qt.white, 1.5, 4)):
            p.setPen(QtGui.QPen(QtGui.QColor(color), width, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
            p.drawRect(box.adjusted(-grow, -grow, grow, grow))
        p.setPen(QtGui.QPen(self.HOT, 4, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
        p.drawRect(QtCore.QRectF(box.x() + 70, box.y() + 70, 70, 70))


# ---- a second start with --vr switches the app that's already running to VR Mode
VR_LAUNCHER = "LensFX VR Mode.pyw"
VR_LAUNCHER_TEXT = '''"""Starts LensFX Controller straight in VR Mode (or switches it there if it's already running).
Keep this file in the same folder as the app, which made it."""
import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
subprocess.Popen([sys.executable, os.path.join(here, %r), "--vr"], cwd=here)
'''


def vr_channel():
    return "LensFXController-" + re.sub(r"\W", "_", os.environ.get("USERNAME") or os.environ.get("USER") or "me")


def ask_running_app_for_vr():
    """True if another LensFX Controller is running and took the message."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.AllowSetForegroundWindow(-1)       # so its window may come to the front
        except Exception:                   # noqa: BLE001
            pass
    link = QtNetwork.QLocalSocket()
    link.connectToServer(vr_channel())
    if not link.waitForConnected(500):
        return False
    link.write(b"vr\n")
    link.flush()
    heard = link.waitForReadyRead(3000)
    link.disconnectFromServer()
    return bool(heard)


def write_vr_launcher(settings):
    """Puts "LensFX VR Mode.pyw" beside this file. Once: deleted, it stays away."""
    here, name = os.path.split(os.path.abspath(__file__))
    text = VR_LAUNCHER_TEXT % name
    path = os.path.join(here, VR_LAUNCHER)
    if settings.get("vr_launcher") and not os.path.exists(path):
        return
    try:
        old = ""
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                old = f.read()
        if old != text:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        settings["vr_launcher"] = True
    except (OSError, UnicodeDecodeError):
        pass


class Bridge(QtCore.QObject):
    """Moves values from the OSC / network threads onto the Qt thread."""
    message = QtCore.Signal(str, object)
    synced = QtCore.Signal(object, str)


def find_vrchat_oscquery(timeout=2.5):
    """Finds VRChat's OSCQuery HTTP server via mDNS. Returns (host, port) or None."""
    if not HAVE_ZEROCONF:
        return None
    found = []

    class Listener:
        def add_service(self, zc, type_, name):
            if not name.lower().startswith("vrchat-client"):
                return
            info = zc.get_service_info(type_, name, 1500)
            if info and info.port:
                addrs = info.parsed_addresses() or ["127.0.0.1"]
                found.append((addrs[0], info.port))

        def update_service(self, *a):
            pass

        def remove_service(self, *a):
            pass

    zc = Zeroconf()
    try:
        ServiceBrowser(zc, "_oscjson._tcp.local.", Listener())
        end = time.time() + timeout
        while time.time() < end and not found:
            time.sleep(0.1)
    finally:
        zc.close()
    return found[0] if found else None


def read_oscquery_values(host, port, timeout=2.0):
    """Reads VRChat's OSCQuery tree and returns {full_path: value} for nodes that have a VALUE."""
    with urllib.request.urlopen(f"http://{host}:{port}/", timeout=timeout) as r:
        tree = json.loads(r.read().decode("utf-8"))
    out = {}

    def walk(node):
        if not isinstance(node, dict):
            return
        path, val = node.get("FULL_PATH"), node.get("VALUE")
        if path and isinstance(val, list) and val:
            out[path] = val[0] if len(val) == 1 else val
        for child in (node.get("CONTENTS") or {}).values():
            walk(child)

    walk(tree)
    return out


def read_oscquery_tree(host, port, path, timeout=1.0):
    """{full_path: value} for every node with a VALUE at or under path on VRChat's OSCQuery
    server ({} if path isn't there)."""
    try:
        with urllib.request.urlopen(f"http://{host}:{port}{path}", timeout=timeout) as r:
            tree = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {}
        raise
    out = {}

    def walk(node):
        if not isinstance(node, dict):
            return
        full, val = node.get("FULL_PATH"), node.get("VALUE")
        if full and isinstance(val, list) and val:
            out[full] = val[0] if len(val) == 1 else tuple(val)
        for child in (node.get("CONTENTS") or {}).values():
            walk(child)

    walk(tree)
    return out


class CameraWatcher(threading.Thread):
    """VRChat doesn't send /usercamera/... messages to an app found over OSCQuery (only to
    port 9001), so without this the app never hears the camera open, move or zoom. This
    reads them from VRChat's OSCQuery server on this PC instead (nothing is sent to the
    game): just the camera mode twice a second while the camera is closed (5 times with
    the Spout Monitor open or HDR Photo on); while it's open,
    the whole /usercamera folder (pose, zoom, exposure, auto-level) 10 times a second with
    the Spout Monitor open (live Camera Pose), else twice a second; the pose alone up to 60 times
    a second while VR Mode shows its spirit level. Calls emit(addr, value) for each value that changed, like an incoming OSC message."""
    level = staticmethod(lambda: False)         # does VR Mode's spirit level want the camera's angles all the time?
    WANTED = (CAMERA_MODE, POSE_ADDR, AUTO_LEVEL_PITCH, AUTO_LEVEL_ROLL, CAM + "Zoom", CAM + "Exposure",
              FLY_SPEED)

    def __init__(self, emit, wanted, fast, note, remind=lambda: False):
        super().__init__(daemon=True)
        self.remind = remind                    # is there a reminder to show when the camera opens?
        self.emit, self.wanted, self.fast, self.note = emit, wanted, fast, note
        self.stop_ev = threading.Event()

    @staticmethod
    def same(a, b):
        if isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b):
            return all(abs(float(x) - float(y)) < 1e-4 for x, y in zip(a, b))
        return a == b

    def run(self):
        svc, last, mode, missing_said = None, {}, None, False
        while not self.stop_ev.is_set():
            if not self.wanted():
                last, mode = {}, None
                self.stop_ev.wait(0.5)
                continue
            if svc is None:
                try:
                    svc = find_vrchat_oscquery(2.0)
                except Exception:
                    svc = None
                if svc is None:
                    self.stop_ev.wait(3.0)
                    continue
            camera_open = mode not in (None, 0)
            try:
                vals = read_oscquery_tree(svc[0], svc[1], "/usercamera" if camera_open else CAMERA_MODE)
                if camera_open and CAMERA_MODE not in vals:
                    # folder not served whole: read the addresses one by one
                    vals = {}
                    for addr in self.WANTED:
                        vals.update(read_oscquery_tree(svc[0], svc[1], addr))
            except Exception:
                svc = None                          # VRChat restarted or went away: find it again
                continue
            if CAMERA_MODE not in vals:
                if not missing_said:
                    self.note("VRChat's OSCQuery doesn't list the camera; camera features need "
                              "'Use port 9001' on this VRChat version.")
                    missing_said = True
                self.stop_ev.wait(2.0)
                continue
            try:
                mode = int(round(float(vals[CAMERA_MODE])))
            except (TypeError, ValueError):
                mode = None
            for addr in self.WANTED:
                if addr in vals and not self.same(vals[addr], last.get(addr)):
                    last[addr] = vals[addr]
                    self.emit(addr, vals[addr])
            if mode not in (None, 0) and not camera_open:
                continue                            # just opened: read everything right away
            # closed: a little quicker when there may be a reminder to show, so it isn't late
            if mode not in (None, 0):
                if not self.angles(svc, last):
                    self.stop_ev.wait(0.1 if self.fast() else 0.5)
            else:
                self.stop_ev.wait(0.2 if self.fast() or self.remind() else 0.5)

    def angles(self, svc, last):
        """For the spirit level: a tenth of a second of reading just the pose, 60 times a second at most. False = not
        wanted, or it didn't work (the loop goes on as usual)."""
        end = time.monotonic() + 0.1
        while self.level() and not self.stop_ev.is_set():
            began = time.monotonic()
            if began >= end:
                return True
            try:
                pose = read_oscquery_tree(svc[0], svc[1], POSE_ADDR, timeout=0.3).get(POSE_ADDR)
            except Exception:
                return False
            if not isinstance(pose, tuple) or len(pose) != 6:
                return False
            if not self.same(pose, last.get(POSE_ADDR)):
                last[POSE_ADDR] = pose
                self.emit(POSE_ADDR, pose)
            self.stop_ev.wait(max(1 / 60 - (time.monotonic() - began), 0.001))
        return False

    def stop(self):
        self.stop_ev.set()


# ---------------------------------------------------------------------------- main window
class Controller(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} - {APP_BUILD}")
        self.client = SimpleUDPClient(VRC_IP, SEND_PORT)
        self.bridge = Bridge()
        self.bridge.message.connect(self.on_osc)
        self.bridge.synced.connect(self.on_synced)
        self.rows = {}            # addr -> row object
        self.groups = {}          # group name -> [rows]
        self.switching = False    # the Lens switch is zeroing its sliders
        self.show_boxes = {}      # ShowSpec key -> (spec, its checkbox)
        self.pending = {}         # addr -> wire (waiting for the send timer)
        self.touched = {}         # addr -> time you last changed it here
        self.last_rx = None
        self.listening = False
        self.presets = self.load_presets()
        self.app_settings = self.load_settings()
        self.app_settings.setdefault("remember_windows", True)
        for key in ("lock_on", "lock_pace", "lock_turns", "lock_smoothing"):    # Lock On, Builds 142-147 only
            self.app_settings.pop(key, None)
        self.spout_window = None
        self.vr = None                    # VR Mode's window
        self.vr_direct = False            # started straight in VR Mode, and this window not seen yet
        self.last_pose = None             # latest /usercamera/Pose, for the monitor's pose panel
        self.last_auto_level = {}         # AutoLevelPitch / AutoLevelRoll states
        self.scroll_boxes = {}
        self.scroll_keys = ScrollKeys(lambda name, notches: self.bridge.message.emit("@scroll", (name, notches)),
                                      lambda view: self.bridge.message.emit("@view", view), self.camera_open,
                                      lambda: self.bridge.message.emit("@tick", None),
                                      lambda: self.bridge.message.emit("@flip", None),
                                      lambda on: self.bridge.message.emit("@sprint", on))
        self.grip = GripZoom(lambda what, amount: self.bridge.message.emit("@grip_moved", (what, amount)),
                             lambda: self.bridge.message.emit("@grip_words", None),
                             lambda ok: self.bridge.message.emit("@grip_installed", ok))
        self.zoom_exact = None              # the zoom the controller works from: the box only keeps one decimal
        self.ev_exact = None              # the same for the exposure: (address, EV)
        self.held_view, self.no_views = None, 0     # what held keys show now / overlays are held off
        self.scroll_keys.start()
        self.camera_mode = None           # last /usercamera/Mode (0 = closed), None = not heard yet
        self.camera_heard = False         # any /usercamera/... message received yet
        self.print_gen = 0                # bumps per camera opening (old retries stop)

        self.flush_timer = QtCore.QTimer(self)
        self.flush_timer.setSingleShot(True)
        self.flush_timer.setInterval(SEND_INTERVAL_MS)
        self.flush_timer.timeout.connect(self.flush)

        central = QtWidgets.QWidget()
        root = QtWidgets.QVBoxLayout(central)
        root.addLayout(self.build_top_bar())

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        body = TwoColumns()                 # side by side, or one column when the window is narrow
        left, right = body.left, body.right

        left.addWidget(self.group("Camera", [ZOOM, EXPOSURE, HIDE_ME, "hide_note", "hdr_photo"],
                                  note="VRChat only applies these while its camera is open and showing. "
                                       "Pitch / roll / position: Spout Monitor > Camera Pose."))
        left.addWidget(self.group("Auto Exposure", [AE_ON, AE_COMP, AE_SMOOTH, AE_METER, AE_METER_SUBJ, AE_MOOD,
                                                    AE_HIPRI, AE_MAP, "ae_lock", "ae_status", AE_MIN, AE_MAX,
                                                    AE_CLIP],
                                  note="Camera only. Runs entirely on the avatar (smoothing and AE Lock "
                                       "included); with the Spout Monitor open this shows what it's doing."))
        # Depth Matrix's own rows only in Depth Matrix; Highlight Limit in the other modes
        for spec_ in AE_MATRIX_ROWS:                       # indented under Metering
            lab_ = getattr(self.rows.get(spec_.addr), "label", None)
            if lab_ is not None:
                lab_.setIndent(16)
            chk_ = getattr(self.rows.get(spec_.addr), "check", None)
            if lab_ is None and chk_ is not None:
                chk_.setStyleSheet("QCheckBox { margin-left: 16px; }")
        for r_ in (self.rows[AE_ON.addr], self.rows[AE_METER.addr]):
            r_.shown.connect(lambda _v: self.update_ae_rows())
        self.update_ae_rows()
        left.addWidget(self.group("Framing", ["aspect", TILT, BAR_WHITE, WOBBLE, WOBBLE_SPEED]))
        left.addWidget(self.group("Before / After", [SIDE_ON, SIDE_LINE, SIDE_LABELS]))
        left.addWidget(self.group("Background Mask", [POP_DEPTH, BACKDROP_ON, BACKDROP_IMG, BACKDROP_BLUR, "backdrop_note",
                                                      POP_FOLLOW, POP_DIST, POP_BEHIND, "pop_note", BG_EXPOSURE, POP_OVER_BARS, HI_REC,
                                                      BG_KEEP_HI, BG_SPACING, BG_BOOST],
                                  note="The distance splits subject from background. Highlight "
                                       "Recovery works on the background before Depth of Field turns "
                                       "lights into bokeh."))
        self.rows[POP_BEHIND.addr].label.setIndent(16)
        self.rows[BACKDROP_IMG.addr].label.setIndent(16)
        self.rows[BACKDROP_BLUR.addr].check.setStyleSheet("QCheckBox { margin-left: 16px; }")
        for r_ in (self.rows[POP_DEPTH.addr], self.rows[BACKDROP_ON.addr], self.rows[HI_REC.addr], self.rows[POP_FOLLOW.addr]):
            r_.shown.connect(lambda _v: self.update_mask_rows())
        for r_ in (self.rows[BACKDROP_ON.addr], self.rows[BACKDROP_IMG.addr]):
            r_.shown.connect(lambda _v: self.update_front())
        self.rows[POP_BEHIND.addr].shown.connect(lambda _v: self.update_mask_note())
        self.update_mask_rows()
        self.mask_timer = QtCore.QTimer(self)               # notices when the stream stops telling
        self.mask_timer.timeout.connect(self.update_mask_note)
        self.mask_timer.timeout.connect(self.update_backdrop_note)
        self.mask_timer.start(1000)
        left.addWidget(self.group("Ambient Occlusion", [AO_ON, AO_METHOD, AO_THICKNESS, AO_BOUNCE,
                                                        AO_STRENGTH, AO_RADIUS, AO_HIGHLIGHTS, AO_SMOOTH,
                                                        AO_QUALITY, AO_QUALITY_EXT, AO_VIEW],
                                  note="Camera only. Shares the depth light with the Background Mask."))
        # Metering lives in the Spout Monitor, like Depth of Field below
        self.metering_box = self.group("Metering", ["ire_scale", FALSE_COLOR, ZEBRA_HIGH, ZEBRA_HIGH_LEVEL,
                                               ZEBRA_LOW, ZEBRA_LOW_LEVEL],
                                  note="Shows in the camera preview only, never in photos.")
        left.addStretch(1)
        right.addWidget(self.group("Lens Corrections", [LENS_SHOW, DISTORTION, MUSTACHE, CA]))
        # Depth of Field lives in the Spout Monitor (in its scrolling part); it's built
        # here so presets, sync and OSC always have its rows, and waits hidden while the
        # monitor is closed
        self.dof_box = self.group("Depth of Field", [DOF_ON, DOF_AF, DOF_VIEW, DOF_AF_AREA, DOF_AF_RADIUS,
                                                     DOF_FOCUS, DOF_APERTURE,
                                                     DOF_QUALITY, DOF_QUALITY_EXT, DOF_AFX, DOF_AFY,
                                                     DOF_SHAPE, DOF_ROTATION, DOF_ROUNDNESS, DOF_CATEYE, DOF_OVAL,
                                                     DOF_EXPLODE, DOF_EXP_STRETCH, DOF_EXP_SHARP, DOF_EXP_GLOW,
                                                     TILT_SHIFT, DOF_TILT, DOF_TILT_DIR, SHIFT_V, "shift_match",
                                                     SHIFT_H],
                                  note="Camera only. Turn the VRChat camera's own Focus off. Shares the "
                                       "depth light with the Background Mask and AO.")
        for spec_ in (DOF_ON, DOF_AF_AREA, DOF_EXPLODE, TILT_SHIFT, POP_DEPTH, BACKDROP_ON, POP_FOLLOW, DOF_AF):
            self.rows[spec_.addr].shown.connect(lambda _v: self.update_dof_rows())
        for spec_ in (DOF_AF, DOF_FOCUS):
            self.rows[spec_.addr].shown.connect(lambda _v: self.update_mask_note())
        self.update_dof_rows()
        self.park_monitor_boxes()
        right.addWidget(self.group("Bloom", [BLOOM_ON, BLOOM_I, BLOOM_T, BLOOM_R]))
        right.addWidget(self.group("Anamorphic Flare", [FLARE_ON, FLARE_SHAPE, FLARE_INTENSITY, FLARE_THRESHOLD,
                                                       FLARE_LENGTH, FLARE_FALLOFF, FLARE_THICKNESS, FLARE_ANGLE,
                                                       FLARE_NEUTRAL, FLARE_HUE, "flare_presets", FLARE_SAT],
                                   note="Camera only. Added before Color, so white balance and the "
                                        "other color settings apply to it."))
        right.addWidget(self.group("Color", [WB_TEMP, "wb_presets", WB_TINT, WB_SHOW, WB_EXTRA_R, WB_EXTRA_B, DEHAZE, DEHAZE_TINT, VIBRANCE, SATURATION,
                                             TONE_SHOW, CONTRAST, HIGHLIGHTS, SHADOWS, WHITES, BLACKS]))
        for spec_ in TONE_SHOW.hides + WB_SHOW.hides:      # indented under their checkbox
            self.rows[spec_.addr].label.setIndent(16)
        self.rows[DEHAZE_TINT.addr].check.setStyleSheet("QCheckBox { margin-left: 16px; }")
        for spec_ in WB_SHOW.hides:
            self.rows[spec_.addr].shown.connect(lambda _v: self.open_wb_extra())
        right.addWidget(self.group("Screen Space Reflections", [SSR_ON, SSR_STRENGTH, SSR_ROUGH, SSR_STOCH, SSR_SHARE,
                                                  SSR_FLOOR, SSR_PROBE, SSR_QUALITY, SSR_DIST, SSR_VIEW]))
        for r_ in (self.rows[SSR_ON.addr], self.rows[SSR_STOCH.addr]):
            r_.shown.connect(lambda _v: self.update_mask_rows())
        self.update_mask_rows()
        right.addWidget(self.group("Vignette", [VIG_AMOUNT, VIG_SHOW, VIG_MID, VIG_ROUND, VIG_FEATHER, VIG_HIGH, VIG_STYLE]))
        for spec_ in VIG_SHOW.hides:                       # indented under their checkbox
            self.rows[spec_.addr].label.setIndent(16)
        right.addWidget(self.group("Hotkeys", [HOTKEYS_SHOW, "scroll_exposure", "scroll_zoom", "hold_rainbow", "hold_focus",
                                               "tick_backdrop", "hold_sprint", "lens_alt"]))
        right.addStretch(1)

        scroll.setWidget(body)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)   # it stacks instead
        scroll.setMinimumWidth(body.minimumSizeHint().width() + scroll.verticalScrollBar().sizeHint().width() + 4)
        root.addWidget(scroll, 1)
        self.setCentralWidget(central)

        self.status_text = QtWidgets.QLabel()
        # a long message is cut at the window edge (full text in its tooltip), never widening it
        self.status_text.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Preferred)
        self.statusBar().addWidget(self.status_text, 1)

        self.tick = QtCore.QTimer(self)
        self.tick.timeout.connect(self.update_live_dot)
        self.tick.start(500)

        self.start_lens_alt()
        self.start_max_quality()
        self.start_listener()
        self.sign_value, self.focus_flash = 0.0, False
        self.sign_timer = QtCore.QTimer(self)         # the reminders on the camera preview
        self.sign_timer.setSingleShot(True)
        self.sign_timer.setInterval(self.SIGN_MS)
        self.sign_timer.timeout.connect(self.on_sign_timeout)
        # Camera values over OSCQuery (see CameraWatcher): only while listening via OSCQuery
        self.mode_watch_on = False
        self.hdr_watcher = HdrWatcher(lambda text: self.bridge.message.emit("@status", text),
                                      lambda size: self.bridge.message.emit("@hdr_size", None))
        self.hdr_watcher.start()
        self.world_fix = WorldFix(self)
        self.gray_card = GrayCard(self)
        self.focus_light = FocusLight(self)
        self.hide_me = HideMe(self)
        self.mode_watcher = CameraWatcher(self.bridge.message.emit, lambda: self.mode_watch_on,
                                          lambda: self.spout_window is not None or self.fly_busy(),
                                          lambda text: self.bridge.message.emit("@status", text),
                                          lambda: self.hdr_watcher.on)
        self.mode_watcher.level = lambda: self.vr is not None and self.vr.level_on()
        self.mode_watcher.start()
        self.mode_watch_timer = QtCore.QTimer(self)
        self.mode_watch_timer.setInterval(1000)
        self.mode_watch_timer.timeout.connect(self.update_mode_watch)
        self.mode_watch_timer.start()
        self.update_mode_watch()
        # Auto exposure readout (see on_ae_readout / ae_tick): display only, the avatar does it all
        self.ae_target = None             # latest exposure from the stream (EV)
        self.ae_target_time = 0.0
        self.ae_timer = QtCore.QTimer(self)
        self.ae_timer.setInterval(100)
        self.ae_timer.timeout.connect(self.ae_tick)
        self.ae_timer.start()
        self.refresh_presets()
        self.resize(1060, 760)
        geo = self.app_settings.get("main_geometry")
        if geo and self.app_settings.get("remember_windows", True):
            self.restoreGeometry(QtCore.QByteArray.fromHex(geo.encode()))
        self.sync_found = False
        self.sync_retry = QtCore.QTimer(self)
        self.sync_retry.setSingleShot(True)
        self.sync_retry.setInterval(self.SYNC_RETRY_MS)
        self.sync_retry.timeout.connect(lambda: self.sync_from_vrchat(again=True))
        if HAVE_ZEROCONF:
            QtCore.QTimer.singleShot(800, self.sync_from_vrchat)

    # ---------------------------------------------------------------- layout helpers
    def build_top_bar(self):
        bar = FlowLayout(hspacing=8, vspacing=6)      # wraps onto more rows in a narrow window
        self.dot = QtWidgets.QLabel("●")
        self.dot_text = QtWidgets.QLabel("starting")
        bar.addWidget(hbox(self.dot, self.dot_text, spacing=4))
        spout = QtWidgets.QPushButton("Spout Monitor")
        spout.setToolTip("Floating window showing VRChat's camera through Spout\n"
                         "(camera in Stream mode with Spout Stream on)")
        spout.clicked.connect(self.open_spout_monitor)
        bar.addWidget(spout)
        vr = QtWidgets.QPushButton("VR Mode")
        vr.setToolTip("One large window with the camera's picture and only the main controls, for a laser pointer in a\n"
                      "headset (through your desktop overlay). Exit VR Mode, under More, brings this window back.\n"
                      f"\"{VR_LAUNCHER}\", next to this app, starts it straight in VR Mode")
        vr.clicked.connect(lambda: self.enter_vr())
        bar.addWidget(vr)
        self.bypass_btn = QtWidgets.QPushButton("Bypass")
        self.bypass_btn.setCheckable(True)
        self.bypass_btn.setToolTip(
            "Turns all of LensFX off (no effects, no bars, no metering) so the camera shows the\n"
            "plain VRChat picture. Click again to turn it back on. Your settings aren't changed.\n"
            "Not saved: LensFX is always on after an avatar reload. Needs the current installer.")
        self.bypass_btn.toggled.connect(self.on_bypass_toggled)
        bar.addWidget(self.bypass_btn)
        self.max_quality_btn = QtWidgets.QPushButton("Max Quality")
        self.max_quality_btn.setCheckable(True)
        self.max_quality_btn.setToolTip(
            "Turns every Quality slider (Ambient Occlusion, Depth of Field, Reflections) up to its\n"
            "maximum: 64× where Extended Quality is on, otherwise the normal limit (AO 8×, Depth of\n"
            "Field 16×). With Use Stochastic SSR on, Shared Rays goes to 256 too.\n"
            "Click again to go back to what they were (also after restarting the app).\n"
            "For photos: the camera preview's frame rate can drop a lot")
        bar.addWidget(self.max_quality_btn)
        self.port9001 = QtWidgets.QCheckBox("Use port 9001")
        self.port9001.setToolTip(
            "Hear VRChat the old way, on its port 9001, instead of OSCQuery.\n"
            "Only one app can use 9001, so this BLOCKS face-tracking apps (VRCFaceTracking) and\n"
            "other OSC apps. Only use it if camera values from the game stop showing up here.")
        self.port9001.setChecked(bool(self.app_settings.get("osc_port_9001", False)))
        self.port9001.toggled.connect(self.on_port9001_toggled)
        bar.addWidget(self.port9001)

        self.preset_box = QtWidgets.QComboBox()
        self.preset_box.setMinimumWidth(150)
        load = QtWidgets.QPushButton("Load")
        load.setToolTip("Everything the preset has. Your Exposure and AE Compensation stay as they are.")
        load.clicked.connect(self.load_preset)
        save = QtWidgets.QPushButton("Save As…")
        save.clicked.connect(self.save_preset)
        delete = QtWidgets.QPushButton("Delete")
        delete.clicked.connect(self.delete_preset)
        bar.addWidget(hbox(QtWidgets.QLabel("Preset"), self.preset_box))
        bar.addWidget(hbox(load, save, delete, spacing=4))
        self.remember_windows = QtWidgets.QCheckBox("Remember window positions")
        self.remember_windows.setToolTip("Reopen this window and the Spout Monitor at the size and place\n"
                                         "you left them. Off: they open at their standard size.")
        self.remember_windows.setChecked(bool(self.app_settings.get("remember_windows", True)))
        self.remember_windows.toggled.connect(lambda on: self.app_settings.__setitem__("remember_windows", on))
        bar.addWidget(self.remember_windows)
        return bar

    def group(self, title, specs, note=None):
        box = QtWidgets.QGroupBox(title)
        grid = QtWidgets.QGridLayout(box)
        grid.setColumnStretch(1, 1)
        rows = []
        r = 0
        at = {}                                   # spec (or its name) -> its grid row
        for spec in specs:
            at[spec if isinstance(spec, str) else spec.addr] = r
            if not hasattr(self, "row_where"):
                self.row_where = {}
            self.row_where[spec if isinstance(spec, str) else spec.addr] = (grid, r)
            if isinstance(spec, ShowSpec):
                chk = QtWidgets.QCheckBox(spec.label)
                chk.setToolTip(spec.tip)
                grid.addWidget(chk, r, 0, 1, 4)
                self.show_boxes[spec.key] = (spec, chk)
                r += 1
                continue
            if spec in ("pop_note", "backdrop_note", "hide_note"):
                lab = QtWidgets.QLabel("")
                lab.setStyleSheet("color: #8a8a8a;")
                lab.setWordWrap(True)
                lab.setIndent(16)
                lab.setMinimumWidth(120)
                setattr(self, spec, lab)
                grid.addWidget(lab, r, 0, 1, 4)
                r += 1
                continue
            if spec == "ae_status":
                self.ae_status = QtWidgets.QLabel("")
                self.ae_status.setStyleSheet("color: #8a8a8a;")
                self.ae_status.setWordWrap(True)
                self.ae_status.setMinimumWidth(120)
                grid.addWidget(self.ae_status, r, 0, 1, 4)
                r += 1
                continue
            if spec == "lens_alt":
                self.lens_alt = QtWidgets.QCheckBox("Hold Left Alt to Enable Lens Corrections")
                self.lens_alt.setToolTip(
                    "Distortion, Mustache and Chromatic Aberration only apply while you hold Left Alt, so you can frame the shot\n"
                    "without them. Works while the VRChat camera is open; this app has to be running.\n"
                    "Hold Left Alt while moving the sliders to see what they do.\n"
                    "Pop-Out Over Bars is off while you hold it" if sys.platform == "win32" else
                    "Needs Windows")
                self.lens_alt.setEnabled(sys.platform == "win32")
                self.lens_alt.toggled.connect(self.on_lens_alt)
                self.lens_guide = QtWidgets.QCheckBox("Framing Guide")
                self.lens_guide.setToolTip(
                    "While you aren't holding Left Alt, the camera preview shows the outline of what the picture\n"
                    "will hold once Distortion and Mustache apply.\n"
                    "Photos don't get it if their size differs from the stream's. Pre-Capture leaves out\n"
                    "the pictures that have it")
                self.lens_guide.setChecked(bool(self.app_settings.get("lens_guide", True)))
                self.lens_guide.toggled.connect(self.on_lens_guide)
                self.lens_dark = QtWidgets.QCheckBox("Darken Outside")
                self.lens_dark.setToolTip("Also darkens everything outside the Framing Guide's outline")
                self.lens_dark.setChecked(bool(self.app_settings.get("lens_guide_dark", False)))
                self.lens_dark.setEnabled(self.lens_guide.isChecked())
                self.lens_dark.toggled.connect(self.on_lens_guide)
                self.lens_guides = hbox(self.lens_guide, self.lens_dark, spacing=16)
                self.lens_guides.layout().setContentsMargins(16, 0, 0, 0)
                self.lens_guides.layout().addStretch(1)
                self.lens_guides.hide()                     # until the box above is ticked
                both = QtWidgets.QWidget()
                rows_ = QtWidgets.QVBoxLayout(both)
                rows_.setContentsMargins(0, 0, 0, 0)
                rows_.addWidget(self.lens_alt)
                rows_.addWidget(self.lens_guides)
                grid.addWidget(both, r, 0, 1, 4)
                r += 1
                continue
            if spec in self.SCROLL:
                name, text, tip = self.SCROLL[spec]
                chk = QtWidgets.QCheckBox(text)
                chk.setToolTip(tip + "\nWorks while the VRChat camera is open and VRChat "
                               + ("is" if name == "sprint" else "or this app is") + " in front.\n"
                               + ("VRChat doesn't get Tab then, so your cursor stays hidden. Untick this to use Tab there."
                                  if name == "focus" else "VRChat still gets the keys and the wheel too") if sys.platform == "win32" else "Needs Windows")
                chk.setEnabled(sys.platform == "win32")
                chk.setChecked(chk.isEnabled() and bool(self.app_settings.get(spec, False)))
                self.scroll_keys.on[name] = chk.isChecked()
                chk.toggled.connect(lambda on, n=name, k=spec: self.on_scroll_box(n, k, on))
                self.scroll_boxes[spec] = chk
                if name == "sprint":
                    chk = self.build_fly_speeds(chk)
                grid.addWidget(chk, r, 0, 1, 4)
                r += 1
                continue
            if spec == "hdr_photo":
                self.hdr_box = QtWidgets.QCheckBox("HDR Photo (DNG)")
                self.hdr_box.setToolTip(
                    "Photos you take in VRChat also become a DNG with the scene's full brightness range,\n"
                    "for Lightroom and other raw editors. It's saved beside the photo, at half the photo's\n"
                    "width and height (8K photo: 4K DNG). The photo itself looks scrambled: it carries the\n"
                    "data. Depth of field, bloom and the other lens effects are included; the Color section,\n"
                    "vignette, letterbox bars and metering aren't. The photo size has to be larger than the\n"
                    "stream's. Off again when the app closes")
                self.hdr_box.toggled.connect(self.on_hdr_photo)
                self.hdr_hud = QtWidgets.QCheckBox("HUD Reminder")
                self.hdr_hud.setToolTip(
                    "Shows \"HDR ON\" on the camera preview for a second when the camera opens, with the size\n"
                    "the DNG will have. That's half your photo size, as last seen in a VRChat photo.")
                self.hdr_hud.setChecked(bool(self.app_settings.get("hud_reminder_hdr", True)))
                self.hdr_hud.toggled.connect(lambda on: self.app_settings.update(hud_reminder_hdr=on))
                line = hbox(self.hdr_box, self.hdr_hud, spacing=16)
                line.layout().addStretch(1)
                grid.addWidget(line, r, 0, 1, 4)
                r += 1
                continue
            if spec == "ae_lock":
                self.ae_lock = QtWidgets.QCheckBox("AE Lock")
                self.ae_lock.setToolTip("Holds the exposure where it is now (like half-pressing a camera's shutter)\n"
                                        "until you untick it. Compensation still works while locked.\n"
                                        "Done in game (also in the Action Menu); not remembered")
                self.ae_lock.toggled.connect(self.on_ae_lock)
                grid.addWidget(self.ae_lock, r, 0, 1, 4)
                r += 1
                continue
            if spec == "ire_scale":
                self.ire_label = QtWidgets.QLabel("IRE")
                self.ire = IreScale()
                grid.addWidget(self.ire_label, r, 0)
                grid.addWidget(self.ire, r, 1, 1, 3)
                r += 1
                continue
            if spec == "wb_presets":
                grid.addWidget(self.build_wb_presets(), r, 1, 1, 3)
                r += 1
                continue
            if spec == "shift_match":
                btn = QtWidgets.QPushButton("Match Camera Tilt")
                btn.setToolTip("Set Vertical Shift to the VRChat camera's current up/down tilt, so\n"
                               "vertical lines come out straight")
                btn.clicked.connect(self.match_camera_tilt)
                grid.addWidget(btn, r, 1, 1, 3, Qt.AlignLeft)
                r += 1
                continue
            if spec == "flare_presets":
                presets = self.build_flare_presets()
                self.rows[FLARE_NEUTRAL.addr].shown.connect(lambda on, w=presets: w.setEnabled(not on))
                grid.addWidget(presets, r, 1, 1, 3)
                r += 1
                continue
            if spec == "aspect":
                row = AspectRow(grid, r, self)
                addr = ASPECT_ADDR
            elif isinstance(spec, SliderSpec):
                row = SliderRow(spec, grid, r, self)
                addr = spec.addr
            elif isinstance(spec, ChoiceSpec):
                row = ChoiceRow(spec, grid, r, self)
                addr = spec.addr
            else:
                row = ToggleRow(spec, grid, r, self)
                addr = spec.addr
            row.changed.connect(self.on_user_change)
            if spec is FALSE_COLOR:
                row.shown.connect(self.update_ire_scale)
            if spec is AO_METHOD:
                for b, tip in zip(row.buttons, AO_METHOD_TIPS):
                    b.setToolTip(tip)
            if spec is FLARE_SHAPE:
                for b, tip in zip(row.buttons, FLARE_SHAPE_TIPS):
                    b.setToolTip(tip)
            if spec is DOF_FOCUS:
                # manual focus only matters with Autofocus off; the AF point only with it on
                af_row = self.rows[DOF_AF.addr]
                af_row.shown.connect(lambda on, r=row: r.set_enabled(not on))
                row.set_enabled(af_row.wire() < 0.5)
            if spec in (DOF_AFX, DOF_AFY):
                af_row = self.rows[DOF_AF.addr]
                af_row.shown.connect(lambda on, r=row: r.set_enabled(on))
                row.set_enabled(af_row.wire() > 0.5)
            if spec in (DOF_EXP_STRETCH, DOF_EXP_SHARP, DOF_EXP_GLOW):
                exp_row = self.rows[DOF_EXPLODE.addr]
                exp_row.shown.connect(lambda on, r=row: r.set_enabled(on))
                row.set_enabled(exp_row.wire() > 0.5)
            if spec is DOF_TILT_DIR:
                tilt_row = self.rows[DOF_TILT.addr]
                tilt_row.shown.connect(lambda v, r=row: r.set_enabled(v > 0.0))
                row.set_enabled(tilt_row.box.value() > 0.0)
            if spec is DOF_ROTATION or spec is DOF_ROUNDNESS:
                # rotation: any shape but Round; roundness: the bladed polygons only
                shape_row = self.rows[DOF_SHAPE.addr]
                if spec is DOF_ROTATION:
                    def ok(v):
                        return v > 0.5 / 11
                else:
                    def ok(v):
                        return 0.5 / 11 < v < 6.5 / 11
                shape_row.shown.connect(lambda v, r=row, ok=ok: r.set_enabled(ok(v)))
                row.set_enabled(ok(shape_row.wire()))
            if spec in (FLARE_HUE, FLARE_SAT):     # greyed out with Neutral Color on
                neutral = self.rows[FLARE_NEUTRAL.addr]
                neutral.shown.connect(lambda on, r=row: r.set_enabled(not on))
                row.set_enabled(neutral.wire() < 0.5)
            if spec is WB_TEMP or spec is WB_TINT:
                row.slider.setStyleSheet(TEMP_GROOVE if spec is WB_TEMP else TINT_GROOVE)
            if spec is FLARE_HUE:
                row.slider.setStyleSheet(HUE_GROOVE)
            if spec is FLARE_SAT:
                hue_row = self.rows[FLARE_HUE.addr]
                hue_row.shown.connect(lambda h, r=row: r.slider.setStyleSheet(strength_groove(h)))
                row.slider.setStyleSheet(strength_groove(hue_row.box.value()))
            if spec in (BG_SPACING, BG_BOOST):
                # the other two dials act on what Keep Highlights calls a light
                keep_row = self.rows[BG_KEEP_HI.addr]
                keep_row.shown.connect(lambda v, r=row: r.set_enabled(v > 0.001))
                row.set_enabled(keep_row.wire() > 0.001)
            if spec in (AO_THICKNESS, AO_BOUNCE):
                # Only GTAO Hybrid, RMAO and Cone RMAO use these: greyed out for the others
                row.label.setIndent(16)
                method_row = self.rows[AO_METHOD.addr]
                method_row.shown.connect(lambda v, r=row: r.set_enabled(ao_uses_thickness(v)))
                row.set_enabled(ao_uses_thickness(method_row.wire()))
            if spec in (DOF_AF_AREA, POP_FOLLOW):          # ticking it here turns Autofocus on too
                row.check.clicked.connect(lambda on: on and self.set_values({DOF_AF.addr: 1.0}))
            if spec is DOF_AF:
                # the Spout Monitor's picker, on Autofocus's own line (the monitor hooks it up)
                recenter = QtWidgets.QPushButton("Recenter AF")
                recenter.setToolTip("Put the AF point back in the middle of the picture")
                recenter.setAutoDefault(False)
                recenter.clicked.connect(self.recenter_af)
                self.af_recenter = recenter
                self.af_pick = row.add_side_button(
                    grid, r, "Pick AF Point",
                    "Click what LensFX's Depth of Field should focus on. Sets the AF point there and turns\n"
                    "Autofocus on, so focus follows whatever is under that point.",
                    lambda: None, extra=recenter)
                self.af_pick.setCheckable(True)
                self.af_pick.setStyleSheet(PICK_BUTTON_STYLE)
                self.af_flip = QtWidgets.QPushButton("Flip AF Pos")
                self.af_flip.setToolTip(
                    "Mirrors the AF point or area: from the left side of the picture to the right, or back.\n"
                    "Show Focus flashes for a second so you see where it is now (needs Depth of Field and\n"
                    "Autofocus on)")
                self.af_flip.setAutoDefault(False)
                self.af_flip.clicked.connect(lambda: self.flip_af())
                hl = recenter.parentWidget().layout()
                hl.insertWidget(hl.indexOf(recenter), self.af_flip)
            if spec is DOF_VIEW and getattr(self, "af_recenter", None) is not None:
                # Show Focus sits on the Autofocus line, right of Recenter AF
                grid.removeWidget(row.check)
                hl = self.af_recenter.parentWidget().layout()
                hl.insertWidget(hl.indexOf(self.af_recenter) + 1, row.check)
                self.focus_hud = QtWidgets.QCheckBox("HUD Reminder")
                self.focus_hud.setToolTip(
                    "Flashes Show Focus on the camera preview for a second when the camera opens, so you see where\n"
                    "the AF point or area is, and for 1/4 second when you pick an AF point.\n"
                    "Only with Depth of Field and Autofocus on")
                self.focus_hud.setChecked(bool(self.app_settings.get("hud_reminder_focus", True)))
                self.focus_hud.toggled.connect(lambda on: self.app_settings.update(hud_reminder_focus=on))
                hl.insertWidget(hl.indexOf(row.check) + 1, self.focus_hud)
            if spec is DOF_QUALITY_EXT:
                # bokeh Quality stops at 16x unless its Extended Quality is on
                q_row = self.rows[DOF_QUALITY.addr]
                row.shown.connect(lambda on, r=q_row: r.set_limit(64 if on else 16))
                q_row.set_limit(64 if row.wire() > 0.5 else 16)
                row.add_side_button(grid, r, "Reset to 1×", "Set bokeh Quality back to 1×", q_row.reset)
            if spec is AO_QUALITY_EXT:
                # Quality stops at 8x unless Extended Quality is on
                q_row = self.rows[AO_QUALITY.addr]
                q_row.label.setToolTip(AO_QUALITY.tip)
                row.shown.connect(lambda on, r=q_row: r.set_limit(64 if on else 8))
                q_row.set_limit(64 if row.wire() > 0.5 else 8)
                row.add_side_button(grid, r, "Reset to 1×", "Set AO Quality back to 1×", q_row.reset)
            if spec is AO_SMOOTH:
                method_row = self.rows[AO_METHOD.addr]
                method_row.shown.connect(lambda v, r=row: r.set_enabled(ao_uses_normals(v)))
                row.set_enabled(ao_uses_normals(method_row.wire()))
            self.rows[addr] = row
            rows.append(row)
            r += 1
        if note:
            lab = QtWidgets.QLabel(note)
            lab.setStyleSheet("color: #8a8a8a;")
            lab.setWordWrap(True)                 # wraps instead of setting the window's width
            lab.setMinimumWidth(120)
            grid.addWidget(lab, r, 0, 1, 4)
            r += 1
        if title not in NO_RESET_GROUPS:
            reset = QtWidgets.QPushButton(RESET_LABELS.get(title, f"Reset {title}"))
            reset.setToolTip("Puts this section's settings back to their starting values.\n"
                             "Doesn't switch the effect itself on or off")
            reset.clicked.connect(lambda: self.reset_group(rows, "ae_lock" in at))
            grid.addWidget(reset, r, 0, 1, 4, Qt.AlignLeft)
            r += 1
        # Kept for presets, sync and Pick AF Point / Recenter AF, but not shown
        hidden = {at[spec.addr] for spec in HIDDEN_ROWS if spec.addr in at}
        if hidden:
            grid_rows_visible(grid, hidden, False)
        # A switch that shows its controls only while it's on (hidden, not greyed out)
        for master, deps in COLLAPSE.items():
            if master.addr not in at:
                continue
            m_row = at[master.addr]
            if deps == "rest":
                hide = {i for i in range(r) if i != m_row}
            else:
                hide = {at[d if isinstance(d, str) else d.addr] for d in deps}
                for d in deps:                    # indented under their switch
                    row_obj = None if isinstance(d, str) else self.rows.get(d.addr)
                    if row_obj is not None and hasattr(row_obj, "label"):
                        row_obj.label.setIndent(16)
            sw = self.rows[master.addr]
            sw.shown.connect(lambda on, g=grid, h=hide: grid_rows_visible(g, h, on))
            grid_rows_visible(grid, hide, sw.wire() > 0.5)
        for spec in specs:
            if isinstance(spec, ShowSpec):
                m_row = at[spec.addr]
                hide = ({i for i in range(r) if i != m_row} if spec.hides == "rest"
                        else {at[d.addr] for d in spec.hides})
                self.wire_show_box(spec, grid, hide)
        self.groups[title] = rows
        self.group_size = getattr(self, "group_size", {})
        self.group_size[title] = r
        return box

    def reset_group(self, rows, with_ae_lock=False):
        keep = {spec.addr for spec in RESET_KEEPS}
        for row in rows:
            if getattr(getattr(row, "spec", None), "addr", None) not in keep:
                row.reset()
        if with_ae_lock:
            self.ae_lock.setChecked(False)

    # ---------------------------------------------------------------- lens effects on Left Alt
    def start_lens_alt(self):
        """Once the rows exist: the key timer, and last time's setting with its amounts (the
        avatar itself only has zeros while the key isn't held)."""
        self.alt_held = False
        self.alt_timer = QtCore.QTimer(self)
        self.alt_timer.setTimerType(Qt.PreciseTimer)
        self.alt_timer.setInterval(10)
        self.alt_timer.timeout.connect(self.alt_tick)
        self.mask_timer.timeout.connect(self.send_guide)        # the stream's size may have changed
        if self.app_settings.get("lens_alt") and self.lens_alt.isEnabled():
            for addr, wire in (self.app_settings.get("lens_alt_values") or {}).items():
                if addr in LENS_ADDRS and isinstance(wire, (int, float)):
                    self.rows[addr].set_wire(float(wire))
            self.lens_alt.setChecked(True)

    def on_lens_alt(self, on):
        self.app_settings["lens_alt"] = on
        self.lens_guides.setVisible(on)
        self.alt_held = on and self.alt_down()
        if on:
            self.alt_timer.start()
        else:
            self.alt_timer.stop()
        self.send_lens()
        self.find_photo_size()
        self.write_settings()

    def on_lens_guide(self, _on):
        self.app_settings["lens_guide"] = self.lens_guide.isChecked()
        self.app_settings["lens_guide_dark"] = self.lens_dark.isChecked()
        self.lens_dark.setEnabled(self.lens_guide.isChecked())
        self.send_guide()
        self.write_settings()

    guide_sent = None           # the values LensFX has, None = send them whatever they are
    guide_photo = 0             # the longer side of the newest VRChat photo, 0 = none found
    guide_off = False           # the app is closing

    def guide_showing(self):
        """Does the framing guide show? Only while the hotkey is on, Left Alt isn't held and there's
        something to see. Not while overlays are held off (a photo from here, a measurement)."""
        return (self.lens_gated() and not self.alt_held and self.lens_guide.isChecked()
                and not self.no_views and not self.guide_off
                and any(abs(self.rows[s.addr].wire() - s.default_wire) > 1e-3 for s in (DISTORTION, MUSTACHE)))

    def guide_photo_value(self):
        mon = self.spout_window
        photo = 1920 if self.camera_mode == MODE_PRINT else self.guide_photo
        return guide_photo_wire(photo, max(mon.thread.stream_size) if mon is not None else 0)

    def send_guide(self):
        """Tells LensFX what the framing guide shows, if that changed."""
        showing = self.guide_showing()
        values = tuple(float(self.rows[s.addr].wire() if showing else s.default_wire)
                       for s in (DISTORTION, MUSTACHE)) + (self.guide_photo_value() if showing else 0.0,
                                                      1.0 if showing and self.lens_dark.isChecked() else 0.0)
        was = self.guide_sent
        if values != was:
            self.guide_sent = values
            for i in (2, 3, 0, 1):                  # the photo size first
                if was is None or values[i] != was[i]:
                    self.client.send_message(GUIDE_ADDRS[i], values[i])
        if self.spout_window is not None and not self.held_view:        # Pre-Capture leaves these pictures out
            if showing:
                self.spout_window.pre.view_until = time.time() + 3600
            elif was is not None and values != was:
                self.spout_window.pre.view_until = time.time() + self.SIGN_FADE_S

    def find_photo_size(self):
        """Looks up how large your VRChat photos are, so the framing guide stays out of them."""
        if not self.lens_gated():
            return

        def work():
            size = last_photo_size()
            self.bridge.message.emit("@photo_size", max(size) if size else 0)

        threading.Thread(target=work, daemon=True).start()

    def alt_down(self):
        """Left Alt counts only while the VRChat camera is open."""
        return self.camera_open() and left_alt_down()

    def alt_tick(self):
        held = self.alt_down()
        if held != self.alt_held:
            self.alt_held = held
            self.send_lens()

    def lens_gated(self):
        """Do the lens sliders wait for Left Alt? (Then what the avatar has isn't their value.)"""
        return self.vr is None and getattr(self, "lens_alt", None) is not None and self.lens_alt.isChecked()

    def pop_out_held(self):
        """Left Alt bends the picture just now: nothing pops out over the bars meanwhile."""
        return self.lens_gated() and self.alt_held

    def send_lens(self):
        for addr in LENS_ADDRS + (POP_OVER_BARS.addr,):
            self.pending.pop(addr, None)
            self.touched[addr] = time.time()
            self.send_value(addr, self.rows[addr].wire())
        self.send_guide()

    def send_value(self, addr, wire):
        """Send one control's value; a lens effect waiting for Left Alt goes out as "none"."""
        if addr in LENS_ADDRS and self.lens_gated() and not self.alt_held:
            wire = self.rows[addr].spec.default_wire
        if addr == POP_OVER_BARS.addr and self.pop_out_held():
            wire = 0.0
        if addr == self.view_addr():
            wire = 0.5 if self.held_view == "arri" else 1.0
        if addr == HIDE_ME.addr:
            self.hide_me.update()               # HideApp goes first
        self.client.send_message(addr, float(wire))
        if addr in LENS_ADDRS:
            self.send_guide()

    # ---------------------------------------------------------------- show / hide checkboxes
    def wire_show_box(self, spec, grid, hide):
        chk = self.show_boxes[spec.key][1]
        key = f"show_{spec.key}_controls"
        chk.setChecked(self.section_used(spec) if spec.zero else bool(self.app_settings.get(key, False)))
        grid_rows_visible(grid, hide, chk.isChecked())
        chk.toggled.connect(lambda on: grid_rows_visible(grid, hide, on))
        if not spec.zero:
            chk.toggled.connect(lambda on: self.app_settings.__setitem__(key, on))
            return
        chk.clicked.connect(lambda on: self.on_section_switch(spec, on))     # you, not the code
        for s in spec.zero:
            self.rows[s.addr].shown.connect(lambda _v: not self.switching and self.section_used(spec) and chk.setChecked(True))

    def section_used(self, spec):
        """Does any of the switch's sliders do something (differ from its no-effect value)?"""
        return any(abs(self.rows[s.addr].wire() - s.default_wire) > 1e-4 for s in spec.zero)

    def on_section_switch(self, spec, on):
        memory = self.app_settings.setdefault("section_memory", {})
        if not on:
            if self.section_used(spec):
                memory[spec.key] = {s.addr: float(self.rows[s.addr].wire()) for s in spec.zero}
            self.switching = True             # the sliders still to go mustn't turn it back on
            try:
                for s in spec.zero:
                    self.rows[s.addr].reset()
            finally:
                self.switching = False
        elif not self.section_used(spec):
            for addr, wire in (memory.get(spec.key) or {}).items():
                if addr in self.rows:
                    self.rows[addr].set_wire(wire)
                    self.on_user_change(addr, float(wire), True)

    def update_ire_scale(self, value):
        value = {"rainbow": 1.0, "arri": 0.5}.get(self.held_view, value)
        mode = 0 if value < 0.25 else 1 if value < 0.75 else 2
        self.ire.set_mode(mode)                 # always drawn, so the layout never shifts

    # ---------------------------------------------------------------- Spout monitor
    def park_monitor_boxes(self):
        """Keep the Depth of Field and Metering groups (hidden) while no Spout Monitor shows them."""
        for box in (self.dof_box, self.metering_box):
            box.hide()
            box.setParent(self)
            box.hide()

    def enter_vr(self, direct=False):
        """VR Mode: its window instead of this one and the Spout Monitor. The monitor keeps working hidden:
        it receives the picture and does the white balance."""
        if self.vr is not None:
            self.vr.setWindowState(self.vr.windowState() & ~Qt.WindowMinimized)
            self.vr.show()
            self.vr.raise_()
            self.vr.activateWindow()
            return
        self.vr_direct = direct
        had = self.spout_window is not None
        self.vr_monitor = "shown" if had and self.spout_window.isVisible() else "none"
        if not had:
            self.make_spout_monitor()
        self.flush()
        self.vr = VrWindow(self, self.spout_window)
        self.vr.begin()
        self.send_lens()                    # no hotkeys there: the lens effects don't wait for Left Alt
        self.vr.show()
        self.vr.raise_()
        self.vr.activateWindow()
        self.spout_window.hide()
        self.hide()

    def exit_vr(self, show=True):
        if self.vr is None:
            return
        vr, self.vr = self.vr, None
        vr.finish()
        self.send_lens()
        if show:
            self.show()
            self.raise_()
            self.activateWindow()
        if self.vr_monitor == "shown":
            size, view = self.spout_window.view.size(), self.spout_window.view
            self.spout_window.thread.target_size = size * view.devicePixelRatioF()
            self.spout_window.setVisible(show)
        else:
            self.spout_window.close()
        vr.hide()
        vr.deleteLater()
        self.vr_direct = False
        self.write_settings()

    def close_vr(self):
        """VR Mode's window was closed with its X."""
        if self.vr is None:
            return
        if not self.vr_direct:
            self.exit_vr()
            return
        self.close()                        # the app was only started for it
        QtWidgets.QApplication.quit()

    def listen_for_vr(self):
        """The VR Mode shortcut, used while this is running, asks here."""
        self.vr_server = QtNetwork.QLocalServer(self)
        self.vr_server.setSocketOptions(QtNetwork.QLocalServer.UserAccessOption)
        self.vr_server.newConnection.connect(self.on_vr_request)
        if not self.vr_server.listen(vr_channel()) and sys.platform != "win32":
            QtNetwork.QLocalServer.removeServer(vr_channel())       # left over from a crash
            self.vr_server.listen(vr_channel())

    def on_vr_request(self):
        link = self.vr_server.nextPendingConnection()
        if link is None:
            return

        def read():
            if b"vr" in bytes(link.readAll()):
                link.write(b"ok\n")
                link.flush()
                if QtWidgets.QApplication.activeModalWidget() is None:
                    self.enter_vr()
        link.readyRead.connect(read)
        link.disconnected.connect(link.deleteLater)
        if link.bytesAvailable():
            read()

    def open_spout_monitor(self):
        if self.spout_window is not None:
            self.spout_window.showNormal()
            self.spout_window.raise_()
            self.spout_window.activateWindow()
            return
        self.make_spout_monitor()
        self.spout_window.show()

    def make_spout_monitor(self):
        if not spout_available():
            install_spoutgl(self)           # if declined / failed: open anyway, without video
        self.spout_window = SpoutMonitor(self.app_settings,
                                         metering=(self.suspend_metering, self.resume_metering),
                                         ctl=self, bypass=self.set_bypass,
                                         bypass_on=lambda: self.bypass_btn.isChecked())
        self.spout_window.closed.connect(self.on_spout_closed)

    # Overlays that show in the stream (it's the camera preview) but shouldn't be in a photo
    def suspend_glow(self):
        """Bloom and flare off for a moment (white balance picker): their glow would leak
        into the sampled spot. Returns what was on, for resume_metering()."""
        return self.suspend_specs((BLOOM_ON, FLARE_ON))

    def suspend_metering(self):
        return self.suspend_specs((FALSE_COLOR, ZEBRA_HIGH, ZEBRA_LOW, AO_VIEW, SSR_VIEW, DOF_VIEW))

    def suspend_specs(self, specs):
        held = self.view_addr()                 # saved isn't empty then: something was showing
        saved = {held: float(self.rows[held].wire())} if held else {}
        if self.guide_showing():
            saved[GUIDE_ADDRS[0]] = None        # resume_metering() sends the guide as it is then
        self.show_view(None)
        self.no_views += 1                      # until resume_metering()
        self.send_guide()
        for spec in specs:
            wire = float(self.rows[spec.addr].wire())
            if wire > 0.01:
                saved[spec.addr] = wire
                self.touched[spec.addr] = time.time() + 3600     # ignore echoes until resumed
                self.client.send_message(spec.addr, 0.0)
        return saved

    # What Measure Effects can switch: name -> the controls that make it do nothing
    PERF_EFFECTS = (("Ambient Occlusion", (AO_ON,)), ("Reflections", (SSR_ON,)), ("Depth of Field", (DOF_ON,)),
                    ("Bloom", (BLOOM_ON,)), ("Anamorphic Flare", (FLARE_ON,)),
                    ("Lens Corrections", (DISTORTION, MUSTACHE, CA)), ("Auto Exposure", (AE_ON,)),
                    ("Background Mask", (POP_DEPTH,)), ("Backdrop", (BACKDROP_ON,)))
    perf_overlays = None

    def send_perf(self, value):
        """LensFX/Perf: 0 off, 0.5 frame times take turns with the readouts, 1 frame times only."""
        self.client.send_message(P + "Perf", float(value))

    def perf_effects(self):
        """Names of the effects that are on (Lens: not while it waits for Left Alt)."""
        gated = self.lens_gated() and not self.alt_held
        return [name for name, specs in self.PERF_EFFECTS
                if any(abs(self.rows[s.addr].wire() - s.default_wire) > 1e-3 and not (gated and s.addr in LENS_ADDRS)
                       for s in specs)]

    def perf_start(self):
        self.perf_overlays = self.suspend_metering()    # Show AO Only and the like change the work
        self.perf_off = set()

    def perf_hold(self, off):
        """Holds these effects off in game and the others as their controls say. None = finished."""
        if self.perf_overlays is None:
            return
        want = {s.addr for name, specs in self.PERF_EFFECTS if name in (off or ()) for s in specs}
        for _, specs in self.PERF_EFFECTS:
            for s in specs:
                if s.addr in want and s.addr not in self.perf_off:
                    self.touched[s.addr] = time.time() + 3600    # ignore echoes until it's back
                    self.client.send_message(s.addr, float(s.default_wire))
                elif s.addr in self.perf_off and s.addr not in want:
                    self.send_value(s.addr, self.rows[s.addr].wire())
                    self.touched[s.addr] = time.time()
        self.perf_off = want
        if off is None:
            self.resume_metering(self.perf_overlays)
            self.perf_overlays = None

    def set_bypass(self, on):
        """LensFX/Bypass: 1 switches the whole effect off (raw camera), 0 back on.
        None = whatever the Bypass switch in the top bar says."""
        if on is None:
            on = self.bypass_btn.isChecked()
        self.client.send_message(P + "Bypass", 1.0 if on else 0.0)

    def on_bypass_toggled(self, on):
        if self.spout_window is not None and (self.spout_window.photo_busy or self.spout_window.wb_raw_at is not None):
            return                          # a photo or a white balance pick; it puts this back when done
        self.set_bypass(on)
        self.status("Bypass on: LensFX is off, the camera shows the raw picture." if on
                    else "Bypass off: LensFX is back on.")

    def resume_metering(self, saved):
        self.no_views = max(0, self.no_views - 1)
        self.send_guide()
        for addr, wire in saved.items():
            if wire is None:
                continue
            self.client.send_message(addr, float(wire))
            self.touched[addr] = time.time()

    def on_spout_closed(self):
        self.no_views = 0
        self.spout_window = None
        self.send_guide()
        self.write_settings()

    def load_settings(self):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def write_settings(self):
        if self.lens_gated() or self.vr is not None and self.lens_alt.isChecked():
            self.app_settings["lens_alt_values"] = {a: float(self.rows[a].wire()) for a in LENS_ADDRS}
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.app_settings, f, indent=2)
        except OSError:
            pass

    def closeEvent(self, e):
        self.exit_vr(show=False)
        if self.pop_out_held():
            self.alt_held = False
            self.send_lens()
        self.guide_off = True
        self.send_guide()
        self.app_settings["main_geometry"] = bytes(self.saveGeometry().toHex()).decode()
        if self.spout_window is not None:
            self.spout_window.close()       # saves its own place, and writes the settings
        else:
            self.write_settings()
        self.stop_listener()            # withdraws the OSCQuery announcement
        self.mode_watcher.stop()
        if self.hdr_box.isChecked():
            self.client.send_message(HDR_ADDR, 0.0)     # photos are ordinary again without the app
        self.hdr_watcher.quit.set()
        self.scroll_keys.stop()
        self.sprint(False)
        self.show_view(None)
        self.end_hud_reminder()
        self.gray_card.shut()
        self.focus_light.shut()
        self.hide_me.off()
        self.world_fix.shut()
        super().closeEvent(e)

    def build_wb_presets(self):
        box = QtWidgets.QWidget()
        lay = QtWidgets.QHBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        for name, k in WB_PRESETS:
            b = QtWidgets.QPushButton(f"{k}")
            b.setToolTip(f"{name} ({k} K). Also resets Tint.")
            b.setMinimumWidth(44)
            b.clicked.connect(lambda _=False, k=k: self.set_white_balance(k))
            lay.addWidget(b)
        return box

    def build_flare_presets(self):
        box = QtWidgets.QWidget()
        lay = QtWidgets.QHBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        for name, hue, strength in FLARE_PRESETS:
            b = QtWidgets.QPushButton(name)
            b.setToolTip(f"{name}: Color {hue}°, Color Strength {strength}%")
            b.setMinimumWidth(44)
            b.clicked.connect(lambda _=False, h=hue, s_=strength: self.set_flare_color(h, s_))
            lay.addWidget(b)
        return box

    # ---------------------------------------------------------------- Max Quality
    MAX_QUALITY = (("AO", AO_QUALITY), ("Depth of Field", DOF_QUALITY), ("Reflections", SSR_QUALITY))

    def start_max_quality(self):
        """Once the rows exist: last time's state (the settings to go back to are kept too), and
        follow Extended Quality / Stochastic when they change while it's on."""
        saved = self.app_settings.get("max_quality_before")
        self.max_quality_btn.setChecked(isinstance(saved, dict))
        self.max_quality_btn.toggled.connect(self.on_max_quality)
        self.max_quality_modes = self.quality_modes()
        for spec in (AO_QUALITY_EXT, DOF_QUALITY_EXT, SSR_STOCH):
            self.rows[spec.addr].shown.connect(lambda _v: self.follow_max_quality())

    def quality_modes(self):
        return [self.rows[s.addr].wire() > 0.5 for s in (AO_QUALITY_EXT, DOF_QUALITY_EXT, SSR_STOCH)]

    def follow_max_quality(self):
        modes = self.quality_modes()
        if modes != self.max_quality_modes:
            self.max_quality_modes = modes
            if self.max_quality_btn.isChecked():
                self.apply_max_quality()

    def on_max_quality(self, on):
        if on:
            self.app_settings["max_quality_before"] = {
                s.addr: float(self.rows[s.addr].wire())
                for s in (AO_QUALITY, DOF_QUALITY, SSR_QUALITY, SSR_SHARE)}
            self.apply_max_quality()
        else:
            before = self.app_settings.pop("max_quality_before", None) or {}
            for addr, wire in before.items():
                row = self.rows.get(addr)
                if row is None or not isinstance(wire, (int, float)):
                    continue
                row.set_wire(wire)               # held to the limit if Extended Quality is off now
                self.on_user_change(addr, row.wire(), True)
            self.status("Max Quality off: your earlier quality settings are back.")
        self.write_settings()

    def drop_max_quality(self):
        """Switch the button off and leave the values alone (a preset is bringing its own)."""
        self.app_settings.pop("max_quality_before", None)
        self.max_quality_btn.blockSignals(True)
        self.max_quality_btn.setChecked(False)
        self.max_quality_btn.blockSignals(False)

    def apply_max_quality(self):
        done = []
        for name, spec in self.MAX_QUALITY:
            row = self.rows[spec.addr]
            row.set_display(row.box.maximum())       # follows Extended Quality (set_limit)
            self.on_user_change(spec.addr, row.wire(), True)
            done.append(f"{name} {row.box.text()}")
        if self.rows[SSR_STOCH.addr].wire() > 0.5:
            row = self.rows[SSR_SHARE.addr]
            row.set_wire(1.0)                        # 256
            self.on_user_change(SSR_SHARE.addr, row.wire(), True)
            done.append("256 Shared Rays")
        self.status("Max Quality: " + ", ".join(done) + ".")

    def set_flare_color(self, hue, strength):
        for spec, value in ((FLARE_HUE, float(hue)), (FLARE_SAT, float(strength))):
            row = self.rows[spec.addr]
            row.set_display(value)
            self.on_user_change(spec.addr, row.wire(), True)

    # ---------------------------------------------------------------- mouse wheel with a key held
    SCROLL = {"scroll_exposure": ("exposure", "Hold Left Ctrl + Scroll to Adjust Exposure",
                                  "Wheel up = brighter, 0.25 EV a notch."),
              "scroll_zoom": ("zoom", "Hold Left Shift + Scroll to Adjust Focal Length",
                              "Wheel up = higher Zoom, 5% a notch."),
              "hold_rainbow": ("rainbow", "Hold Left Ctrl + Left Shift to Show Rainbow False Color",
                               "Scrolling meanwhile adjusts Exposure, 0.25 EV a notch. Your own False Color\n"
                               "setting (Metering) comes back when you let go."),
              "hold_focus": ("focus", "Hold Tab to Show Focus, Tap to Flip AF Pos",
                             "Show Focus of Depth of Field, which has to be on. The scroll shortcuts\n"
                             "do nothing while Tab is held.\n"
                             "A quick tap (under a quarter of a second) flips the AF position left to right and then\n"
                             "shows the new one for a quarter of a second."),
              "tick_backdrop": ("backdrop", "Tilde key toggles Backdrop",
                                "Switches the Backdrop (Background Mask) on or off. The key left of 1 ( ` ~ )."),
              "hold_sprint": ("sprint", "Hold Left Shift + Direction Key to Sprint While Flying",
                              "Sets the camera's Fly Speed to the Sprint Speed below while you hold Left Shift with\n"
                              "W A S D, Q, E or an arrow key. Your Fly Speed comes back when you let go.\n"
                              "Scrolling with Left Shift still zooms meanwhile, if that hotkey is ticked.")}
    SCROLL_EV, SCROLL_ZOOM = 0.25, 1.05

    def on_scroll_box(self, name, key, on):
        self.app_settings[key] = on
        self.scroll_keys.on[name] = on
        self.write_settings()

    HELD_VIEWS = {"rainbow": FALSE_COLOR, "arri": FALSE_COLOR, "focus": DOF_VIEW}      # (ARRI: only from VR Mode)

    def view_addr(self):
        """The control that held keys overrule just now, or None."""
        return self.HELD_VIEWS[self.held_view].addr if self.held_view else None

    def show_view(self, view):
        """Keys held: Rainbow or Show Focus in game, whatever their controls say; None = back to those."""
        if self.no_views or not self.camera_open():
            view = None
        if view == "focus" and self.rows[DOF_ON.addr].wire() < 0.5:
            self.status("Tab shows the focus only while Depth of Field is on.")
            view = None
        if view == self.held_view:
            return
        changed = [self.view_addr()]
        self.held_view = view
        changed.append(self.view_addr())
        for addr in filter(None, changed):
            self.pending.pop(addr, None)
            self.touched[addr] = time.time()
            self.send_value(addr, self.rows[addr].wire())
        self.update_ire_scale(self.rows[FALSE_COLOR.addr].wire())
        if self.spout_window is not None:       # Pre-Capture leaves these pictures out
            self.spout_window.pre.view_until = time.time() + (3600 if view else self.SIGN_FADE_S)
            self.send_guide()

    def toggle_backdrop(self):
        """The backtick key: like clicking the Backdrop checkbox. Not while you're typing a name here."""
        if not self.camera_open() or isinstance(QtWidgets.QApplication.focusWidget(), QtWidgets.QLineEdit):
            return
        on = self.rows[BACKDROP_ON.addr].wire() < 0.5
        self.set_values({BACKDROP_ON.addr: float(on)})
        self.status("Backdrop on." if on else "Backdrop off.")

    def tab_taken(self):
        """While Tab shows the focus it shouldn't also walk through this app's controls."""
        return self.scroll_keys.on["focus"] and self.camera_open()

    def focusNextPrevChild(self, forward):
        return self.tab_taken() or super().focusNextPrevChild(forward)

    FLY_NORMAL, FLY_SPRINT, FLY_MAX = 3.0, 9.0, 15.0        # VRChat starts with 3 and stops at 15
    FLY_CHECK_S, FLY_TRIES = 10.0, 12       # how long VRChat's speed is checked after each change / corrected at most
    sprinting = False
    fly_seen = None             # what VRChat said last
    fly_want = None             # the speed it should have, while that's checked
    fly_since = fly_sent = float("-inf")        # since when / when it was last sent
    fly_due = False             # it goes out when the camera opens: closed, it takes nothing
    fly_turn, fly_tries, fly_shares = 0, 0, ()
    FLY_DELAY_S = 1.0           # after a sprint (or a change here), VRChat can't change your Fly Speed for this long
    fly_hold = fly_ended = fly_zoomed = float("-inf")   # until then / when a sprint ended / when you last used the wheel
    fly_fast = 0.0              # the last sprint's speed
    fly_ok, fly_echo = True, None       # VRChat has said it has your speed; the way it says it

    def build_fly_speeds(self, chk):
        """The sprint checkbox with its two speeds under it, shown while it's ticked."""
        def box(key, value, tip):
            b = QtWidgets.QDoubleSpinBox()
            b.setRange(0.1, self.FLY_MAX)
            b.setDecimals(1)
            b.setSingleStep(0.1)
            b.setKeyboardTracking(False)
            saved = self.app_settings.get(key)
            b.setValue(float(saved) if isinstance(saved, (int, float)) else value)
            b.setToolTip(tip)
            return b
        self.fly_base = box("fly_speed", self.FLY_NORMAL,
                            "Your normal flying speed: the same as Fly Speed in VRChat's camera menu.\n"
                            "Changes here go to VRChat, changes there show up here (not during a sprint and 1 second after)")
        self.fly_sprint = box("sprint_speed", self.FLY_SPRINT, "The speed while you hold the keys. VRChat's limit is 15")
        self.fly_base.valueChanged.connect(self.on_fly_box)
        self.fly_sprint.valueChanged.connect(lambda v: self.app_settings.update(sprint_speed=v))
        self.fly_now = QtWidgets.QLabel("Current Speed: 15.0")
        self.fly_now.setMinimumWidth(self.fly_now.sizeHint().width())       # the boxes stay where they are
        self.fly_now.setToolTip("VRChat's Fly Speed right now, as VRChat says it")
        self.show_fly_now()
        line = hbox(self.fly_now, QtWidgets.QLabel("Fly Speed"), self.fly_base, QtWidgets.QLabel("Sprint Speed"), self.fly_sprint, spacing=8)
        line.layout().setContentsMargins(16, 0, 0, 0)
        line.layout().addStretch(1)
        line.setVisible(chk.isChecked())
        chk.toggled.connect(line.setVisible)
        both = QtWidgets.QWidget()
        rows = QtWidgets.QVBoxLayout(both)
        rows.setContentsMargins(0, 0, 0, 0)
        rows.addWidget(chk)
        rows.addWidget(line)
        return both

    def on_fly_box(self, value):
        """You set Fly Speed here."""
        self.app_settings["fly_speed"] = value
        if self.camera_open():
            if not self.sprinting:
                self.set_fly(value)
        else:
            self.fly_due = True

    def sprint(self, on):
        """Sets the camera's Fly Speed to the Sprint Speed while the keys are held, then puts yours back."""
        on = on and self.camera_open()
        if on == self.sprinting:
            return
        self.sprinting = on
        yours = self.fly_base.value()
        if on:
            self.fly_fast = max(self.fly_sprint.value(), yours)
            self.set_fly(self.fly_fast)
            self.status(f"Sprinting: Fly Speed {yours:g}, now {self.fly_want:g}.")
        else:
            self.fly_due, self.fly_ended = not self.camera_open(), time.monotonic()
            self.set_fly(yours)
            self.status(f"Fly Speed back to {yours:g}.")

    def set_fly(self, speed):
        """VRChat gets this speed, and gets it again until it says it has it."""
        self.fly_want, self.fly_since, self.fly_tries, self.fly_shares = speed, time.monotonic(), 0, ()
        self.fly_hold, self.fly_ok, self.fly_echo = self.fly_since + self.FLY_DELAY_S, False, None
        self.send_fly(speed)
        QtCore.QTimer.singleShot(600, lambda t=self.fly_since: self.check_fly(t))

    def send_fly(self, speed, aside=0.0):
        """Sometimes VRChat uses the slider position itself as the speed (0.4 for 3.0), it seems when it gets the
        same one again. So each one goes out a hair different (at most 0.05 in speed)."""
        self.fly_turn = (self.fly_turn + 1) % 4
        share = fly_to_share(speed)
        share += (self.fly_turn * 0.0004 + aside) * (1 if share < 0.5 else -1)
        self.fly_sent = time.monotonic()
        self.fly_shares += ((share, 0.03),)
        if aside:                               # nor is the speed it passes through yours
            shares, speeds = zip(*FLY_CURVE)
            self.fly_shares += ((float(np.interp(share, shares, speeds)), 0.2),)
        self.client.send_message(FLY_SPEED, float(share))

    def fly_busy(self):
        """While a change is checked, VRChat is asked more often."""
        return self.sprinting or time.monotonic() - self.fly_sent < self.FLY_CHECK_S

    def fly_slipped(self):
        """VRChat says a speed nobody chose: a position sent just now, or the sprint that's over."""
        now, off = time.monotonic(), abs(self.fly_seen - self.fly_want)
        return (off > 0.1 and now - self.fly_sent < self.FLY_CHECK_S and any(abs(self.fly_seen - v) < near for v, near in self.fly_shares)
                or off > 0.35 and not self.sprinting and now - self.fly_ended < 3.0 and abs(self.fly_seen - self.fly_fast) < 0.35)

    def fly_wrong(self):
        if self.fly_seen is None:
            return False
        return self.fly_slipped() or ((self.sprinting or not self.fly_ok) and abs(self.fly_seen - self.fly_want) > 0.35)

    def check_fly(self, since):
        if since != self.fly_since or not self.camera_open() or time.monotonic() - self.fly_sent > self.FLY_CHECK_S:
            return                              # there's a newer one, or it's been long enough
        self.weigh_fly()
        if since != self.fly_since:
            return
        if self.fly_wrong() and self.fly_tries < self.FLY_TRIES:
            self.fly_tries += 1
            if self.fly_tries % 2:
                self.send_fly(self.fly_want)
            else:                               # that didn't do it: move the slider away first
                self.send_fly(self.fly_want, aside=0.05)
                QtCore.QTimer.singleShot(120, lambda: since == self.fly_since and self.send_fly(self.fly_want))
        QtCore.QTimer.singleShot(400, lambda: self.check_fly(since))

    def show_fly_now(self):
        known = self.fly_seen is not None and self.camera_open()
        # VRChat's menu shows 0.1 at the slider's very end, where it says a little more
        self.fly_now.setText("Current Speed: " + ("–" if not known else "0.1" if self.fly_seen < 0.1999 else f"{self.fly_seen:.1f}"))

    def on_fly_speed(self, value):
        """VRChat says its Fly Speed changed."""
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return
        first, self.fly_seen, yours = self.fly_seen is None, float(value), self.fly_base.value()
        self.show_fly_now()
        if first and self.fly_want is None and self.scroll_keys.on["sprint"] and value > yours + 0.35 and (
                abs(value - self.fly_sprint.value()) < 0.35
                or ("fly_speed" not in self.app_settings and value >= self.FLY_MAX - 0.05)):
            self.set_fly(yours)                 # left over from a sprint that never ended
            self.status(f"Fly Speed was left at {value:.3g} by a sprint: back to {yours:g}.")
        self.weigh_fly()

    def weigh_fly(self):
        """Did you move the slider in VRChat? Then that's your Fly Speed. VRChat reports each change only once, so
        this looks again while a change is checked."""
        if self.sprinting or self.fly_due or self.fly_seen is None or not self.camera_open():
            return
        now, seen, yours = time.monotonic(), self.fly_seen, self.fly_base.value()
        if (not self.fly_ok or now < self.fly_hold) and abs(seen - yours) <= 0.35:
            self.fly_ok, self.fly_echo = True, seen         # it can say it a little differently: still yours
        if abs(seen - yours) < 0.05 or (self.fly_echo is not None and abs(seen - self.fly_echo) < 0.01):
            return
        if now - self.fly_zoomed < 1.5:                     # VRChat gets the wheel too; it was meant for the zoom
            self.set_fly(yours)
        elif now >= self.fly_hold and not (self.fly_want is not None and self.fly_slipped()) and (
                self.fly_ok or now - self.fly_sent >= self.FLY_CHECK_S):
            speed = 0.1 if seen < 0.1999 else round(seen, 1)
            with QtCore.QSignalBlocker(self.fly_base):
                self.fly_base.setValue(speed)
            self.app_settings["fly_speed"] = speed
            self.fly_want, self.fly_ok, self.fly_echo, self.fly_shares = speed, True, seen, ()

    def on_scroll(self, name, notches):
        if not self.camera_open():                  # VRChat only takes these while the camera is up
            return
        self.fly_zoomed = time.monotonic()
        if name == "exposure":
            box = self.rows[EXPOSURE.addr].box
            box.setValue(box.value() + self.SCROLL_EV * notches)
        else:
            box = self.rows[ZOOM.addr].box          # wheel up raises the number
            box.setValue(box.value() * self.SCROLL_ZOOM ** notches)

    def expose_by(self, spec, ev):
        """Moves Exposure or AE Compensation by so many EV, however few."""
        row = self.rows[spec.addr]
        now = row.box.value()
        if self.ev_exact is None or self.ev_exact[0] != spec.addr or abs(self.ev_exact[1] - now) > 0.06:
            self.ev_exact = (spec.addr, now)
        self.ev_exact = (spec.addr, clamp(self.ev_exact[1] + ev, spec.dmin, spec.dmax))
        self.fly_zoomed = time.monotonic()
        row.set_display(self.ev_exact[1])
        if abs(row.box.value() - now) > 1e-6:
            self.on_user_change(spec.addr, row.wire(), False)

    def zoom_by(self, amount):
        """Zooms in (+) or out (-) by a natural logarithm, however small."""
        row = self.rows[ZOOM.addr]
        now = row.box.value()
        if self.zoom_exact is None or abs(self.zoom_exact - now) > 0.06:
            self.zoom_exact = now
        self.zoom_exact = clamp(self.zoom_exact * math.exp(amount), ZOOM.dmin, ZOOM.dmax)
        self.fly_zoomed = time.monotonic()
        row.set_display(self.zoom_exact)
        if abs(row.box.value() - now) > 1e-6:
            self.on_user_change(ZOOM.addr, row.wire(), False)

    def camera_open(self):
        """Is the VRChat camera open (so it takes Exposure changes)? False if VRChat said it
        closed, or if no camera message has arrived at all."""
        if self.camera_mode is not None:
            return self.camera_mode != 0
        return self.camera_heard

    def hold_exposure(self):
        """The camera Exposure as you have it; VRChat's echoes are ignored until restored."""
        self.touched[EXPOSURE.addr] = time.time() + 3600
        return float(self.rows[EXPOSURE.addr].wire())

    def send_exposure(self, ev):
        self.client.send_message(EXPOSURE.addr, float(clamp(ev, EXPOSURE.dmin, EXPOSURE.dmax)))

    def restore_exposure(self, ev):
        self.client.send_message(EXPOSURE.addr, float(ev))
        self.touched[EXPOSURE.addr] = time.time()

    def current_wb(self):
        """(kelvin, tint -1..1) as the sliders have them now."""
        return (dial_to_kelvin(self.rows[WB_TEMP.addr].wire()),
                (self.rows[WB_TINT.addr].wire() * 2.0 - 1.0) * TINT_MAX)

    def reading_light(self):
        """Is Auto WB at Head or at Focus reading the light right now?"""
        return self.gray_card.on or self.focus_light.on

    def wb_text(self):
        """The white balance as the sliders have it now, in words."""
        kelvin, tint = self.current_wb()
        text = f"{kelvin:.0f} K, Tint {tint * 100:+.0f}"
        extra = [(n, s.from_norm(self.rows[s.addr].wire())) for n, s in (("red", WB_EXTRA_R), ("blue", WB_EXTRA_B))]
        if any(abs(v) >= 0.05 for _n, v in extra):
            text += ", extra " + " and ".join(f"{n} {v:+.1f}" for n, v in extra) + " EV"
        return text

    def open_wb_extra(self):
        """Extra red or blue in use (from the gray card, the game or a preset): show it."""
        chk = self.show_boxes[WB_SHOW.key][1]
        if not chk.isChecked() and any(abs(self.rows[s.addr].wire() - 0.5) > 0.002 for s in WB_SHOW.hides):
            chk.setChecked(True)

    def apply_wb(self, kelvin, tint, extra=(0.0, 0.0)):
        for spec, value in ((WB_TEMP, float(kelvin)), (WB_TINT, float(tint) * 100.0),
                            (WB_EXTRA_R, extra[0]), (WB_EXTRA_B, extra[1])):
            row = self.rows[spec.addr]
            row.set_display(value)
            self.on_user_change(spec.addr, row.wire(), True)

    def set_white_balance(self, kelvin):
        self.apply_wb(kelvin, 0.0)

    # ---------------------------------------------------------------- sending
    def on_user_change(self, addr, wire, final):
        if addr == DOF_AF.addr and wire < 0.5:
            self.keep_af_focus()                 # before the AF change, so focus doesn't jump
        self.touched[addr] = time.time()
        self.pending[addr] = float(wire)
        if addr == EXPOSURE.addr:
            self.push_exposure_match(float(wire), queue_only=True)
        if final:
            self.flush()
        elif not self.flush_timer.isActive():
            self.flush_timer.start()

    def flush(self):
        self.flush_timer.stop()
        for addr, wire in self.pending.items():
            self.send_value(addr, wire)
        self.pending.clear()

    def push_exposure_match(self, exposure=None, queue_only=False):
        """Tell LensFX metering the camera's Exposure: VRChat applies it after LensFX, so false
        color and zebras need it to read what the camera records."""
        if self.world_fix.phase:
            return                              # a calibration has it; it's put back after that
        self.world_fix.on_exposure()
        if exposure is None:
            exposure = self.rows[EXPOSURE.addr].wire()
        self.pending[CAM_EXPOSURE_ADDR] = exposure_to_match_wire(exposure)
        if queue_only:
            if not self.flush_timer.isActive():
                self.flush_timer.start()
        else:
            self.flush()

    # ---------------------------------------------------------------- receiving
    def start_listener(self):
        def handle(addr, *args):
            # single values as-is; multi-value messages (/usercamera/Pose) as a tuple
            self.bridge.message.emit(addr, args[0] if len(args) == 1 else (tuple(args) if args else None))
            # return nothing: newer python-osc sends a handler's return value back as a reply

        disp = Dispatcher()
        disp.set_default_handler(handle)
        if self.app_settings.get("osc_port_9001", False):
            # Old way, opt-in: VRChat's port 9001, shared with Orbit Spotlight Companion only
            self.server = SharedOscListener(disp, VRC_IP, LISTEN_PORT, name=APP_NAME)
            if not self.server.start():
                self.status("Couldn't open a port to hear VRChat, so live follow is off. Sending still works.")
                return
            self.listening = True
            shared = " Sharing it with another app." if self.server.role == "guest" else ""
            self.status("Ready, listening on port 9001 (this blocks face-tracking apps; untick "
                        "'Use port 9001' to stop)." + shared)
            return
        # Default: own port announced with OSCQuery, so VRChat's port 9001 stays free
        # VRChat only sends an OSCQuery app the exact addresses it lists (a "/usercamera"
        # folder isn't enough), so every camera address the app reacts to is named here
        cam = ([a for a in self.rows if a.startswith(CAM)]
               + [POSE_ADDR, AUTO_LEVEL_PITCH, AUTO_LEVEL_ROLL, CAMERA_MODE, FLY_SPEED])
        wants = ["/avatar", "/avatar/change", "/avatar/parameters", "/usercamera"] + sorted(set(cam))
        self.server = OscQueryListener(disp, APP_NAME, wants)
        if not self.server.start():
            self.status("Can't hear VRChat: %s. Sending still works." % self.server.error)
            return
        self.listening = True
        self.status("Ready. Changes here go to VRChat; changes in game show up here. "
                    "Listening via OSCQuery, so face tracking and other OSC apps are unaffected.")
        QtCore.QTimer.singleShot(6000, self.check_oscquery)

    def check_oscquery(self):
        srv = getattr(self, "server", None)
        if isinstance(srv, OscQueryListener) and srv.error:
            self.status("Can't announce this app to VRChat: %s. Sending still works." % srv.error)

    def stop_listener(self):
        srv = getattr(self, "server", None)
        if srv is not None:
            srv.stop()
        self.server = None
        self.listening = False

    def on_port9001_toggled(self, on):
        self.app_settings["osc_port_9001"] = bool(on)
        self.write_settings()
        self.stop_listener()
        self.start_listener()

    def apply_incoming(self, addr, value):
        if addr == AE_LOCK_ADDR and isinstance(value, (int, float, bool)):
            self.show_ae_lock(float(value) > 0.5)      # toggled in game (or reset)
            return True
        row = self.rows.get(addr)
        if row is None or not isinstance(value, (int, float, bool)):
            return False
        if addr == EXPOSURE.addr and self.world_fix.steering():
            return True   # the calibration's own steps
        if addr in LENS_ADDRS and self.lens_gated():
            return True   # the avatar has zeros until Left Alt is held; the sliders keep yours
        if addr == POP_OVER_BARS.addr and self.pop_out_held():
            return True   # off only while the key is down; the checkbox keeps yours
        if addr == self.view_addr():
            return True   # that's the held keys, not your setting
        if addr in self.pending or time.time() - self.touched.get(addr, 0) < USER_HOLD_S:
            return True   # you're moving it right now; don't fight you with echoes
        row.set_wire(float(value))
        return True

    def on_osc(self, addr, value):
        if addr == "@status":                 # a note from a helper thread
            self.status(str(value))
            return
        if addr == "@scroll":
            self.on_scroll(*value)
            return
        if addr.startswith("@grip"):
            if self.vr is not None:
                {"@grip_moved": self.vr.grip_moved, "@grip_installed": self.vr.grip_installed,
                 "@grip_words": lambda _v: self.vr.look()}[addr](value)
            return
        if addr == "@tick":
            self.toggle_backdrop()
            return
        if addr == "@flip":
            if self.camera_open() and not self.no_views:        # not during a photo or a measurement
                self.flip_af(flash=False)
                self.status("AF position flipped.")
            return
        if addr == "@sprint":
            self.sprint(value)
            return
        if addr == "@view":
            self.show_view(value)
            return
        if addr == "@photo_size":
            self.guide_photo = value
            self.send_guide()
            return
        if addr == "@hdr_size":               # the photo size changed: LensFX is told the new one
            self.send_hdr()
            return
        if addr.startswith(CAM):
            self.camera_heard = True          # VRChat only sends camera values while it's open
        if addr == POSE_ADDR:
            self.on_pose(value)
            self.last_rx = time.time()
            return
        if addr in (AUTO_LEVEL_PITCH, AUTO_LEVEL_ROLL):
            self.on_auto_level(addr, value)
            return
        if addr == FLY_SPEED:
            self.on_fly_speed(value)
            return
        if addr == CAMERA_MODE:
            self.on_camera_mode(value)
            self.last_rx = time.time()
            return
        if addr == "/avatar/change":
            self.status("Avatar changed - syncing…" if HAVE_ZEROCONF else "Avatar changed.")
            self.gray_card.forget()
            self.focus_light.forget()
            self.hide_me.off()
            self.world_fix.stop_chart()
            self.world_fix.show_chart(False)
            if HAVE_ZEROCONF:
                QtCore.QTimer.singleShot(1500, self.sync_from_vrchat)
            return
        af_was_on = addr == DOF_AF.addr and DOF_AF.addr in self.rows and self.rows[DOF_AF.addr].wire() > 0.5
        if self.apply_incoming(addr, value):
            self.last_rx = time.time()
            if af_was_on and self.rows[DOF_AF.addr].wire() < 0.5:
                self.keep_af_focus()             # Autofocus turned off in game: keep its focus
                self.flush()
            if addr == EXPOSURE.addr and isinstance(value, (int, float)) and not self.world_fix.steering():
                self.push_exposure_match(float(value), queue_only=True)   # changed in game

    def on_af_readout(self, t01):
        """The Spout stream says where autofocus is focused (0..1, Focus Distance's own dial).
        While Autofocus is on, show it on the Focus Distance slider (not sent: the shader uses
        autofocus), so turning Autofocus off can keep that focus."""
        self.af_readout = float(t01)
        self.af_readout_time = time.time()
        self.update_mask_note()
        af_row = self.rows.get(DOF_AF.addr)
        focus_row = self.rows.get(DOF_FOCUS.addr)
        if af_row is None or focus_row is None or af_row.wire() < 0.5:
            return
        if DOF_FOCUS.addr in self.pending or time.time() - self.touched.get(DOF_FOCUS.addr, 0) < USER_HOLD_S:
            return
        focus_row.set_wire(self.af_readout)

    def keep_af_focus(self):
        """Autofocus is being turned off: make the manual Focus Distance what autofocus last found
        (when the Spout stream told us recently), queued to send with the change."""
        if time.time() - getattr(self, "af_readout_time", 0.0) > 3.0:
            return
        focus_row = self.rows.get(DOF_FOCUS.addr)
        if focus_row is None:
            return
        focus_row.set_wire(self.af_readout)
        self.pending[DOF_FOCUS.addr] = float(self.af_readout)
        self.touched[DOF_FOCUS.addr] = time.time()

    def match_camera_tilt(self):
        """Vertical Shift = the camera's up/down tilt from its last reported pose (Unity's
        Euler x is positive looking down)."""
        if not self.last_pose:
            self.status("No camera pose heard yet. Open the VRChat camera (and move it once), then try again.")
            return
        ex = (self.last_pose[3] + 180.0) % 360.0 - 180.0
        up = clamp(-ex, SHIFT_V.dmin, SHIFT_V.dmax)
        self.set_values({SHIFT_V.addr: SHIFT_V.to_wire(up)})
        self.status(f"Vertical Shift set to {up:.1f}° (camera tilted {'up' if up >= 0 else 'down'}).")

    # ---------------------------------------------------------------- auto exposure readout
    def on_ae_lock(self, on):
        self.client.send_message(AE_LOCK_ADDR, 1.0 if on else 0.0)
        self.ae_tick()

    def show_ae_lock(self, on):
        box = getattr(self, "ae_lock", None)
        if box is not None and box.isChecked() != on:
            box.blockSignals(True)
            box.setChecked(on)
            box.blockSignals(False)
        self.ae_tick()

    def on_ae_readout(self, ev, ingame=False):
        self.ae_target = float(ev)
        self.ae_target_time = time.time()
        self.ae_ingame = bool(ingame)                 # the avatar smoothed (or held) it itself

    def ae_tick(self):
        """10 times a second: shows what the avatar's auto exposure is doing, from the Spout
        stream's readout. Display only: smoothing and AE Lock run in game."""
        now = time.time()
        on_row = self.rows.get(AE_ON.addr)
        if on_row is None or on_row.wire() < 0.5:
            self.set_ae_status("")
            return
        fresh = self.ae_target is not None and now - self.ae_target_time < 2.0
        if self.spout_window is None:
            self.set_ae_status("Open the Spout Monitor to see the exposure the avatar is using.")
            return
        if not fresh:
            self.set_ae_status("No exposure reading in the Spout stream (camera in Stream mode? avatar "
                               "installed with the latest package?).")
            return
        th = getattr(self.spout_window, "thread", None)
        d = getattr(th, "diag", None)
        v = d[0] if d is not None and now - d[1] < 2.0 else 0
        if v & 64:
            state = "locked"
        elif v & 1:
            state = ("following big changes" if v & 32 else "anchored") + " while a mirror is in the shot"
        elif self.ae_ingame:
            state = "adjusting" if v & 32 else "steady"
        else:
            state = "not smoothed this frame " + self.ae_diag_text()
        self.set_ae_status(f"In game: {self.ae_target:+.2f} EV, {state}.")

    def ae_diag_text(self):
        """Why the avatar's in-game smoothing isn't working, from the readout's diagnosis record."""
        th = getattr(self.spout_window, "thread", None) if self.spout_window is not None else None
        d = getattr(th, "diag", None)
        if d is None or time.time() - d[1] > 2.0:
            return "[No smoothing diagnosis in the stream: avatar on an older package?]"
        hist = list(getattr(th, "prev_ok_hist", None) or ())
        return "[" + "; ".join(ae_diag_parts(d[0], hist)) + "]"

    def update_mask_rows(self):
        """The Background Mask's section: its own rows only while it's on, the Backdrop's while
        that is on, and the distance rows (they share the split) while either is. Highlight
        Recovery's rows need that switch too. Follow Autofocus swaps Background Distance for
        Distance Behind Subject."""
        where = getattr(self, "row_where", {})
        m_row, h_row = self.rows.get(POP_DEPTH.addr), self.rows.get(HI_REC.addr)
        if m_row is None or h_row is None:
            return
        on, f_row, b_row = m_row.wire() > 0.5, self.rows.get(POP_FOLLOW.addr), self.rows.get(BACKDROP_ON.addr)
        if "Background Mask" in getattr(self, "group_size", {}):
            follow, back = f_row.wire() > 0.5, b_row.wire() > 0.5
            split = on or back
            own = {POP_DEPTH.addr: True, BACKDROP_ON.addr: True, BACKDROP_IMG.addr: back, BACKDROP_BLUR.addr: back,
                   POP_FOLLOW.addr: split, POP_DIST.addr: split and not follow, POP_BEHIND.addr: split and follow,
                   "pop_note": split and follow}
            g = where[POP_DEPTH.addr][0]
            shown = {where[k][1]: v for k, v in own.items()}
            for r in range(self.group_size["Background Mask"]):
                if r != where["backdrop_note"][1]:
                    # (the last row is the Reset button: it covers the shared rows too)
                    grid_rows_visible(g, {r}, shown.get(r, split if r == self.group_size["Background Mask"] - 1 else on))
            self.update_mask_note()
            self.update_backdrop_note()
        show = on and h_row.wire() > 0.5
        for spec in CITY_ROWS:
            if spec.addr in where:
                g, r = where[spec.addr]
                grid_rows_visible(g, {r}, show)
        # Shared Rays only while Reflections and Stochastic are both on
        s_row, st_row = self.rows.get(SSR_ON.addr), self.rows.get(SSR_STOCH.addr)
        if s_row is not None and st_row is not None and SSR_SHARE.addr in where:
            g, r = where[SSR_SHARE.addr]
            grid_rows_visible(g, {r}, s_row.wire() > 0.5 and st_row.wire() > 0.5)

    def mask_follows(self):
        """Something uses the distance split, and it follows the focus."""
        return (max(self.rows[POP_DEPTH.addr].wire(), self.rows[BACKDROP_ON.addr].wire()) > 0.5
                and self.rows[POP_FOLLOW.addr].wire() > 0.5)

    backdrops = None        # {number: name} of the pictures on this avatar, None = not known yet
    backdrop_old = False    # connected, but its LensFX is from before the Backdrop
    fronts = frozenset()    # the numbers of the pictures with a foreground

    def front_on(self):
        """The Backdrop shows a picture with a foreground: the shader keeps Pop-Out Over Bars off
        and the aspect ratio at 16:9."""
        if not self.fronts or self.rows[BACKDROP_ON.addr].wire() < 0.5:
            return False
        k = round(self.rows[BACKDROP_IMG.addr].wire() * (BACKDROP_MAX - 1))
        return min(k, max(self.backdrops or (0,))) in self.fronts

    def update_front(self):
        row = self.rows.get(POP_OVER_BARS.addr)
        if row is not None and BACKDROP_IMG.addr in self.rows:
            on = self.front_on()
            row.hold("Off: this backdrop has a foreground" if on else "")
            self.rows[ASPECT_ADDR].hold("16:9: this backdrop has a foreground" if on else "")

    def on_backdrops(self, values):
        """What the avatar's parameters say about its pictures."""
        self.backdrop_old = BACKDROP_ON.addr not in values
        names = self.backdrops = backdrop_names(values)
        self.fronts = backdrop_fronts(values)
        n = max(names, default=0) + 1
        self.rows[BACKDROP_IMG.addr].set_options(
            [(names.get(i, f"Picture {i + 1}"), i / (BACKDROP_MAX - 1.0)) for i in range(n)])
        self.update_front()
        self.update_backdrop_note()

    def update_backdrop_note(self):
        """Why the Backdrop doesn't show, if it can't."""
        if "backdrop_note" not in getattr(self, "row_where", {}):
            return
        d = getattr(getattr(self.spout_window, "thread", None), "diag", None)
        text = ""
        if self.backdrops is None:
            text = "The names of your pictures show up once VRChat is connected."
        elif self.backdrop_old:
            text = "This avatar's LensFX has no Backdrop yet: import the new package, run Install and upload."
        elif not self.backdrops:
            text = ("No pictures on this avatar yet. Put some in Assets/LensFX Backdrops in Unity, run Install "
                    "again and upload.")
        elif d is not None and d[0] & 128 and time.time() - d[1] < 2.0:
            text = "The camera gets no depth in this world, so the Backdrop can't show here."
        if self.backdrop_note.text() != text:
            self.backdrop_note.setText(text)
        self.rows[BACKDROP_IMG.addr].combo.setEnabled(bool(self.backdrops))
        show = bool(text) and self.rows[BACKDROP_ON.addr].wire() > 0.5
        if self.backdrop_note.isVisibleTo(self.backdrop_note.parentWidget()) != show:
            self.backdrop_note.setVisible(show)

    def update_mask_note(self):
        """Follow Autofocus: where the subject is and where the background starts."""
        if not self.mask_follows():
            return
        af = self.rows.get(DOF_AF.addr)
        if af is None:
            return                                  # the window is still being built
        if af.wire() < 0.5:
            at, what = DOF_FOCUS.from_wire(self.rows[DOF_FOCUS.addr].wire()), "Focus Distance is"
        elif time.time() - getattr(self, "af_readout_time", 0.0) < 3.0:
            at, what = DOF_FOCUS.from_wire(self.af_readout), "Subject at"
        else:
            self.pop_note.setText("Open the Spout Monitor to see the distances here.")
            return
        start = at + POP_BEHIND.from_wire(self.rows[POP_BEHIND.addr].wire())
        self.pop_note.setText("The focus is 100 m away or more, so nearly nothing is background." if at > 99.5 else
                              f"{what} {at:.2f} m, background starts at {start:.2f} m.")

    def update_dof_rows(self):
        """Depth of Field off: only its checkbox shows, and the autofocus controls while the
        Background Mask follows the focus. On: the rows of Use Area Autofocus, Explosive Bokeh and
        Tilt-Shift still wait for their own checkboxes."""
        on, follow = self.rows[DOF_ON.addr].wire() > 0.5, self.mask_follows()
        manual = self.rows[DOF_AF.addr].wire() < 0.5
        self.rows[DOF_VIEW.addr].check.setVisible(on)           # Show Focus is a part of the blur
        self.focus_hud.setVisible(on)
        if not on:
            for d, show in ((DOF_AF, follow), (DOF_AF_AREA, follow), (DOF_FOCUS, follow and manual)):
                g, r = self.row_where[d.addr]
                grid_rows_visible(g, {r}, show)
        for master in (DOF_AF_AREA, DOF_EXPLODE, TILT_SHIFT):
            show = (on or (follow and master is DOF_AF_AREA)) and self.rows[master.addr].wire() > 0.5
            for d in COLLAPSE[master]:
                g, r = self.row_where[d if isinstance(d, str) else d.addr]
                grid_rows_visible(g, {r}, show)
        for d in HIDDEN_ROWS:
            g, r = self.row_where[d.addr]
            grid_rows_visible(g, {r}, False)
        if not (on or follow) and self.af_pick.isChecked():
            self.af_pick.setChecked(False)

    def update_ae_rows(self):
        """Depth Matrix's rows only while it's the metering mode, Highlight Limit only while it
        isn't (all of them hidden with Auto Exposure off)."""
        where = getattr(self, "row_where", {})
        on_row, m_row = self.rows.get(AE_ON.addr), self.rows.get(AE_METER.addr)
        if on_row is None or m_row is None:
            return
        on = on_row.wire() > 0.5
        dm = m_row.wire() > 0.9
        for spec in AE_MATRIX_ROWS:
            if spec.addr in where:
                g, r = where[spec.addr]
                grid_rows_visible(g, {r}, on and dm)
        if AE_CLIP.addr in where:
            g, r = where[AE_CLIP.addr]
            grid_rows_visible(g, {r}, on and not dm)

    def set_ae_status(self, text):
        lab = getattr(self, "ae_status", None)
        if lab is not None and lab.text() != text:
            lab.setText(text)

    def recenter_af(self):
        self.set_values({DOF_AFX.addr: DOF_AFX.to_wire(50.0), DOF_AFY.addr: DOF_AFY.to_wire(50.0)})

    def flip_af(self, flash=True):
        """Mirrors the AF point left to right, as you see the picture: with the monitor turned a
        quarter, that's up and down in the camera's own picture."""
        turned = self.spout_window is not None and self.spout_window.thread.rotation % 180 == 90
        addr = (DOF_AFY if turned else DOF_AFX).addr
        self.set_values({addr: 1.0 - self.rows[addr].wire()})
        if flash:
            self.flash_focus()

    def side_on(self):
        return self.rows[SIDE_ON.addr].wire() > 0.5 and not self.bypass_btn.isChecked()

    def side_point(self, u, v):
        """Before / After: a place in the frame (0..1 across / down) -> that place in the whole
        picture. The halves are the photo's left and right, so they turn with the camera in
        quarter turns (the shader's SideInit)."""
        if not self.side_on():
            return u, v
        x, y = 0.0, 1.0                                     # the world's up, in the picture
        if self.last_pose:
            pitch, roll = math.radians(self.last_pose[3]), math.radians(self.last_pose[5])
            x, y = math.cos(pitch) * math.sin(roll), math.cos(pitch) * math.cos(roll)
        move = lambda t: t + 0.25 if t < 0.5 else t - 0.25
        if abs(x) > abs(y) and abs(x) > 0.35:
            return u, (move(v) if x > 0 else 1.0 - move(1.0 - v))
        return (1.0 - move(1.0 - u) if y < -0.35 else move(u)), v

    def set_af_point(self, x01, y01):
        """Spout Monitor's Pick AF Point: aim autofocus there (and turn Autofocus on)."""
        self.set_values({DOF_AFX.addr: DOF_AFX.to_wire(100.0 * clamp(x01, 0.0, 1.0)),
                         DOF_AFY.addr: DOF_AFY.to_wire(100.0 * clamp(y01, 0.0, 1.0)),
                         DOF_AF.addr: 1.0})

    def set_values(self, wires):
        """Show these wire values here and send them to VRChat."""
        for addr, w in wires.items():
            row = self.rows.get(addr)
            if row is not None:
                row.set_wire(w)
            self.pending[addr] = float(w)
            self.touched[addr] = time.time()
        self.flush()

    def on_pose(self, value):
        if isinstance(value, (list, tuple)) and len(value) == 6:
            panel = self.spout_window.pose_panel if self.spout_window is not None else None
            if panel is not None and panel.is_editing():
                return                       # the panel's own pose is newer
            self.last_pose = [float(v) for v in value]
            if panel is not None:
                panel.incoming_pose(self.last_pose)
            if self.vr is not None and self.vr.level_on():
                self.vr.update()

    def give_back_camera(self):
        """Lock On (Builds 142-147) switched some of VRChat's own camera settings off while it ran. If it never got
        to put them back, that happens once, the next time the camera opens."""
        back = self.app_settings.get("lock_back")
        if not isinstance(back, dict) or not back:
            self.app_settings.pop("lock_back", None)
            return

        def send(last):
            if not self.camera_open() or self.app_settings.get("lock_back") is not back:
                return                                  # closed again already: next time
            for addr, value in back.items():
                if addr.endswith("SmoothingStrength") and value > 1.0:
                    value = (value - 0.1) / 9.9         # it's sent as how far along its slider that is
                self.client.send_message(addr, value)
            if last:
                self.app_settings.pop("lock_back")
                self.write_settings()
        for delay in self.PRINT_RETRY_MS:               # VRChat can ignore what comes while it's opening
            QtCore.QTimer.singleShot(delay, lambda last=delay == self.PRINT_RETRY_MS[-1]: send(last))

    def on_camera_mode(self, value):
        """/usercamera/Mode: 0 = closed. When the camera goes from closed (or not seen yet) to
        open, switch it to Print if the monitor's "Open camera as Print" box is ticked, or in VR Mode
        if its own "Open as Print" is on."""
        try:
            mode = int(round(float(value)))
        except (TypeError, ValueError):
            return
        was = self.camera_mode
        self.camera_mode = mode
        opened = was in (None, 0)
        if mode == 0 or opened:
            self.world_fix.on_camera(mode != 0)
        if mode == 0:
            self.show_view(None)
            self.sprint(False)
        if opened and mode != 0:
            self.give_back_camera()
        if mode != 0 and opened and self.fly_due:
            self.fly_due, self.fly_ok, self.fly_hold = False, False, time.monotonic() + self.FLY_DELAY_S
            for delay in self.PRINT_RETRY_MS:           # VRChat can ignore what comes while it's opening
                QtCore.QTimer.singleShot(delay, lambda: self.sprinting or self.set_fly(self.fly_base.value()))
        self.show_fly_now()
        self.weigh_fly()
        if mode != was:                 # another kind of photo, or you changed VRChat's settings meanwhile
            self.send_guide()
            self.find_photo_size()
        if mode != 0 and opened:
            self.show_hud_reminder()
        if (mode != 0 and mode != MODE_PRINT and opened
                and self.wants_print()):
            self.print_gen += 1
            gen = self.print_gen
            t0 = time.time()
            # VRChat can ignore a mode change sent while the camera is still opening: send it
            # after a short wait, then again until the camera says it's in Print
            for delay in self.PRINT_RETRY_MS:
                QtCore.QTimer.singleShot(delay, lambda g=gen, t=t0: self.push_print(g, t))

    PRINT_RETRY_MS = (250, 900, 1800)
    SIGN_MS = 1000          # how long the reminders show when the camera opens
    SIGN_FADE_S = 0.4       # after that, until the stream's pictures are surely without it

    def hud_reminder_value(self):
        """What the camera preview should remind of, as LensFX takes it (0 = nothing)."""
        mon, hdr = self.spout_window, self.hdr_watcher
        pre_code = hdr_code = 0
        if mon is not None and mon.pre.on and mon.pre_hud.isChecked():
            pre_code = reminder_size(*mon.thread.stream_size)
        if self.hdr_box.isChecked() and self.hdr_hud.isChecked():
            hdr_code = reminder_size(hdr.size[0] // 2, hdr.size[1] // 2) if hdr.known else 7
        return (pre_code + 8 * hdr_code) / 64.0

    def show_hud_reminder(self):
        """The camera opened: its preview says for a second that Pre-Capture / HDR Photo is on, and
        flashes Show Focus."""
        self.sign_value = self.hud_reminder_value()
        wire = lambda spec: self.rows[spec.addr].wire() > 0.5
        self.focus_flash = (self.focus_hud.isChecked() and wire(DOF_ON) and wire(DOF_AF) and not wire(DOF_VIEW))
        if not (self.sign_value or self.focus_flash):
            return
        if self.spout_window is not None:
            self.spout_window.pre.quiet_until = time.time() + self.SIGN_MS / 1000 + self.SIGN_FADE_S
        if self.sign_value:
            self.client.send_message(PRECAP_SIGN_ADDR, self.sign_value)
        if self.focus_flash:
            self.touched[DOF_VIEW.addr] = time.time() + self.SIGN_MS / 1000     # its echo isn't you ticking Show Focus
            self.client.send_message(DOF_VIEW.addr, 1.0)
        self.sign_timer.start(self.SIGN_MS)
        QtCore.QTimer.singleShot(400, self.update_hud_reminder)

    def flash_focus(self, ms=SIGN_MS):
        """Show Focus for a moment. Only with Depth of Field and Autofocus on; not if it shows anyway."""
        wire = lambda spec: self.rows[spec.addr].wire() > 0.5
        if (not (wire(DOF_ON) and wire(DOF_AF)) or wire(DOF_VIEW) or self.no_views
                or self.view_addr() == DOF_VIEW.addr):
            return
        if not self.sign_timer.isActive():
            self.sign_value = 0.0               # no other reminder is showing
        else:
            ms = max(ms, self.sign_timer.remainingTime())       # don't cut that one short
        self.focus_flash = True
        if self.spout_window is not None:       # Pre-Capture leaves these pictures out
            self.spout_window.pre.quiet_until = time.time() + ms / 1000 + self.SIGN_FADE_S
        self.touched[DOF_VIEW.addr] = time.time() + ms / 1000     # its echo isn't you ticking Show Focus
        self.client.send_message(DOF_VIEW.addr, 1.0)
        self.sign_timer.start(ms)

    def clear_hud_reminder(self):
        if self.sign_value:
            self.client.send_message(PRECAP_SIGN_ADDR, 0.0)
        if self.focus_flash:
            self.focus_flash = False
            self.end_focus_flash()
            QtCore.QTimer.singleShot(400, self.end_focus_flash)     # OSC messages can get lost: once more

    def end_focus_flash(self):
        """Show Focus as its checkbox has it (unless it flashes again by now)."""
        if not self.focus_flash:
            self.touched[DOF_VIEW.addr] = time.time()
            self.send_value(DOF_VIEW.addr, self.rows[DOF_VIEW.addr].wire())

    def update_hud_reminder(self):
        """The stream's first picture may arrive while it shows, and with it the size."""
        value = self.hud_reminder_value()
        if self.sign_timer.isActive() and value and value != self.sign_value:
            self.sign_value = value
            self.client.send_message(PRECAP_SIGN_ADDR, value)

    def on_hdr_photo(self, on):
        if on:
            size = last_photo_size()
            if size:
                self.hdr_watcher.size, self.hdr_watcher.known = size, True
        self.send_hdr()
        self.hdr_watcher.set_on(on)
        self.status("HDR Photo on: each VRChat photo gets a DNG beside it." if on
                    else "HDR Photo off: photos are ordinary again.")
        if on and not self.hdr_stream_note():
            QtCore.QTimer.singleShot(700, self.check_hdr_switch)

    def send_hdr(self):
        self.client.send_message(HDR_ADDR, hdr_wire(self.hdr_watcher.size) if self.hdr_box.isChecked() else 0.0)

    def hdr_stream_note(self):
        """Says so if the Spout stream is as large as the photos: LensFX can't tell them apart."""
        w, h = self.spout_window.thread.stream_size if self.spout_window is not None else (0, 0)
        if max(w, h) < max(self.hdr_watcher.size) - 8:
            return False
        self.status(f"HDR Photo: your stream ({w}×{h}) is as large as your photos, so its picture gets scrambled too. "
                    "Use a larger photo size or a smaller stream.")
        return True

    def check_hdr_switch(self):
        """Ticked: does the avatar really have it, and is it on now?"""
        def work():
            state = hdr_avatar_state()
            if state == "missing" and self.hdr_watcher.on:
                self.bridge.message.emit("@status", "HDR Photo won't work: " + HDR_MISSING + ".")
            elif state is True and self.hdr_watcher.on:
                self.bridge.message.emit("@status", "HDR Photo is on, and the avatar confirms it. Take a photo in VRChat.")

        if self.hdr_box.isChecked():
            threading.Thread(target=work, daemon=True).start()

    def end_hud_reminder(self):
        """Takes the sign away. True if it was showing."""
        showing = self.sign_timer.isActive()
        self.sign_timer.stop()
        if showing:
            self.clear_hud_reminder()
            if self.spout_window is not None:
                self.spout_window.pre.quiet_until = time.time() + self.SIGN_FADE_S
        return showing

    def on_sign_timeout(self):
        self.clear_hud_reminder()

    def update_mode_watch(self):
        self.mode_watch_on = bool(
            self.listening and isinstance(getattr(self, "server", None), OscQueryListener))

    def wants_print(self):
        return self.vr.open_print() if self.vr is not None else bool(self.app_settings.get("open_as_print", False))

    def push_print(self, gen, t0):
        if gen != self.print_gen or self.camera_mode in (0, MODE_PRINT) or not self.wants_print():
            return                          # a newer opening, closed, already in Print, or switched off meanwhile
        self.client.send_message(CAMERA_MODE, int(MODE_PRINT))
        self.status("Camera opened - switching it to Print.")

    def on_auto_level(self, addr, value):
        self.last_auto_level[addr] = bool(value)
        if self.spout_window is not None:
            self.spout_window.pose_panel.incoming_toggle(addr, value)

    def update_live_dot(self):
        if not self.listening:
            color, text = "#c0392b", "live follow off"
        elif self.last_rx is None:
            color, text = "#d4a017", "waiting for VRChat"
        elif time.time() - self.last_rx < 30:
            color, text = "#27ae60", "live"
        else:
            color, text = "#27ae60", "connected (idle)"
        self.dot.setStyleSheet(f"color: {color}; font-size: 16px;")
        self.dot_text.setText(text)
        if self.listening:
            self.dot_text.setToolTip(self.server.describe())

    # ---------------------------------------------------------------- OSCQuery sync
    SYNC_RETRY_MS = 15000       # VRChat not found yet (not started, say): look again this often

    def sync_from_vrchat(self, again=False):
        """Read every value from VRChat: when the app starts (looking again until VRChat is
        found) and when the avatar changes."""
        if not HAVE_ZEROCONF or (again and self.sync_found):
            return
        if not again:
            self.status("Looking for VRChat…")

        def work():
            try:
                svc = find_vrchat_oscquery()
                if not svc:
                    self.bridge.synced.emit({}, "VRChat not found (is it running with OSC enabled?).")
                    return
                values = read_oscquery_values(*svc)
                self.bridge.synced.emit(values, "")
            except Exception as e:   # network / parse problems: report, don't crash
                self.bridge.synced.emit({}, f"Sync failed: {e}")

        threading.Thread(target=work, daemon=True).start()

    def on_synced(self, values, error):
        if error:
            self.status(error)
            self.sync_retry.start()
            return
        self.sync_found = True
        self.sync_retry.stop()
        if values.get(P + "FLLevel") and not self.focus_light.on:
            self.focus_light.dark()             # left on: the app didn't end properly
        if POSE_ADDR in values:
            self.on_pose(values[POSE_ADDR])
        for addr in (AUTO_LEVEL_PITCH, AUTO_LEVEL_ROLL):
            if addr in values:
                self.on_auto_level(addr, values[addr])
        if any(a.startswith(P) for a in values):
            self.on_backdrops(values)
        self.hide_me.on_values(values)
        n = sum(1 for addr, v in values.items() if (addr in self.rows or addr == AE_LOCK_ADDR)
                and self.apply_incoming(addr, v))
        if n == 0:
            self.status("Synced, but no LensFX parameters found - is LensFX installed on this avatar?")
        else:
            self.last_rx = time.time()
            self.push_exposure_match()
            self.world_fix.after_crash()
            # a new avatar starts with it off, and an app that crashed may have left it on
            self.send_hdr()
            self.guide_sent = None
            self.send_guide()
            self.world_fix.apply()
            self.status(f"Synced {n} values from VRChat.")

    # ---------------------------------------------------------------- presets
    def load_presets(self):
        presets = {}
        try:
            with open(PRESET_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                presets = data
        except (OSError, ValueError):
            pass
        # One-time import from the old "VRC Camera Presets" app
        if not presets and os.path.exists(OLD_PRESET_FILE):
            try:
                with open(OLD_PRESET_FILE, "r", encoding="utf-8") as f:
                    old = json.load(f)
                for name, vals in old.items():
                    p = {}
                    if "Zoom" in vals:
                        p[ZOOM.addr] = float(vals["Zoom"])
                    if p:
                        presets[f"{name} (camera)"] = p
                if presets:
                    with open(PRESET_FILE, "w", encoding="utf-8") as f:
                        json.dump(presets, f, indent=2)
            except (OSError, ValueError, AttributeError):
                pass
        if self.migrate_presets(presets):
            try:
                with open(PRESET_FILE, "w", encoding="utf-8") as f:
                    json.dump(presets, f, indent=2)
            except OSError:
                pass
        return presets

    @staticmethod
    def migrate_presets(presets):
        """Bring old presets up to date so they look the same. Returns True if changed.
        - Saved before Ghosts was removed: Flare Intensity was plain brightness; it's now a
          dial that gets cubed.
        - Saved before Tint went to +-300: its dial meant -100..+100.
        - Saved before the Background Mask split: Pop-Out by Distance also meant Pop-Out Over
          Bars, and City Lights was on whenever Keep Highlights was above 0.
        - Saved before Follow Autofocus: the mask was at Background Distance.
        - Saved before reflections' Max Distance went to 75 m: its dial meant 1..50 m.
        - Saved before Bloom had a switch: it was on whenever Intensity was above 0."""
        changed = False
        for vals in presets.values():
            if isinstance(vals, dict) and BLOOM_I.addr in vals and BLOOM_ON.addr not in vals:
                old = vals[BLOOM_I.addr]
                used = isinstance(old, (int, float)) and old > 0.001
                vals[BLOOM_ON.addr] = 1.0 if used else 0.0
                if not used:                  # so ticking Bloom later shows something
                    vals[BLOOM_I.addr] = BLOOM_I.default_wire
                changed = True
        for vals in presets.values():
            if isinstance(vals, dict) and vals.get(SSR_DIST_KEY) != SSR_DIST_MAX:
                old = vals.get(SSR_DIST.addr)
                if isinstance(old, (int, float)):
                    vals[SSR_DIST.addr] = (max(0.0, min(1.0, float(old))) * math.log(50.0)
                                           / math.log(SSR_DIST_MAX))
                    vals[SSR_DIST_KEY] = SSR_DIST_MAX
                    changed = True
        for vals in presets.values():
            if isinstance(vals, dict) and P + "PopDepth" in vals and HI_REC.addr not in vals:
                vals[POP_OVER_BARS.addr] = 1.0
                keep = vals.get(BG_KEEP_HI.addr)
                vals[HI_REC.addr] = 1.0 if isinstance(keep, (int, float)) and keep > 0.001 else 0.0
                changed = True
        for vals in presets.values():
            if isinstance(vals, dict) and P + "PopDepth" in vals and POP_FOLLOW.addr not in vals:
                vals[POP_FOLLOW.addr] = 0.0
                changed = True
        tint = P + "WBTint"
        for vals in presets.values():
            if isinstance(vals, dict) and vals.get(TINT_SCALE_KEY) != TINT_MAX:
                if isinstance(vals.get(tint), (int, float)):
                    old = max(0.0, min(1.0, float(vals[tint]))) * 2.0 - 1.0     # -1..1
                    vals[tint] = (old / TINT_MAX + 1.0) / 2.0
                vals[TINT_SCALE_KEY] = TINT_MAX
                changed = True
        ghosts = P + "FlareGhosts"
        for vals in presets.values():
            if isinstance(vals, dict) and ghosts in vals:
                del vals[ghosts]
                key = P + "FlareIntensity"
                if isinstance(vals.get(key), (int, float)):
                    vals[key] = max(0.0, min(1.0, float(vals[key]))) ** (1.0 / 3.0)
                changed = True
        return changed

    def write_presets(self):
        with open(PRESET_FILE, "w", encoding="utf-8") as f:
            json.dump(self.presets, f, indent=2)

    def refresh_presets(self, select=None):
        self.preset_box.clear()
        names = sorted(self.presets, key=str.lower)
        self.preset_box.addItems(names)
        if select in names:
            self.preset_box.setCurrentText(select)

    def save_preset(self):
        name, ok = QtWidgets.QInputDialog.getText(self, "Save preset", "Preset name:",
                                                  text=self.preset_box.currentText())
        name = name.strip()
        if not ok or not name:
            return
        if name in self.presets and QtWidgets.QMessageBox.question(
                self, "Overwrite?", f'Replace the preset "{name}"?') != QtWidgets.QMessageBox.Yes:
            return
        self.flush()
        skip = {spec.addr for spec in NOT_IN_PRESETS}
        self.presets[name] = {addr: float(row.wire()) for addr, row in self.rows.items() if addr not in skip}
        self.presets[name][TINT_SCALE_KEY] = TINT_MAX
        self.presets[name][SSR_DIST_KEY] = SSR_DIST_MAX
        self.write_presets()
        self.app_settings["loaded_preset"] = name
        self.refresh_presets(select=name)
        self.status(f'Saved "{name}".')

    def loaded_preset(self):
        """The preset loaded (or saved) last, None = none."""
        name = self.app_settings.get("loaded_preset")
        return name if name in self.presets else None

    def preset_values(self, name=None):
        """What a preset sets (the loaded one, without a name). Files from before Build 193 also hold Exposure and AE Compensation."""
        skip = {spec.addr for spec in NOT_IN_PRESETS}
        return {k: v for k, v in self.presets.get(name or self.loaded_preset() or "", {}).items() if k not in skip}

    def load_preset(self):
        name = self.preset_box.currentText()
        if name not in self.presets:
            self.status("Pick a preset first.")
            return
        sent = 0
        self.app_settings["loaded_preset"] = name
        preset = self.preset_values(name)
        if any(s.addr in preset for _name, s in self.MAX_QUALITY):
            self.drop_max_quality()
        if TILT_SHIFT.addr not in preset:
            # saved before the Tilt-Shift switch existed: on if it used tilt or shift
            used = (preset.get(DOF_TILT.addr, 0.0) > 0.001
                    or abs(preset.get(SHIFT_V.addr, 0.5) - 0.5) > 0.001
                    or abs(preset.get(SHIFT_H.addr, 0.5) - 0.5) > 0.001)
            preset[TILT_SHIFT.addr] = 1.0 if used else 0.0
        if WB_TEMP.addr in preset:            # saved before Extra Red and Blue existed: none
            for spec in WB_SHOW.hides:
                preset.setdefault(spec.addr, spec.default_wire)
        for addr, wire in preset.items():     # camera and LensFX settings alike
            row = self.rows.get(addr)
            if row is None:
                continue
            row.set_wire(wire)
            self.send_value(addr, wire)
            self.touched[addr] = time.time()
            sent += 1
        for spec, chk in self.show_boxes.values():
            if spec.zero:                     # the Lens switch follows the preset
                chk.setChecked(self.section_used(spec))
        self.push_exposure_match()
        self.status(f'Loaded "{name}" ({sent} values).')

    def delete_preset(self):
        name = self.preset_box.currentText()
        if name in self.presets and QtWidgets.QMessageBox.question(
                self, "Delete?", f'Delete the preset "{name}"?') == QtWidgets.QMessageBox.Yes:
            del self.presets[name]
            self.write_presets()
            self.refresh_presets()
            self.status(f'Deleted "{name}".')

    def status(self, text):
        self.status_text.setText(text)
        self.status_text.setToolTip(text)


# Slider grooves for the flare color: a hue rainbow, and white -> the chosen hue for strength
_HANDLE = ("QSlider::handle:horizontal { width: 12px; margin: -4px 0; border-radius: 6px;"
           " background: #e6e6e6; border: 1px solid #3a3a3e; }"
           "QSlider::handle:horizontal:disabled { background: #777; }")
HUE_GROOVE = ("QSlider::groove:horizontal { height: 6px; border-radius: 3px; background: qlineargradient("
              "x1:0, y1:0, x2:1, y2:0, stop:0 #ff3b3b, stop:0.1667 #ffe53b, stop:0.3333 #3bff5a,"
              " stop:0.5 #3bf2ff, stop:0.6667 #3b5aff, stop:0.8333 #e53bff, stop:1 #ff3b3b); }"
              "QSlider::groove:horizontal:disabled { background: #4a4a4e; }" + _HANDLE)


def balance_groove(low, high):
    """A bar between two colors, neutral in the middle (where these sliders change nothing)."""
    return ("QSlider::groove:horizontal { height: 6px; border-radius: 3px; background: qlineargradient("
            f"x1:0, y1:0, x2:1, y2:0, stop:0 {low}, stop:0.5 #e8e8e8, stop:1 {high}); }}"
            "QSlider::groove:horizontal:disabled { background: #4a4a4e; }" + _HANDLE)


TEMP_GROOVE = balance_groove("#3b7dff", "#ff9a2e")      # cold to warm
TINT_GROOVE = balance_groove("#35d04f", "#f03be0")      # green to magenta


def strength_groove(hue_deg):
    c = QtGui.QColor.fromHsvF((hue_deg % 360.0) / 360.0, 0.75, 1.0)
    return ("QSlider::groove:horizontal { height: 6px; border-radius: 3px; background: qlineargradient("
            f"x1:0, y1:0, x2:1, y2:0, stop:0 #e8e8e8, stop:1 {c.name()}); }}"
            "QSlider::groove:horizontal:disabled { background: #4a4a4e; }" + _HANDLE)


def apply_dark_theme(app):
    app.setStyle("Fusion")
    pal = QtGui.QPalette()
    base, alt, text = QtGui.QColor(37, 37, 40), QtGui.QColor(48, 48, 52), QtGui.QColor(225, 225, 225)
    pal.setColor(QtGui.QPalette.Window, base)
    pal.setColor(QtGui.QPalette.WindowText, text)
    pal.setColor(QtGui.QPalette.Base, QtGui.QColor(28, 28, 30))
    pal.setColor(QtGui.QPalette.AlternateBase, alt)
    pal.setColor(QtGui.QPalette.Text, text)
    pal.setColor(QtGui.QPalette.Button, alt)
    pal.setColor(QtGui.QPalette.ButtonText, text)
    pal.setColor(QtGui.QPalette.ToolTipBase, alt)
    pal.setColor(QtGui.QPalette.ToolTipText, text)
    pal.setColor(QtGui.QPalette.Highlight, QtGui.QColor(232, 140, 40))
    pal.setColor(QtGui.QPalette.HighlightedText, QtGui.QColor(20, 20, 20))
    # Disabled (greyed-out) controls: grey text, numbers and slider fill
    dim = QtGui.QColor(120, 120, 120)
    for role in (QtGui.QPalette.ButtonText, QtGui.QPalette.WindowText, QtGui.QPalette.Text):
        pal.setColor(QtGui.QPalette.Disabled, role, dim)
    pal.setColor(QtGui.QPalette.Disabled, QtGui.QPalette.Highlight, QtGui.QColor(88, 88, 92))
    app.setPalette(pal)
    app.setStyleSheet("""
        QGroupBox { font-weight: bold; border: 1px solid #4a4a50; border-radius: 6px; margin-top: 10px; padding-top: 6px; }
        QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
        QPushButton:checked { background: #e88c28; color: #141414; font-weight: bold; }
        QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid #9a9aa0; border-radius: 3px; background: #1c1c1e; }
        QCheckBox::indicator:checked { background: #e88c28; border-color: #e88c28; }
    """)


def keep_full_speed_in_background():
    """Windows slows apps that aren't in front: it may move them to Efficiency mode (EcoQoS:
    slow cores, low clocks) and ignore their timer resolution, which drops the Spout Monitor
    to a few frames a second until the window is focused again. Opt this process out of both,
    and ask for 1 ms timers. The game in front also gets the processor and the graphics card
    first, so ask for a higher place in both queues (what OBS does to keep its pace beside a
    game); this app needs very little of either. No effect elsewhere; failures are ignored."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        from ctypes import wintypes

        class PowerThrottlingState(ctypes.Structure):
            _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG),
                        ("StateMask", wintypes.ULONG)]

        # ControlMask: EXECUTION_SPEED (1) | IGNORE_TIMER_RESOLUTION (4); StateMask 0 = never throttle
        state = PowerThrottlingState(1, 0x1 | 0x4, 0)
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        k32.SetProcessInformation(k32.GetCurrentProcess(), 4,      # 4 = ProcessPowerThrottling
                                  ctypes.byref(state), ctypes.sizeof(state))
    except Exception:                       # noqa: BLE001  (older Windows: no such setting)
        pass
    try:
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32")
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        me = wintypes.HANDLE(k32.GetCurrentProcess())
        k32.SetPriorityClass(me, 0x8000)                           # ABOVE_NORMAL_PRIORITY_CLASS
        gpu = ctypes.WinDLL("gdi32").D3DKMTSetProcessSchedulingPriorityClass
        for level in (4, 3):                                       # high (may need administrator), above normal
            if gpu(me, level) == 0:
                break
    except Exception:                       # noqa: BLE001
        pass
    try:
        import ctypes
        ctypes.windll.winmm.timeBeginPeriod(1)
    except Exception:                       # noqa: BLE001
        pass


# The app's icon: the user's picture, in every size Windows asks for
ICON_ICO = """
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
jwAPhoy4pwAAAABJRU5ErkJggg==
"""


def app_icon():
    data, icon = base64.b64decode(ICON_ICO), QtGui.QIcon()
    for i in range(struct.unpack_from("<H", data, 4)[0]):
        length, start = struct.unpack_from("<II", data, 6 + 16 * i + 8)
        picture = QtGui.QPixmap()
        if picture.loadFromData(data[start:start + length], "PNG"):
            icon.addPixmap(picture)
    return icon


def own_taskbar_button():
    """Without a name of its own the taskbar would show Python's icon, grouped with other Python programs."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p("LensFX.Controller"))
        except Exception:                   # noqa: BLE001  (then it's only the icon)
            pass


def main():
    sys.setswitchinterval(0.001)            # the receiving loop gets its turn sooner (default 5 ms)
    keep_full_speed_in_background()
    own_taskbar_button()
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    vr = "--vr" in sys.argv[1:]
    if vr and ask_running_app_for_vr():
        return
    app.setWindowIcon(app_icon())
    apply_dark_theme(app)
    no_wheel = NoWheelEdits(app)
    app.installEventFilter(no_wheel)
    w = Controller()
    w.listen_for_vr()
    write_vr_launcher(w.app_settings)
    if vr:
        w.enter_vr(direct=True)
    else:
        w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
