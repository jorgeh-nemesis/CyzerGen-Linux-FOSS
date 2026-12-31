#!/usr/bin/env python3
"""X11 input injector for the Phase 0 spike using the XTEST extension (Xwayland
DISPLAY=:0 on this machine) via libX11/libXtst through ctypes. Run on the host:

    DISPLAY=:0 python3 xtest_input.py "clickrel 260 117" "type ola" ...

Commands:
    click X Y          absolute screen click (left button)
    clickrel DX DY     click at DX,DY relative to the spike window (found by title)
    key K              press+release X11 keycode K (= evdev + 8)
    skey K             Shift+K
    ckey K             Ctrl+K
    type TEXT          ASCII text
    sleep MS
    geom               print the spike window id and root-relative geometry
"""
import ctypes, sys, time, subprocess, re

X11 = ctypes.CDLL("libX11.so.6")
XTST = ctypes.CDLL("libXtst.so.6")
X11.XOpenDisplay.restype = ctypes.c_void_p
X11.XOpenDisplay.argtypes = [ctypes.c_char_p]
X11.XFlush.argtypes = [ctypes.c_void_p]
X11.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
XTST.XTestFakeKeyEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
XTST.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
XTST.XTestFakeMotionEvent.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_ulong]
X11.XTranslateCoordinates.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
                                      ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_ulong)]
X11.XDefaultRootWindow.restype = ctypes.c_ulong
X11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]

dpy = X11.XOpenDisplay(None)
if not dpy:
    sys.exit("cannot open DISPLAY")
root = X11.XDefaultRootWindow(dpy)

def find_window(title_part="Blood spike"):
    out = subprocess.run(["xprop", "-root", "_NET_CLIENT_LIST"], capture_output=True, text=True).stdout
    for w in re.findall(r"0x[0-9a-f]+", out):
        name = subprocess.run(["xprop", "-id", w, "_NET_WM_NAME"], capture_output=True, text=True).stdout
        if title_part in name:
            return int(w, 16)
    return None

def geom():
    w = find_window()
    if w is None:
        return None
    x, y, child = ctypes.c_int(), ctypes.c_int(), ctypes.c_ulong()
    X11.XTranslateCoordinates(dpy, w, root, 0, 0, ctypes.byref(x), ctypes.byref(y), ctypes.byref(child))
    g = X11.XGetGeometry
    g.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_int),
                  ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint),
                  ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint)]
    r, gx, gy = ctypes.c_ulong(), ctypes.c_int(), ctypes.c_int()
    gw, gh, bw, depth = ctypes.c_uint(), ctypes.c_uint(), ctypes.c_uint(), ctypes.c_uint()
    g(dpy, w, ctypes.byref(r), ctypes.byref(gx), ctypes.byref(gy), ctypes.byref(gw), ctypes.byref(gh), ctypes.byref(bw), ctypes.byref(depth))
    return x.value, y.value, gw.value, gh.value

def flush():
    X11.XSync(dpy, 0)

def key(code, state):
    XTST.XTestFakeKeyEvent(dpy, code, state, 0)

def tap(code, mods=()):
    for m in mods:
        key(m, 1); flush(); time.sleep(0.02)
    key(code, 1); flush(); time.sleep(0.03)
    key(code, 0); flush(); time.sleep(0.02)
    for m in reversed(mods):
        key(m, 0); flush(); time.sleep(0.02)

SHIFT, CTRL, ALT = 50, 37, 64  # X11 keycodes = evdev(42,29,56) + 8
PLAIN = {
    'a': 38, 'b': 56, 'c': 54, 'd': 40, 'e': 26, 'f': 41, 'g': 42, 'h': 43, 'i': 31,
    'j': 44, 'k': 45, 'l': 46, 'm': 58, 'n': 57, 'o': 32, 'p': 33, 'q': 24, 'r': 27,
    's': 39, 't': 28, 'u': 30, 'v': 55, 'w': 25, 'x': 53, 'y': 29, 'z': 52,
    '1': 10, '2': 11, '3': 12, '4': 13, '5': 14, '6': 15, '7': 16, '8': 17, '9': 18, '0': 19,
    ' ': 65, '-': 20, '=': 21, '[': 34, ']': 35, ';': 47, "'": 48, '`': 49, '\\': 51,
    ',': 59, '.': 60, '/': 61, '\n': 36,
}
SHIFT_EXTRA = {'!': 10, '@': 11, '#': 12, '$': 13, '%': 14, '^': 15, '&': 16, '*': 17, '(': 18, ')': 19,
               '_': 20, '+': 21, '{': 34, '}': 35, ':': 47, '"': 48, '~': 49, '|': 51, '<': 59, '>': 60, '?': 61}

for cmd in sys.argv[1:]:
    parts = cmd.split(" ", 2)
    op = parts[0]
    if op in ("click", "clickrel"):
        if op == "clickrel":
            gg = geom()
            if gg is None:
                sys.exit("spike window not found")
            x, y = gg[0] + int(parts[1]), gg[1] + int(parts[2])
        else:
            x, y = map(int, parts[1].split())
        XTST.XTestFakeMotionEvent(dpy, -1, x, y, 0); flush(); time.sleep(0.1)
        XTST.XTestFakeButtonEvent(dpy, 1, 1, 0); flush(); time.sleep(0.05)
        XTST.XTestFakeButtonEvent(dpy, 1, 0, 0); flush(); time.sleep(0.12)
    elif op == "geom":
        print("geom:", geom(), flush=True)
    elif op == "key":
        tap(int(parts[1]))
    elif op == "skey":
        tap(int(parts[1]), (SHIFT,))
    elif op == "ckey":
        tap(int(parts[1]), (CTRL,))
    elif op == "type":
        for ch in parts[1]:
            if ch in PLAIN:
                tap(PLAIN[ch])
            elif ch.isalpha():
                tap(PLAIN[ch.lower()], (SHIFT,))
            elif ch in SHIFT_EXTRA:
                tap(SHIFT_EXTRA[ch], (SHIFT,))
            else:
                print("skip unsupported char", repr(ch))
    elif op == "sleep":
        time.sleep(float(parts[1]) / 1000.0)
    else:
        sys.exit("unknown command: " + cmd)
    time.sleep(0.05)
X11.XSync(dpy, 0)
time.sleep(0.2)
print("done", flush=True)
