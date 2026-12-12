#!/usr/bin/env python3
import os, sys, subprocess, tempfile, platform, json, hashlib, re, argparse, time, secrets, contextlib, socket
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from base64 import b64decode
from gzip import decompress

FILES = {}
ROOT=Path('/opt/nai-transit')
CONF=Path('/etc/nai-transit')
UNIT=Path('/etc/systemd/system/nai-transit.service')
SERVICE="""[Unit]
Description=NovelAI private relay
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=0

[Service]
DynamicUser=yes
StateDirectory=nai-transit
StateDirectoryMode=0700
WorkingDirectory=/opt/nai-transit
Environment=NAI_HOME=/var/lib/nai-transit
LoadCredential=admin:/etc/nai-transit/admin
LoadCredential=wrap:/etc/nai-transit/wrap
{extra}
ExecStart=/opt/nai-transit/node /opt/nai-transit/server.mjs --vps
Restart=always
RestartSec=8
UMask=0077
PrivateTmp=yes
ProtectHome=yes
ProtectSystem=strict
NoNewPrivileges=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectControlGroups=yes

[Install]
WantedBy=multi-user.target
"""
def fetch(url):
    for i in range(3):
        try:
            with urlopen(Request(url,headers={'User-Agent':'nai-transit-installer'}),timeout=90) as r:
                return r.read()
        except OSError:
            if i==2: raise
            time.sleep(2)

def verified(url,digest):
    data=fetch(url)
    if hashlib.sha256(data).hexdigest()!=digest: sys.exit('校验失败 '+url)
    return data

def runtime(tmp,arch):
    base='https://nodejs.org/dist/latest-v24.x/'
    a={'amd64':'x64','arm64':'arm64'}[arch]
    sums=fetch(base+'SHASUMS256.txt').decode().splitlines()
    digest,name=next(x.split() for x in sums if x.endswith('-linux-'+a+'.tar.gz'))
    print('下载并校验',name,flush=True)
    pkg=tmp/name
    pkg.write_bytes(verified(base+name,digest))
    with (tmp/'node').open('wb') as out:
        subprocess.run(['tar','-xOzf',str(pkg),name[:-7]+'/bin/node'],stdout=out,check=True)
    print('下载并校验 cloudflared',flush=True)
    release=json.loads(fetch('https://api.github.com/repos/cloudflare/cloudflared/releases/latest'))
    asset=next(x for x in release['assets'] if x['name']=='cloudflared-linux-'+arch)
    (tmp/'cloudflared').write_bytes(verified(asset['browser_download_url'],asset['digest'].split(':')[1]))
    for f in ['node','cloudflared']:
        (tmp/f).chmod(0o755)
        subprocess.run([str(tmp/f),'--version'],stdout=sys.stderr,check=True)

def atomic(path,content,mode):
    tmp=path.with_suffix('.new')
    tmp.write_bytes(content)
    tmp.chmod(mode)
    tmp.replace(path)

def options():
    parser=argparse.ArgumentParser(description='Non-interactive nai-transit deployment')
    parser.add_argument('--config',help='JSON file, or - for stdin')
    parser.add_argument('--domain',help='Cloudflare hostname, or - for a quick tunnel')
    args=parser.parse_args()
    cfg={}
    if args.config:
        try:
            raw=sys.stdin.buffer.read(65537) if args.config=='-' else Path(args.config).read_bytes()
            if len(raw)>65536:raise ValueError()
            cfg=json.loads(raw.decode('utf-8-sig'))
        except (OSError,ValueError):sys.exit('Invalid configuration file')
        if not isinstance(cfg,dict) or any(k not in ('domain','admin_password','tunnel_token') or not isinstance(v,str) for k,v in cfg.items()):
            sys.exit('Expected JSON strings: domain, admin_password, tunnel_token')
    if args.domain is not None:cfg['domain']=args.domain
    return cfg

def plan(cfg):
    old=(CONF/'domain').read_text().strip() if (CONF/'domain').exists() else ''
    domain=cfg.get('domain',old).strip()
    if domain=='-':domain=''
    if domain and not re.fullmatch(r'[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',domain):
        sys.exit('Invalid Cloudflare hostname')
    token=cfg.get('tunnel_token')
    if token is not None and (not domain or not re.fullmatch(r'[!-~]+',token)):
        sys.exit('Invalid tunnel_token or missing domain')
    if domain and not token and not (CONF/'cloudflare').is_file():
        sys.exit('Named tunnel requires tunnel_token')
    password=cfg.get('admin_password')
    if password is not None and (not 10<=len(password.strip()) or len(password)>256 or '\n' in password or '\r' in password):
        sys.exit('admin_password must contain 10 to 256 characters')
    return domain,token,password

