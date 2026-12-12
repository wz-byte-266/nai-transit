"""Offline installer regression tests. No network, SSH or systemd needed."""
import json, tempfile, hashlib, subprocess, sys, runpy, gzip, base64
from pathlib import Path
from unittest.mock import patch
import unittest
import installer as app

class Deployment(unittest.TestCase):
    def test_settings(self):
        with tempfile.TemporaryDirectory() as d, patch.object(app,'CONF',Path(d)):
            path=Path(d)
            self.assertEqual(app.plan({}),('',None,None))
            self.assertEqual(app.configure_admin(None),'generated')
            secret=(path/'initial-password').read_text().strip()
            old=(path/'admin').read_bytes()
            saved=json.loads(old)
            self.assertEqual(saved['hash'],hashlib.pbkdf2_hmac('sha256',secret.encode(),bytes.fromhex(saved['salt']),600000).hex())
            self.assertEqual(app.configure_admin(None),'preserved')
            self.assertEqual(old,(path/'admin').read_bytes())
            self.assertEqual(app.configure_admin('replacement-test'),'configured')
            self.assertFalse((path/'initial-password').exists())
            self.assertNotEqual(old,(path/'admin').read_bytes())
            for cfg in [{'admin_password':'short'},{'domain':'bad/name'},{'domain':'example.org'},{'tunnel_token':'test'}]:
                with self.assertRaises(SystemExit):app.plan(cfg)
            (path/'domain').write_text('api.example.org')
            (path/'cloudflare').write_text('test')
            self.assertEqual(app.plan({}),('api.example.org',None,None))
            self.assertEqual(app.plan({'domain':'-'}),('',None,None))

    def test_no_prompt(self):
        for arg,data in [([],b''),(['--config','-'],b'{"invalid":"do-not-log"}')]:
            if not arg and sys.platform=='linux':continue
            proc=subprocess.run([sys.executable,'nai-vps.py',*arg],input=data,capture_output=True,timeout=5)
            self.assertNotEqual(proc.returncode,0)
            self.assertNotIn(b'do-not-log',proc.stdout+proc.stderr)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'deploy.json'
            path.write_text('{"domain":"api.example.org","tunnel_token":"test"}')
            with patch.object(sys,'argv',['nai-vps.py','--config',str(path)]):
                self.assertEqual(app.plan(app.options()),('api.example.org','test',None))

    def test_bundle(self):
        files=runpy.run_path('nai-vps.py')['FILES']
        self.assertEqual(set(files),{'server.mjs','login.html','index.html'})
        for name,data in files.items():
            self.assertEqual(gzip.decompress(base64.b64decode(data)).decode().replace('\r\n','\n'),Path(name).read_text(encoding='utf8'))

if __name__=='__main__':unittest.main()
