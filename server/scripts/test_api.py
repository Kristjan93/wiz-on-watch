"""Test script that starts its own server and hits all endpoints."""

import json
import signal
import subprocess
import sys
import time

import httpx

PORT = 8001
BASE = f"http://localhost:{PORT}"

# (method, path, body_or_None, description)
ENDPOINTS = [
    ("GET", "/lights", None, "List all lights"),
    ("GET", "/lights/{mac}", None, "Get single light (uses first discovered MAC)"),
    ("GET", "/rooms", None, "List all rooms"),
    ("GET", "/rooms/{room_id}", None, "Get single room (uses first discovered room)"),
    ("GET", "/scenes", None, "List available scenes"),
    ("POST", "/refresh", None, "Re-discover lights"),
]


def start_server() -> subprocess.Popen:
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    for _ in range(30):
        try:
            httpx.get(f"{BASE}/", timeout=1)
            return proc
        except httpx.ConnectError:
            time.sleep(0.5)
    proc.kill()
    raise RuntimeError("Server failed to start")


def test_endpoint(
    client: httpx.Client, method: str, path: str, body: dict | None, desc: str
) -> dict | None:
    url = f"{BASE}{path}"
    print(f"\n{'=' * 60}")
    print(f"  {method} {path}")
    print(f"  {desc}")
    print(f"{'=' * 60}")

    try:
        resp = client.request(method, url, json=body, timeout=30)
        print(f"  Status: {resp.status_code}")

        content_type = resp.headers.get("content-type", "")
        if "json" in content_type:
            data = resp.json()
            print(f"  Response:\n{json.dumps(data, indent=2)}")
            if resp.status_code == 200:
                print(f"  OK")
            else:
                print(f"  FAIL")
            return data
        elif "html" in content_type:
            print(f"  Response: HTML page ({len(resp.text)} chars)")
            print(f"  OK")
        else:
            print(f"  Response: {resp.text[:500]}")

    except Exception as e:
        print(f"  ERROR: {e}")

    return None


def main():
    print("Starting test server on port", PORT)
    server = start_server()
    print("Server started.\n")

    first_mac = None
    first_room_id = None

    try:
        with httpx.Client() as client:
            for method, path, body, desc in ENDPOINTS:
                # Replace placeholders with real values from discovery
                actual_path = path
                if "{mac}" in path:
                    if not first_mac:
                        print(f"\n  Skipping {path} — no MAC discovered yet")
                        continue
                    actual_path = path.replace("{mac}", first_mac)
                if "{room_id}" in path:
                    if not first_room_id:
                        print(f"\n  Skipping {path} — no room discovered yet")
                        continue
                    actual_path = path.replace("{room_id}", str(first_room_id))

                data = test_endpoint(client, method, actual_path, body, desc)

                # Capture first MAC and room_id from discovery for later tests
                if path == "/lights" and data:
                    lights = data.get("lights", [])
                    if lights:
                        first_mac = lights[0].get("mac")
                        first_room_id = lights[0].get("room_id")
                        print(f"\n  Using MAC={first_mac}, room_id={first_room_id} for subsequent tests")

        print(f"\n{'=' * 60}")
        print(f"  Done. All endpoints tested.")
        print(f"{'=' * 60}")
    finally:
        server.send_signal(signal.SIGTERM)
        server.wait(timeout=5)
        print("Test server stopped.")


if __name__ == "__main__":
    main()
