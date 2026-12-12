#!/usr/bin/env python3
import os, sys, subprocess, tempfile, platform, json, hashlib, re, argparse, time, secrets, contextlib, socket
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from base64 import b64decode
from gzip import decompress

FILES = {'server.mjs': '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', 'index.html': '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', 'login.html': 'H4sIAAAAAAACCm1Vz2/jRBS+W+J/mHWFnKDYidsm2zp2JLQcAEEXqXuA48Qzjoe1Pd6ZcdKs5QMCKg60W7Ra8eOAAG1FD6gFhHalQheJ/yVNOPEv8Gyn21J6iON58+a9933zvWf3FuG+mqYUhSqOBm75RBFORp7+MDTvbOkDN6YKIz/EQlLl6ZkKzI0La4Jj6uljRicpF0pHPk8UTcBrwogKPULHzKdmtWghljDFcGRKH0fUs/WB5iqmIjqYH38/P9idffHV/OvfZ2dP0F/P0eyHo/lPp267dtBcqabl/2v5kO+Ykj1kycgZckGoMMFSDDmZ5jEWI5Y4nf4Q+/dHgmcJcVaCXtANOn2fR1w4K/bmGl3r9gMo07G76U7btnpITqWisZmxlv4u8wWXPFDoA/wmZXpL4kSakgoW9AmTaYSnzkgw0oc3AMbgnHR8QExFP2aJGVI2CiF0p0PGYaEFXMT5lWomIZzoV3Q44N5Y2+ykO63N1fGk2U8xISWqtfV0p19Dc+x0B0keMYJWCKXrhCw3TIEJy6Rjb1S+wEiICZ84HVSCQuvlY8XuAtZexy80GeMoyiOqoExTptgv81g2jS9o6XZv93qkCO28ZKbklzqrEKS/pNSGMlEHrUJphcaSNFOtYaYUT/ILUoYR9+/XvLIkBL7UEiZQ8epLbPbqjdj8IekR+xq2zZfpTcVTZ6NMvUx69X7t293u+sYSSM2vnwkJi5Sz+l4ug5R8FXUQByrHw4iSnJeEqKlj9Yo0XxKCyfrGanABf6NC3yk0t73UoVve7MCtiB3UWi1Vu8XHNHr9LXT+6GD+9HRxsjc7fQxnKi83tK8L3W2DTXMjPKQRgoienmIpJ0CDfuk6O9mdf/eR2668wLuiHzFyxRmV/Xt1jTPFfR6ncOVgBz4ESNS83K/UG/II6Pb0xcnzxYvHs08P//74aH726/mXzxbHL+Znx/NvPqlz60jQBxkTlFSBA+5nEgqpeRzUUM73f5x99mz26Ge3vbS7KRIc+lyHZofRMHDbKfwq3qCdfcFSNdBgXkhVQo89GENZDGVaDzIqpts0or7iomGUm0azNVSJV75e366zgUMsRzc6pEaz6kMLUmXDmCkPy2niI+oNcg1RKxV0DGnfoAHOItVoaghSWRfq8JTIqIYguKXojrqznG+GoSElphAA1RCEhyeYARSq/LBhtCMOwjFaOUzJkBPHeO/u9j2jFVIMlEsnN9433+EwBg3HsI2WsQxr3oN7BBNO04j5WDGetD+UgK5olQPOeXv77pYllYBWYsG0kV9cqHMT7konRtMa4yijRbMAYIgFjVvC4veb+XVAdfXCKtM1mn1BVSaSAo5AX1eFWIJWqgFsQCgqwOqH/wtjLP789nz/cPb0l8Vvh//88Tloa360NzvYn+3uLU6eGBAxYAm0wzT/D8sBjiQttKrDamlAb5Tfo1e0fwFBpunXoQYAAA=='}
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
