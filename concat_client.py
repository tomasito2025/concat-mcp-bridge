import json
import socket
import itertools


class Concat:
    def __init__(self, host="127.0.0.1", port=7420, token="", on_event=None):
        self.sock = socket.create_connection((host, port))
        self.reader = self.sock.makefile("r", encoding="utf-8")
        self.ids = itertools.count(1)
        self.on_event = on_event or (lambda e: None)
        self._send({"jsonrpc": "2.0", "id": 0, "method": "auth", "params": {"token": token}})
        self._wait(0)

    def call(self, method, **params):
        rid = next(self.ids)
        self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        return self._wait(rid)

    def wait_for_job(self, job):
        while True:
            msg = self._read()
            if "id" in msg:
                continue
            self.on_event(msg)
            if msg["params"].get("job") == job and msg["method"] in ("export.done", "export.failed"):
                return msg

    def _send(self, obj):
        self.sock.sendall((json.dumps(obj) + "\n").encode("utf-8"))

    def _read(self):
        line = self.reader.readline()
        if not line:
            raise ConnectionError("El servidor cerro la conexion")
        return json.loads(line)

    def _wait(self, rid):
        while True:
            msg = self._read()
            if "id" not in msg:
                self.on_event(msg)
                continue
            if msg["id"] != rid:
                continue
            if "error" in msg:
                raise RuntimeError(f'{msg["error"]["data"]["code"]}: {msg["error"]["message"]}')
            return msg["result"]
