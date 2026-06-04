import _thread
import time
import network
import ujson

_CONFIG_PATH = "config.json"
DEBUG = True


IDLE_POLL_MS = 25
MIN_BACKOFF_MS = 200
MAX_BACKOFF_MS = 5000
WIFI_RETRY_MS = 2000
WIFI_CONNECT_TIMEOUT_MS = 8000
SEND_TIMEOUT_MS = 3000       

_state_lock = _thread.allocate_lock()
_image_lock = _thread.allocate_lock()
_started = False
_stop_flag = False
_pending_image = None


def _log(*args):
    if DEBUG:
        print(*args)


def _load_config():
    config = {}
    try:
        with open(_CONFIG_PATH, "r") as f:
            config = ujson.load(f)
    except OSError as e:
        _log("network.py: error reading config.json:", e)
        return {}
    return config


def _connect_wifi(wlan, ssid, password, timeout_ms=WIFI_CONNECT_TIMEOUT_MS):
    if not wlan.active():
        wlan.active(True)
    if wlan.isconnected():
        return True
    wlan.connect(ssid, password)
    start = time.ticks_ms()
    while not wlan.isconnected():
        if time.ticks_diff(time.ticks_ms(), start) > timeout_ms:
            return False
        time.sleep_ms(200)
    return True


def _send_image(addr, prefix, suffix, image_name, timeout_ms=SEND_TIMEOUT_MS):
    sock = None
    try:
        import usocket
        sock = usocket.socket()
        sock.settimeout(timeout_ms / 1000)
        sock.connect(addr)
        sock.send(prefix)
        sock.send(image_name)
        sock.send(suffix)
        return True
    except Exception as e:
        _log("network.py: send failed:", e)
        return False
    finally:
        if sock is not None:
            try:
                sock.close()
            except Exception:
                pass


def _take_pending():
    """Pop the newest pending image, or None. Newest always wins."""
    global _pending_image
    with _image_lock:
        img = _pending_image
        _pending_image = None
    return img


def _interruptible_sleep(total_ms):
    """Sleep up to total_ms, but wake early if asked to stop or a newer
    image arrives (so a backoff never holds back a fresh update)."""
    slept = 0
    while slept < total_ms:
        with _state_lock:
            if _stop_flag:
                return
        with _image_lock:
            if _pending_image is not None:
                return
        time.sleep_ms(IDLE_POLL_MS)
        slept += IDLE_POLL_MS


def _worker(config):
    _log("network.py: worker start")
    if config is None:
        config = _load_config()
    ssid = config.get("wifi_ssid")
    password = config.get("wifi_password")
    host = config.get("image_host")
    port = int(config.get("image_port", 80))
    path = config.get("image_path", "/image")
    token = config.get("auth_token")

    if not ssid or not password or not host:
        _log("network.py: missing wifi_ssid, wifi_password, or image_host in config.json")
        return
    if not token:
        _log("network.py: WARNING no auth_token in config.json; server will reject updates")

    addr = (host, port)
    prefix = ("GET " + path + "?name=").encode()
    # Authentication: the shared token rides in an Authorization header so it
    # never lands in URL/query logs. The server rejects requests without it.
    auth_header = ("\r\nAuthorization: Bearer " + token) if token else ""
    suffix = (" HTTP/1.1\r\nHost: " + host + auth_header + "\r\nConnection: close\r\n\r\n").encode()
    _log("network.py: target", host, port, path)

    wlan = network.WLAN(network.STA_IF)
    logged_connected = False
    current = None       # image we are currently trying to send (survives failures)
    last_sent = None     # last image confirmed sent, for duplicate suppression
    backoff = 0          # current retry backoff in ms (0 == no pending failure)

    while True:
        with _state_lock:
            if _stop_flag:
                break

        if not _connect_wifi(wlan, ssid, password):
            logged_connected = False
            _log("network.py: wifi connection failed")
            time.sleep_ms(WIFI_RETRY_MS)
            continue
        if not logged_connected:
            _log("network.py: wifi connected")
            logged_connected = True

        # A newer image always supersedes whatever we were about to (re)send,
        # and resets the backoff so fresh updates go out promptly.
        newest = _take_pending()
        if newest is not None:
            current = newest
            backoff = 0

        if current is None:
            time.sleep_ms(IDLE_POLL_MS)
            continue

        # Duplicate suppression: don't re-send the image already delivered.
        if current == last_sent:
            current = None
            continue

        if _send_image(addr, prefix, suffix, current.encode()):
            _log("network.py: sent", current)
            last_sent = current
            current = None
            backoff = 0
        else:
            # Keep `current` and retry with capped exponential backoff. The
            # image is NOT dropped on failure; a newer one preempts it.
            backoff = MIN_BACKOFF_MS if backoff == 0 else min(backoff * 2, MAX_BACKOFF_MS)
            _log("network.py: retrying", current, "in", backoff, "ms")
            _interruptible_sleep(backoff)


def start(config=None):
    global _started
    with _state_lock:
        if _started:
            return
        _started = True
    _log("network.py: start called")
    _thread.start_new_thread(_worker, (config,))


def send_image(image_name):
    global _pending_image
    if not image_name:
        return
    with _image_lock:
        _pending_image = image_name
    _log("network.py: queued", image_name)


def stop():
    global _stop_flag
    with _state_lock:
        _stop_flag = True
