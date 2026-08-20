import http.server
import socketserver
import os
import sys

PORT = 8000
DIRECTORY = os.path.dirname(os.path.abspath(__file__))

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

if __name__ == "__main__":
    handler = Handler
    with socketserver.TCPServer(("", PORT), handler) as httpd:
        print(f"SAMVADZONE Platform running at http://localhost:{PORT}")
        httpd.serve_forever()