def configure_admin(password):
    path=CONF/'admin'
    initial=CONF/'initial-password'
    if password is None and path.is_file():return 'preserved'
    generated=password is None
    if generated:
        password=secrets.token_urlsafe(32)
        atomic(initial,(password+'\n').encode(),0o600)
    salt=os.urandom(16)
    digest=hashlib.pbkdf2_hmac('sha256',password.encode(),salt,600000)
    atomic(path,json.dumps(dict(salt=salt.hex(),hash=digest.hex())).encode(),0o600)
    if not generated and initial.exists():initial.unlink()
    return 'generated' if generated else 'configured'

def check():
    for i in range(60):
        try:
            with urlopen(Request('http://127.0.0.1:8787/health',headers={'X-Local':'1'}),timeout=2) as r:
                s=json.load(r)
            for path,status in [('/calls',401),('/ai/generate-image',401)]:
                try:urlopen('http://127.0.0.1:8788'+path,None if path=='/calls' else b'{}',timeout=2)
                except HTTPError as e:
                    if e.code!=status:raise
                else:sys.exit('公网入口权限检查失败')
            if s['admin'] and s['tunnel']:
                return s['tunnel']
        except OSError:pass
        time.sleep(1)
    sys.exit('尚未确认隧道连接，请查看 sudo journalctl -u nai-transit -n 40')

def main(cfg):
    if sys.platform!='linux' or os.getuid()!=0 or not Path('/run/systemd/system').exists():
        sys.exit('请在使用 systemd 的 Linux VPS 上运行 sudo -n python3 nai-vps.py')
    domain,token,password=plan(cfg)
    os.umask(0o077)
    arch={'x86_64':'amd64','aarch64':'arm64'}.get(platform.machine())
    if not arch:sys.exit('仅支持 x86_64 和 arm64')
    if int(subprocess.check_output(['systemctl','--version']).split()[1])<247:sys.exit('需要 systemd 247+')
    if not UNIT.exists() and (ROOT.exists() or CONF.exists()) and not (CONF/'novelai').exists() and not (CONF/'admin').exists():
        sys.exit('目标目录已存在，请检查 /opt/nai-transit 和 /etc/nai-transit')
    if not UNIT.exists():
        for port in (8787,8788):
            with socket.socket() as sock:sock.bind(('127.0.0.1',port))
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        runtime(tmp,arch)
        for name,data in FILES.items():
            (tmp/name).write_bytes(decompress(b64decode(data)))
        subprocess.run([str(tmp/'node'),'--check',str(tmp/'server.mjs')],check=True)
        CONF.mkdir(mode=0o700,exist_ok=True)
        extra=''
        if domain:
            if token:atomic(CONF/'cloudflare',token.encode(),0o600)
            extra='LoadCredential=cloudflare:/etc/nai-transit/cloudflare\nEnvironment=PUBLIC_URL=https://'+domain
        admin=configure_admin(password)
        if not (CONF/'wrap').exists():
            atomic(CONF/'wrap',os.urandom(32),0o600)
        if (CONF/'novelai').exists():
            extra+='\nLoadCredential=novelai:/etc/nai-transit/novelai'
        atomic(CONF/'domain',domain.encode(),0o600)
        ROOT.mkdir(exist_ok=True)
        ROOT.chmod(0o755)
        for name in ['node','cloudflared',*FILES]:
            atomic(ROOT/name,(tmp/name).read_bytes(),0o644 if name in FILES else 0o755)
        atomic(UNIT,SERVICE.format(extra=extra).encode(),0o644)
    for cmd in [['daemon-reload'],['enable','nai-transit'],['restart','nai-transit']]:
        subprocess.run(['systemctl','--no-ask-password',*cmd],check=True)
    result=dict(status='ok',url=check(),admin=admin,tunnel='named' if domain else 'quick')
    if (CONF/'initial-password').is_file():result['password_file']=str(CONF/'initial-password')
    return result

if __name__=='__main__':
    cfg=options()
    with contextlib.redirect_stdout(sys.stderr):
        result=main(cfg)
    print(json.dumps(result))
