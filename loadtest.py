#!/usr/bin/env python3
"""Sends many requests to a lab's site through the gateway, to watch autoscale.py and the gateway at work.

  python loadtest.py                         20 workers for 90 s on https://demo.localhost/documents
  python loadtest.py --workers 40 --seconds 120 --path /documents

Each worker sends one request after another over HTTPS to 127.0.0.1:443 (the gateway), with the lab's name, and checks
the certificate against the lab's own authority (secrets/gateway_ca.crt), like a browser that trusts it.
The default page, /documents, makes every front ask a back, which reads the lab's database: the whole chain works.
It writes nothing (the home page / would count a visit per request in the lab's database).
"""
import argparse
import http.client
import pathlib
import socket
import ssl
import threading
import time

LAB_DIR = pathlib.Path(__file__).resolve().parent


def instance_host(lab):
    path = LAB_DIR / "repos" / "deploy" / "clients" / lab / "instance.yml"
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("host:"):
            return line.split(":", 1)[1].split("#", 1)[0].strip()
    raise SystemExit(f"no host in {path}")


class GatewayConnection(http.client.HTTPSConnection):
    """HTTPS to the gateway at 127.0.0.1:443, presenting the site's name (SNI and Host), like a browser would."""

    def connect(self):
        sock = socket.create_connection(("127.0.0.1", 443), timeout=self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


def worker(host, path, deadline, context, counts, lock):
    conn = None
    while time.time() < deadline:
        try:
            if conn is None:
                conn = GatewayConnection(host, context=context, timeout=10)
            conn.request("GET", path, headers={"Host": host})
            response = conn.getresponse()
            response.read()
            key = response.status
        except Exception as error:  # a refused or cut connection counts as an error, then a new connection is made
            key = type(error).__name__
            conn = None
        with lock:
            counts[key] = counts.get(key, 0) + 1


def main():
    parser = argparse.ArgumentParser(description="Load a lab's site through the gateway.")
    parser.add_argument("--lab", default="demo")
    parser.add_argument("--path", default="/documents")
    parser.add_argument("--workers", type=int, default=20)
    parser.add_argument("--seconds", type=int, default=90)
    args = parser.parse_args()

    host = instance_host(args.lab)
    context = ssl.create_default_context(cafile=str(LAB_DIR / "secrets" / "gateway_ca.crt"))
    counts, lock = {}, threading.Lock()
    deadline = time.time() + args.seconds
    threads = [threading.Thread(target=worker, args=(host, args.path, deadline, context, counts, lock), daemon=True)
               for _ in range(args.workers)]
    print(f"{args.workers} workers on https://{host}{args.path} for {args.seconds}s")
    for thread in threads:
        thread.start()
    done = 0
    started = time.time()
    while any(thread.is_alive() for thread in threads):
        time.sleep(10)
        with lock:
            total = sum(counts.values())
            summary = ", ".join(f"{key}: {value}" for key, value in sorted(counts.items(), key=str))
        print(f"{time.strftime('%H:%M:%S')}  {(total - done) / 10:6.1f} requests/s   (so far {summary})")
        done = total
    print(f"done: {done} requests in {time.time() - started:.0f}s")


if __name__ == "__main__":
    main()
