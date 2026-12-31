#!/usr/bin/env python3
"""Take a full-screen Wayland screenshot through org.freedesktop.portal.Screenshot
and copy it to the path given as argv[1]. Run on the host."""
import sys, os, shutil, gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

out = sys.argv[1]
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
res = []
loop = GLib.MainLoop()

def on_signal(conn, sender, path, iface, signal, params, user_data=None):
    res.append(params.unpack())
    loop.quit()

bus.signal_subscribe("org.freedesktop.portal.Desktop", "org.freedesktop.portal.Request", "Response", None, None, Gio.DBusSignalFlags.NONE, on_signal)
params = GLib.Variant("(sa{sv})", ("cyzershot%d" % (os.getpid()), {}))
bus.call_sync("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop", "org.freedesktop.portal.Screenshot", "Screenshot", params, None, Gio.DBusCallFlags.NONE, 5000, None)
GLib.timeout_add_seconds(15, loop.quit)
loop.run()
if not res or res[0][0] != 0:
    sys.exit("screenshot portal failed: %r" % (res,))
uri = res[0][1]["uri"]
shutil.copyfile(uri[len("file://"):], out)
print("saved", out)
