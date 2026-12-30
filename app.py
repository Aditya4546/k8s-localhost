from datetime import datetime, timezone
import hashlib
import os
import platform
import signal
import socket
import threading

from flask import Flask, jsonify, render_template

app = Flask(__name__)

# Color palette used to give each Pod replica a distinct badge color in the UI,
# making load balancing visually obvious on a classroom projector.
POD_COLORS = [
    "#2563eb",  # blue
    "#059669",  # emerald
    "#d97706",  # amber
    "#7c3aed",  # violet
    "#dc2626",  # red
    "#0891b2",  # cyan
    "#db2777",  # pink
    "#4f46e5",  # indigo
]

# In-memory request counter per Pod (resets when the Pod restarts).
# Protected by a lock because Gunicorn runs multiple threads in one worker.
_counter_lock = threading.Lock()
_request_count = 0
_started_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _get_pod_color(pod_name: str) -> str:
    digest = hashlib.md5(pod_name.encode("utf-8")).hexdigest()
    return POD_COLORS[int(digest[:8], 16) % len(POD_COLORS)]


def _next_request_count() -> int:
    global _request_count
    with _counter_lock:
        _request_count += 1
        return _request_count


def _build_runtime_info() -> dict:
    # Pod identity values come from Kubernetes Downward API env vars when
    # running in a cluster, with friendly fallbacks for local runs.
    pod_name = os.getenv("POD_NAME") or socket.gethostname()
    pod_ip = os.getenv("POD_IP") or _get_local_ip()
    node_name = os.getenv("NODE_NAME") or "local-machine"
    namespace = os.getenv("POD_NAMESPACE") or "local"

    # Configuration values come from the Kubernetes ConfigMap.
    app_title = os.getenv("APP_TITLE", "Kubernetes Classroom Demo")
    welcome_message = os.getenv(
        "WELCOME_MESSAGE",
        "Hello from Flask! Deploy this app to Kubernetes to see Pods, Services, and load balancing in action.",
    )
    environment = os.getenv("ENVIRONMENT", "Local Python")
    app_version = os.getenv("APP_VERSION", "v1.0")
    banner_color = os.getenv("BANNER_COLOR", "#2563eb")

    return {
        "app_title": app_title,
        "welcome_message": welcome_message,
        "environment": environment,
        "app_version": app_version,
        "banner_color": banner_color,
        "pod_name": pod_name,
        "pod_short": pod_name.split("-")[-1] if "-" in pod_name else pod_name,
        "pod_color": _get_pod_color(pod_name),
        "pod_ip": pod_ip,
        "node_name": node_name,
        "namespace": namespace,
        "request_count": _next_request_count(),
        "started_at": _started_at,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "python_version": platform.python_version(),
    }


def _get_local_ip() -> str:
    try:
        return socket.gethostbyname(socket.gethostname())
    except OSError:
        return "127.0.0.1"


@app.after_request
def _disable_keep_alive_and_cache(response):
    # Closing the TCP connection after each response helps browser refreshes
    # distribute across different Pods via the Kubernetes Service (kube-proxy
    # balances per TCP connection, not per HTTP keep-alive request).
    response.headers["Connection"] = "close"
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/")
def index():
    info = _build_runtime_info()
    return render_template("index.html", info=info)


@app.route("/api/info")
def api_info():
    return jsonify(_build_runtime_info())


@app.route("/healthz")
def healthz():
    """Liveness probe endpoint checked by Kubernetes."""
    return jsonify(
        {
            "status": "alive",
            "pod": os.getenv("POD_NAME") or socket.gethostname(),
        }
    ), 200


@app.route("/readyz")
def readyz():
    """Readiness probe endpoint checked by Kubernetes before sending traffic."""
    return jsonify(
        {
            "status": "ready",
            "pod": os.getenv("POD_NAME") or socket.gethostname(),
        }
    ), 200


def _terminate_container():
    """Force the container process to exit so Kubernetes restarts the Pod.

    When running under Gunicorn (exec form CMD), Gunicorn master is PID 1.
    Sending SIGKILL to PID 1 stops the whole container cleanly so Kubernetes
    increments RESTARTS instead of Gunicorn quietly respawning a worker.
    """
    try:
        with open("/proc/1/cmdline", "rb") as f:
            pid1_cmd = f.read().decode("utf-8", errors="ignore")
        if "gunicorn" in pid1_cmd:
            os.kill(1, signal.SIGKILL)
            return
    except OSError:
        pass
    os._exit(1)


@app.route("/crash", methods=["POST"])
def crash():
    """CLASSROOM DEMO ONLY: crash this Pod to showcase Kubernetes self-healing."""
    pod_name = os.getenv("POD_NAME") or socket.gethostname()
    print(f"[DEMO] Simulating crash on pod '{pod_name}'...", flush=True)
    timer = threading.Timer(0.2, _terminate_container)
    timer.daemon = True
    timer.start()
    return jsonify(
        {
            "status": "crashing",
            "pod": pod_name,
            "message": f"Pod '{pod_name}' is terminating now. Kubernetes will automatically restart it!",
        }
    ), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
