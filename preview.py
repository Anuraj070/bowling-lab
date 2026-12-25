"""Local development preview. Serve only the built simulator response."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parent
class Lab(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!='/':
            return self.send_error(404)
        page=(ROOT/'index.template').read_text()
        for tag,src in [('MESH','fusion.json'),('RUNS','runs.json'),('ENGINE','lab.js')]:
            page=page.replace('__'+tag+'__',(ROOT/src).read_text())
        data=page.encode()
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(data)
if __name__=='__main__':
    server=HTTPServer(('127.0.0.1',8767),Lab)
    print('Bowling Lab http://127.0.0.1:8767/',flush=True)
    server.serve_forever()
