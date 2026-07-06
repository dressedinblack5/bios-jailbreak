#!/usr/bin/env python3
"""Minimal HTTP server replacing the dead CGI approach."""
import http.server
import urllib.parse
from desbloqueoNetbook import createKeyUnblock, checkMAC

FORM = """Content-type: text/html; charset=utf-8

<!DOCTYPE html PUBLIC "-//W3C//DTD HTML 4.01//EN">
<html>
<head>
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<meta http-equiv="X-UA-Compatible" content="IE=edge,chrome=1">
<meta name="HandheldFriendly" content="true">
<title>Instituto de Formación Docente Contínua - Villa Mercedes</title></head>
<body>
  <h3> Generaci&oacute;n de c&oacute;digo de desbloqueo para netbooks </h3>
  <form method="post">
    <p>ID de Hardware: <input type="text" name="hwid" placeholder="Ejemplo: 7427EA95FD92"/></p>
    <p>Marca de arranque (Boot tick): <input type="text" name="btick" placeholder="Ejemplo: 2"/></p>
    <input type="submit" value="Aceptar">
  </form>
</body>
</html>"""

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(FORM.encode("utf-8"))

    def do_POST(self):
        length = int(self.headers.get("Content-length", 0))
        body = self.rfile.read(length).decode("utf-8")
        params = urllib.parse.parse_qs(body)
        hwid = params.get("hwid", [""])[0]
        btick = params.get("btick", [""])[0]
        try:
            resultado = createKeyUnblock(checkMAC(hwid), btick.upper())
            self.send_response(200)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(resultado.encode("utf-8"))
        except ValueError as e:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(str(e).encode("utf-8"))

if __name__ == "__main__":
    server = http.server.HTTPServer(("0.0.0.0", 8080), Handler)
    print("Serving on http://localhost:8080")
    server.serve_forever()
