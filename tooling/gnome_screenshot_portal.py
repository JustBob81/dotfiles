#!/usr/bin/python3
"""Open GNOME's interactive screenshot flow through the XDG portal."""

import sys
import uuid

from gi.repository import Gio, GLib


PORTAL_NAME = "org.freedesktop.portal.Desktop"
PORTAL_PATH = "/org/freedesktop/portal/desktop"
SCREENSHOT_INTERFACE = "org.freedesktop.portal.Screenshot"
REQUEST_INTERFACE = "org.freedesktop.portal.Request"


def main() -> int:
    connection = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    loop = GLib.MainLoop()
    request_path = None
    result = {"code": None, "details": None}

    def on_response(_connection, _sender, object_path, _interface, _signal, parameters):
        if object_path != request_path:
            return
        result["code"], result["details"] = parameters.unpack()
        loop.quit()

    subscription = connection.signal_subscribe(
        PORTAL_NAME,
        REQUEST_INTERFACE,
        "Response",
        None,
        None,
        Gio.DBusSignalFlags.NONE,
        on_response,
    )

    token = "dotfiles_screenshot_" + uuid.uuid4().hex
    options = {
        "handle_token": GLib.Variant("s", token),
        "interactive": GLib.Variant("b", True),
    }

    try:
        response = connection.call_sync(
            PORTAL_NAME,
            PORTAL_PATH,
            SCREENSHOT_INTERFACE,
            "Screenshot",
            GLib.Variant("(sa{sv})", ("", options)),
            GLib.VariantType.new("(o)"),
            Gio.DBusCallFlags.NONE,
            -1,
            None,
        )
        request_path = response.unpack()[0]
        loop.run()
    except GLib.Error as error:
        print(f"Unable to start the screenshot portal: {error.message}", file=sys.stderr)
        return 1
    finally:
        connection.signal_unsubscribe(subscription)

    if result["code"] == 0:
        return 0
    if result["code"] == 1:
        # User cancellation is a normal outcome of the interactive UI.
        return 0

    print(
        f"Screenshot portal failed (response {result['code']}): {result['details']}",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
