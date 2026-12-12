#!/usr/bin/env python3
import os, sys, subprocess, tempfile, platform, json, hashlib, re, getpass, time, shutil, socket
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from base64 import b64decode
from gzip import decompress

FILES = {'server.mjs': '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', 'index.html': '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'}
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

def check():
    for i in range(60):
        try:
            with urlopen(Request('http://127.0.0.1:8787/settings',headers={'X-Local':'1'}),timeout=2) as r:
                s=json.load(r)
            for path,status in [('/calls',404),('/ai/generate-image',401)]:
                try:urlopen('http://127.0.0.1:8788'+path,b'{}',timeout=2)
                except HTTPError as e:
                    if e.code!=status:raise
                else:sys.exit('公网入口权限检查失败')
            if s['tunnel']:
                print('隧道已连接，API 地址',s['tunnel'])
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
    if not UNIT.exists() and (ROOT.exists() or CONF.exists()) and not (CONF/'novelai').exists():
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
    print('在个人电脑执行 ssh -N -L 127.0.0.1:8787:127.0.0.1:8787 用户名@VPS地址')
    print('打开 http://127.0.0.1:8787 配置 NovelAI 原始 Key 并复制中转 Key')
    check()

if __name__=='__main__':main()

