from pathlib import Path
from gzip import compress
from base64 import b64encode
files={n:b64encode(compress(Path(n).read_bytes(),mtime=0)).decode() for n in ('server.mjs','index.html','login.html')}
Path('nai-vps.py').write_bytes(Path('installer.py').read_text(encoding='utf-8-sig').replace('FILES = {}','FILES = '+repr(files)).encode())
