from socketserver import ThreadingMixIn
from wsgiref.simple_server import make_server, WSGIServer
from soap.soap_service import wsgi_app
from config.settings import SOAP_HOST, SOAP_PORT


class ThreadingWSGIServer(ThreadingMixIn, WSGIServer):
    # Cada request SOAP se atiende en un hilo distinto.
    daemon_threads = True

if __name__ == "__main__":
    print(f"🧼 Servidor SOAP concurrente corriendo en http://{SOAP_HOST}:{SOAP_PORT}")
    server = make_server(SOAP_HOST, SOAP_PORT, wsgi_app, server_class=ThreadingWSGIServer)
    server.serve_forever()