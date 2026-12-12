#!/usr/bin/env python3
import os, sys, subprocess, tempfile, platform, json, hashlib, re, getpass, time, shutil, socket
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
        subprocess.run([str(tmp/f),'--version'],check=True)

def secret(name,prompt):
    path=CONF/name
    value=getpass.getpass(prompt+('（留空保留）' if path.is_file() else '')+' ')
    value=value.strip()
    if not value and path.is_file():return
    if not re.fullmatch(r'[!-~]+',value):sys.exit('令牌不能为空或包含空格')
    atomic(path,value.encode(),0o600)

def atomic(path,content,mode):
    tmp=path.with_suffix('.new')
    tmp.write_bytes(content)
    tmp.chmod(mode)
    tmp.replace(path)

def configure_admin():
    path=CONF/'admin'
    while True:
        password=getpass.getpass('控制台管理员密码（至少 10 个字符'+('，留空保留当前密码' if path.exists() else '')+'） ')
        if not password and path.exists():return
        if not 10<=len(password.strip())<=256:
            print('请设置 10 到 256 个字符的密码')
            continue
        if password!=getpass.getpass('再次输入密码 '):
            print('两次密码不一致')
            continue
        salt=os.urandom(16)
        digest=hashlib.pbkdf2_hmac('sha256',password.encode(),salt,600000)
        atomic(path,json.dumps(dict(salt=salt.hex(),hash=digest.hex())).encode(),0o600)
        return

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
                print('打开以下 HTTPS 地址，使用管理员密码登录并配置原始 Key',s['tunnel'])
                return
        except OSError:pass
        time.sleep(1)
    sys.exit('尚未确认隧道连接，请查看 sudo journalctl -u nai-transit -n 40')

def main():
    if sys.platform!='linux' or os.getuid()!=0 or not Path('/run/systemd/system').exists():
        sys.exit('请在使用 systemd 的 Linux VPS 上运行 sudo python3 nai-vps.py')
    if not sys.stdin.isatty():sys.exit('请在交互式 SSH 终端运行')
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
        old=(CONF/'domain').read_text() if (CONF/'domain').exists() else ''
        domain=input('已有 Cloudflare 隧道的域名（默认 '+(old or '临时隧道')+'，输入 - 切换临时隧道） ').strip() or old
        if domain=='-':domain=''
        extra=''
        if domain:
            if not re.fullmatch(r'[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',domain):sys.exit('请只填写域名')
            print('请将该域名的 Cloudflare Tunnel 服务设为 http://127.0.0.1:8788')
            secret('cloudflare','Cloudflare Tunnel Token')
            extra='LoadCredential=cloudflare:/etc/nai-transit/cloudflare\nEnvironment=PUBLIC_URL=https://'+domain
        configure_admin()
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
        subprocess.run(['systemctl',*cmd],check=True)
    check()

if __name__=='__main__':main()

