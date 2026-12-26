"""Runs the whole app without Docker. Use start.cmd on Windows, or: python3 start.py

The first run installs the packages, so it needs the internet and takes a few minutes.
Later runs install again only when the package lists have changed.
"""

import argparse
import hashlib
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
WINDOWS = os.name == "nt"

VENV = BACKEND / ".venv"
VENV_PYTHON = VENV / ("Scripts/python.exe" if WINDOWS else "bin/python")
NODE_MODULES = FRONTEND / "node_modules"
MINIMUM_NODE = (20, 9)

START_TIMEOUT_SECONDS = 180


class StartError(Exception):
    """A problem the person starting the app can fix."""


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Claims Knowledge Hub without Docker.")
    parser.add_argument("--prepare", action="store_true", help="install everything, then stop")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    options = parser.parse_args()

    try:
        check_python()
        node, npm = find_node()
        create_env_file()
        install_backend()
        install_frontend(npm)
        if options.prepare:
            say("Everything is installed. Start the app by running this again without --prepare.")
            return 0
        run_app(node, open_browser=not options.no_browser)
    except StartError as error:
        print(f"\nCould not start: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        say("Stopped.")
    return 0


def say(message: str) -> None:
    print(f"\n{message}", flush=True)


# --- Checks and setup ---------------------------------------------------------


def check_python() -> None:
    if sys.version_info < (3, 11) or sys.maxsize < 2**32:
        raise StartError(
            "this needs 64-bit Python 3.11 or newer. Install it from "
            "https://www.python.org/downloads/ and try again."
        )


def find_node() -> tuple[str, str]:
    wanted = ".".join(map(str, MINIMUM_NODE))
    advice = f"Install Node.js {wanted} or newer from https://nodejs.org and try again."
    node, npm = shutil.which("node"), shutil.which("npm")
    if not node or not npm:
        raise StartError(f"Node.js was not found. {advice}")
    version = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    try:
        major, minor = map(int, version.lstrip("v").split(".")[:2])
    except ValueError:
        raise StartError(f"the Node.js version could not be read. {advice}") from None
    if (major, minor) < MINIMUM_NODE:
        raise StartError(f"Node.js {version} is too old. {advice}")
    return node, npm


def create_env_file() -> None:
    if not (ROOT / ".env").exists():
        shutil.copyfile(ROOT / ".env.example", ROOT / ".env")
        say("Created .env from .env.example.")


def install_backend() -> None:
    requirements = BACKEND / "requirements.txt"
    if not VENV_PYTHON.exists():
        say("Creating a Python environment in backend/.venv ...")
        run([sys.executable, "-m", "venv", str(VENV)], BACKEND)
    if is_installed(requirements, VENV):
        return
    say("Installing the backend packages ...")
    uv = shutil.which("uv")
    if uv:
        pip = [uv, "pip", "install", "--python", str(VENV_PYTHON)]
    else:
        pip = [str(VENV_PYTHON), "-m", "pip", "install", "--disable-pip-version-check"]
    run([*pip, "--quiet", "-r", str(requirements)], BACKEND)
    mark_installed(requirements, VENV)


def install_frontend(npm: str) -> None:
    lockfile = FRONTEND / "package-lock.json"
    if is_installed(lockfile, NODE_MODULES):
        return
    say("Installing the dashboard packages ...")
    run([npm, "ci", "--no-audit", "--no-fund", "--loglevel=error"], FRONTEND)
    mark_installed(lockfile, NODE_MODULES)


def run(command: list[str], folder: Path) -> None:
    if subprocess.run(command, cwd=folder).returncode != 0:
        raise StartError("the step above failed. Its messages say why.")


def fingerprint(package_list: Path) -> str:
    # Git may change the line endings, which does not change the packages.
    return hashlib.sha256(package_list.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def is_installed(package_list: Path, folder: Path) -> bool:
    marker = folder / ".installed"
    return marker.exists() and marker.read_text() == fingerprint(package_list)


def mark_installed(package_list: Path, folder: Path) -> None:
    (folder / ".installed").write_text(fingerprint(package_list))


# --- Running ------------------------------------------------------------------


def run_app(node: str, open_browser: bool) -> None:
    backend_port, frontend_port = free_port(8000), free_port(3000)
    api_url = f"http://127.0.0.1:{backend_port}"
    app_url = f"http://localhost:{frontend_port}"

    backend_env = dict(os.environ)
    if uses_example_database():
        backend_env["DATABASE_URL"] = "sqlite:///./claims.db"
        say("Data is kept in backend/claims.db. To use PostgreSQL, change DATABASE_URL in .env.")

    say("Starting ...")
    # Both listen on this computer only, because the demo accounts share a known password.
    servers = {}
    try:
        servers["backend"] = start(
            [str(VENV_PYTHON), "-m", "uvicorn", "app.main:app", "--no-access-log"]
            + ["--host", "127.0.0.1", "--port", str(backend_port)],
            BACKEND,
            backend_env,
        )
        servers["dashboard"] = start(
            [node, str(NODE_MODULES / "next/dist/bin/next"), "dev"]
            + ["--hostname", "127.0.0.1", "--port", str(frontend_port)],
            FRONTEND,
            {**os.environ, "API_URL": api_url, "NEXT_TELEMETRY_DISABLED": "1"},
        )
        wait_until_ready(f"{api_url}/health/ready", servers)
        wait_until_ready(f"{app_url}/login", servers)

        say(f"Claims Knowledge Hub is running at {app_url}")
        print("Sign in as adjuster@example.test. The password is DEMO_USER_PASSWORD in .env.")
        print("Press Ctrl+C to stop.", flush=True)
        if open_browser:
            webbrowser.open(app_url)
        while True:
            check_running(servers)
            time.sleep(0.5)
    finally:
        for server in servers.values():
            stop(server)


def uses_example_database() -> bool:
    """True when nobody has chosen a database, so a local file can be used instead."""
    if os.environ.get("DATABASE_URL") or read_setting(BACKEND / ".env", "DATABASE_URL"):
        return False
    chosen = read_setting(ROOT / ".env", "DATABASE_URL")
    return chosen in (None, read_setting(ROOT / ".env.example", "DATABASE_URL"))


def read_setting(env_file: Path, name: str) -> str | None:
    if not env_file.exists():
        return None
    value = None
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        key, separator, text = line.partition("=")
        if separator and key.strip() == name:
            value = text.strip().strip("\"'") or None
    return value


def free_port(first: int) -> int:
    for port in range(first, first + 20):
        if not in_use(port):
            if port != first:
                say(f"Port {first} is in use, so port {port} is used instead.")
            return port
    raise StartError(f"ports {first} to {first + 19} are all in use.")


def in_use(port: int) -> bool:
    # A browser may open "localhost" as either address, so both have to be free.
    for family, address in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
        try:
            with socket.socket(family, socket.SOCK_STREAM) as probe:
                probe.settimeout(0.3)
                if probe.connect_ex((address, port)) == 0:
                    return True
        except OSError:
            continue  # This computer has no IPv6.
    try:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", port))
    except OSError:
        return True
    return False


def start(command: list[str], folder: Path, env: dict[str, str]) -> subprocess.Popen:
    return subprocess.Popen(command, cwd=folder, env=env, start_new_session=not WINDOWS)


def check_running(servers: dict[str, subprocess.Popen]) -> None:
    for name, server in servers.items():
        if server.poll() is not None:
            raise StartError(f"the {name} stopped. Its messages above say why.")


def wait_until_ready(url: str, servers: dict[str, subprocess.Popen]) -> None:
    # Skips any proxy, which could not reach this computer's own addresses.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.monotonic() + START_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        check_running(servers)
        try:
            with opener.open(url, timeout=60):
                return
        except urllib.error.HTTPError as error:
            raise StartError(f"{url} answered with error {error.code}.") from error
        except OSError:
            time.sleep(0.5)
    raise StartError(f"{url} did not answer within {START_TIMEOUT_SECONDS} seconds.")


def stop(server: subprocess.Popen) -> None:
    """Stops a server and the programs it started."""
    if server.poll() is not None:
        return
    if WINDOWS:
        subprocess.run(
            ["taskkill", "/PID", str(server.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        os.killpg(server.pid, signal.SIGTERM)
    server.wait()


if __name__ == "__main__":
    sys.exit(main())
