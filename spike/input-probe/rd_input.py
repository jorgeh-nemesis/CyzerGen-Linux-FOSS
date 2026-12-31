#!/usr/bin/env python3
"""Wayland input injector for the Phase 0 spike, via the xdg-desktop-portal
org.freedesktop.portal.RemoteDesktop (GNOME 49 / Fedora 45, no user prompt on
this machine). Run on the host:

    python3 rd_input.py "click 960 520" "type ola" "key 26" "key 30" ...

Key names are Linux evdev keycodes (the compositor maps them through the active
xkb layout, here br+thinkpad = ABNT2). Commands:
    click X Y          move pointer absolutely + left click
    key K              press+release evdev keycode K
    skey K             Shift+K
    ckey K             Ctrl+K
    actl K             Alt+K
    type TEXT          ASCII text (lowercase/uppercase/digits/space/punctuation)
    sleep MS
    quit               (closes the portal session)
"""
import sys, time, gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

DEST = "org.freedesktop.portal.Desktop"
OBJ = "/org/freedesktop/portal/desktop"
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
loop = GLib.MainLoop()
responses = {}

def on_signal(conn, sender, path, iface, signal, params, user_data=None):
    if signal == "Response":
        code, results = params.unpack()
        responses[path] = (code, results)
        loop.quit()

bus.signal_subscribe(DEST, "org.freedesktop.portal.Request", "Response", None, None, Gio.DBusSignalFlags.NONE, on_signal)
sender = bus.get_unique_name().replace(":", "").replace(".", "_")

def call(iface, method, sig, args, timeout=15000):
    return bus.call_sync(DEST, OBJ, "org.freedesktop.portal." + iface, method,
                         GLib.Variant(sig, args), None, Gio.DBusCallFlags.NONE, timeout, None).unpack()

def wait(path, seconds=30):
    if path not in responses:
        def on_sig(conn, snd, p, iface, signal, params):
            if p == path and signal == "Response":
                code, results = params.unpack()
                responses[path] = (code, results)
                loop.quit()
        sub = bus.signal_subscribe(DEST, "org.freedesktop.portal.Request", "Response", path, None, Gio.DBusSignalFlags.NONE, on_sig)
        GLib.timeout_add_seconds(seconds, loop.quit)
        loop.run()
        bus.signal_unsubscribe(sub)
    return responses.pop(path, (None, None))

token = "cyzer%d" % (int(time.time()) % 100000)
req = call("RemoteDesktop", "CreateSession", "(a{sv})", [{"session_handle_token": GLib.Variant("s", token), "handle_token": GLib.Variant("s", token)}])[0]
code, res = wait(req)
if code != 0:
    sys.exit("CreateSession failed: %s %s" % (code, res))
session = res["session_handle"]
req = call("RemoteDesktop", "SelectDevices", "(oa{sv})", [session, {"types": GLib.Variant("u", 3), "handle_token": GLib.Variant("s", token + "s")}])[0]
code, res = wait(req)
if code != 0:
    sys.exit("SelectDevices failed: %s %s" % (code, res))
req = call("RemoteDesktop", "Start", "(osa{sv})", [session, "", {"handle_token": GLib.Variant("s", token + "g")}])[0]
code, res = wait(req, 40)
if code != 0:
    sys.exit("Start failed: %s %s" % (code, res))
print("session started:", session, "devices=%s" % res.get("devices"), flush=True)

def rd(method, sig, args):
    call("RemoteDesktop", method, "(oa{sv}%s)" % sig, [session, {}] + list(args))

def key(code, state):
    rd("NotifyKeyboardKeycode", "iu", [code, state])

def tap(code, mods=()):
    for m in mods:
        key(m, 1); time.sleep(0.02)
    key(code, 1); time.sleep(0.03)
    key(code, 0); time.sleep(0.02)
    for m in reversed(mods):
        key(m, 0); time.sleep(0.02)

SHIFT, CTRL, ALT = 42, 29, 56
PLAIN = {
    'a': 30, 'b': 48, 'c': 46, 'd': 32, 'e': 18, 'f': 33, 'g': 34, 'h': 35, 'i': 23,
    'j': 36, 'k': 37, 'l': 38, 'm': 50, 'n': 49, 'o': 24, 'p': 25, 'q': 16, 'r': 19,
    's': 31, 't': 20, 'u': 22, 'v': 47, 'w': 17, 'x': 45, 'y': 21, 'z': 44,
    '1': 2, '2': 3, '3': 4, '4': 5, '5': 6, '6': 7, '7': 8, '8': 9, '9': 10, '0': 11,
    ' ': 57, '-': 12, '=': 13, '[': 26, ']': 27, ';': 39, "'": 40, '`': 41, '\\': 43,
    ',': 51, '.': 52, '/': 53, '\n': 28,
}
# US-layout shifted keysyms for uppercase and common punctuation (the br layout
# keeps the same physical shifted symbols for A-Z)
for c, k in list(PLAIN.items()):
    if c.isalpha():
        PLAIN[c.upper()] = (k, (SHIFT,))
SHIFT_EXTRA = {'!': 2, '@': 3, '#': 4, '$': 5, '%': 6, '^': 7, '&': 8, '*': 9, '(': 10, ')': 11,
               '_': 12, '+': 13, '{': 26, '}': 27, ':': 39, '"': 40, '~': 41, '|': 43, '<': 51, '>': 52, '?': 53}

for cmd in sys.argv[1:]:
    parts = cmd.split(" ", 2)
    op = parts[0]
    if op == "click":
        x, y = float(parts[1]), float(parts[2])
        rd("NotifyPointerMotionAbsolute", "udd", [0, x, y]); time.sleep(0.1)
        rd("NotifyPointerButton", "iu", [272, 1]); time.sleep(0.05)
        rd("NotifyPointerButton", "iu", [272, 0]); time.sleep(0.1)
    elif op == "move":
        x, y = float(parts[1]), float(parts[2])
        rd("NotifyPointerMotionAbsolute", "udd", [0, x, y]); time.sleep(0.1)
    elif op == "key":
        tap(int(parts[1]))
    elif op == "skey":
        tap(int(parts[1]), (SHIFT,))
    elif op == "ckey":
        tap(int(parts[1]), (CTRL,))
    elif op == "actl":
        tap(int(parts[1]), (ALT,))
    elif op == "type":
        text = parts[1] + (" " + parts[2] if len(parts) > 2 else "")
        for ch in text:
            if ch in PLAIN:
                v = PLAIN[ch]
                tap(v if isinstance(v, int) else v[0], () if isinstance(v, int) else v[1])
            elif ch in SHIFT_EXTRA:
                tap(SHIFT_EXTRA[ch], (SHIFT,))
            else:
                print("skip unsupported char", repr(ch))
    elif op == "sleep":
        time.sleep(float(parts[1]) / 1000.0)
    elif op == "quit":
        break
    else:
        sys.exit("unknown command: " + cmd)
    time.sleep(0.05)
# give the compositor a moment to deliver the last events
time.sleep(0.2)
print("done", flush=True)
