"""Test script that starts its own server and hits all endpoints."""

import json
import signal
import subprocess
import sys
import time

import httpx

PORT = 8001
BASE = f"http://localhost:{PORT}"

ENDPOINTS = [
    ("GET", "/"),
    ("GET", "/lights"),
]


def start_server() -> subprocess.Popen:
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    # Wait for server to be ready
    for _ in range(30):
        try:
            httpx.get(f"{BASE}/", timeout=1)
            return proc
        except httpx.ConnectError:
            time.sleep(0.5)

    proc.kill()
    raise RuntimeError("Server failed to start")


def test_endpoint(client: httpx.Client, method: str, path: str) -> None:
    url = f"{BASE}{path}"
    print(f"\n{'=' * 60}")
    print(f"  {method} {path}")
    print(f"{'=' * 60}")

    try:
        resp = client.request(method, url, timeout=30)
        print(f"  Status: {resp.status_code}")

        content_type = resp.headers.get("content-type", "")
        if "json" in content_type:
            data = resp.json()
            print(f"  Response:\n{json.dumps(data, indent=2)}")
        elif "html" in content_type:
            # Just confirm HTML was returned
            print(f"  Response: HTML page ({len(resp.text)} chars)")
            # Show the endpoint table from HTML
            if "<tr>" in resp.text:
                print("  Endpoints listed in HTML:")
                for line in resp.text.split("\n"):
                    if "<code>/" in line and "href" in line:
                        # Extract path from the link
                        start = line.index('href="') + 6
                        end = line.index('"', start)
                        print(f"    - {line[start:end]}")
        else:
            print(f"  Response: {resp.text[:500]}")

        if resp.status_code != 200:
            print(f"  FAIL: Expected 200, got {resp.status_code}")
        else:
            print(f"  OK")

    except Exception as e:
        print(f"  ERROR: {e}")


def main():
    print("Starting test server on port", PORT)
    server = start_server()
    print("Server started.\n")

    try:
        with httpx.Client() as client:
            for method, path in ENDPOINTS:
                test_endpoint(client, method, path)

        print(f"\n{'=' * 60}")
        print(f"  Done. All endpoints tested.")
        print(f"{'=' * 60}")
    finally:
        server.send_signal(signal.SIGTERM)
        server.wait(timeout=5)
        print("Test server stopped.")


if __name__ == "__main__":
    main()
