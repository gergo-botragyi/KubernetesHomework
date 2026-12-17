import logging
import os
import socket
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from flask import Flask, jsonify, request

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("app")

app = Flask(__name__)

def is_prime(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True

@app.route("/api/message")
def message():
    return jsonify(message="Hello from Python app, BIIRS0! This message is modified!", application="Kubernetes homework BIIRS0")

@app.route("/api/info")
def info():
    return jsonify(hostname=socket.gethostname(), version="1.0")

@app.route("/api/compute")
def compute():
    seconds = min(float(request.args.get("seconds", 5)), 15)
    start = time.monotonic()
    count = 0
    n = 2
    while time.monotonic() - start < seconds:
        if is_prime(n):
            count += 1
        n += 1
    return jsonify(
        hostname=socket.gethostname(),
        execution_time=round(time.monotonic() - start, 2),
        calculation="prime numbers",
        result=count,
    )

@app.route("/health")
def health():
    return "ok", 200

def send_request(url, duration):
    try:
        r = requests.get(f"{url}/api/compute", params={"seconds": duration}, timeout=duration + 15)
        log.info("HTTP %d: %s", r.status_code, r.json())
    except Exception as e:
        log.error("Request failed: %s", e)

def run_load_generator():
    url = os.environ["BACKEND_URL"]
    interval = float(os.environ["REQUEST_INTERVAL"])
    duration = float(os.environ["COMPUTE_DURATION"])
    concurrency = int(os.environ["CONCURRENT_REQUESTS"])
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        while True:
            for f in [pool.submit(send_request, url, duration) for _ in range(concurrency)]:
                f.result()
            time.sleep(interval)

if __name__ == "__main__":
    if os.environ.get("APP_MODE", "server") == "load-generator":
        run_load_generator()
    else:
        app.run(host="0.0.0.0", port=5000)