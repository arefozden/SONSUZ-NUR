from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlsplit
import os
root=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
 def do_GET(self):
  if urlsplit(self.path).path.lower() in ('/sonsuz-nur','/sonsuz-nur/') and urlsplit(self.path).path != '/SONSUZ-NUR/':
   self.send_response(302); self.send_header('Location','/SONSUZ-NUR/'); self.end_headers(); return
  super().do_GET()
 def translate_path(self,path):
  if path.startswith('/SONSUZ-NUR/'): path=path[len('/SONSUZ-NUR'):]
  return super().translate_path(path)
os.chdir(root/'dist')
with ThreadingHTTPServer(('127.0.0.1',4321),Handler) as server:
 print('http://127.0.0.1:4321/SONSUZ-NUR/')
 try: server.serve_forever()
 except KeyboardInterrupt: pass
