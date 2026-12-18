"""Count the bytes a client and a TypeDB server exchange: a plain TCP proxy, for measurement only.

    with ByteProxy("127.0.0.1", 1738) as p:      # listens on 127.0.0.1:<p.port>
        ... connect the driver to f"127.0.0.1:{p.port}" ...
        p.reset(); ... ; p.sent, p.received      # bytes to the server, bytes from it

Counts what crosses the connection (gRPC framing and TLS-less HTTP/2 included), which is what a deployment pays.
Listens on 127.0.0.1 only."""
import socket
import threading


class ByteProxy:
    def __init__(self, host, port):
        self.target = (host, port)
        self.sent = self.received = 0
        self._lock = threading.Lock()
        self._server = socket.create_server(("127.0.0.1", 0))
        self.port = self._server.getsockname()[1]
        self._stop = False

    def reset(self):
        with self._lock:
            self.sent = self.received = 0

    def _pump(self, src, dst, upstream):
        try:
            while True:
                data = src.recv(65536)
                if not data:
                    break
                with self._lock:
                    if upstream:
                        self.sent += len(data)
                    else:
                        self.received += len(data)
                dst.sendall(data)
        except OSError:
            pass
        finally:
            for s in (src, dst):
                try:
                    s.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

    def _accept(self):
        while not self._stop:
            try:
                client, _ = self._server.accept()
            except OSError:
                return
            server = socket.create_connection(self.target)
            for s in (client, server):
                s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            threading.Thread(target=self._pump, args=(client, server, True), daemon=True).start()
            threading.Thread(target=self._pump, args=(server, client, False), daemon=True).start()

    def __enter__(self):
        threading.Thread(target=self._accept, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self._stop = True
        self._server.close()
