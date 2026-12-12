# NovelAI 个人中转站

推荐使用单人管理的 Debian 12 或 Ubuntu 24.04 VPS，支持 amd64 和 arm64。需要 systemd、Python 3、tar、gzip、CA 证书和 root 或 sudo 权限。无需 Docker，无需开放 8787 和 8788。服务器需要能下载 Node.js 和 GitHub 发布文件，能访问 NovelAI、Cloudflare 以及出站 7844 端口。

## 安装

Windows 双击 deploy.bat，输入 SSH 登录目标（如 root@example.com）和端口。首次连接时核对主机指纹。脚本通过 scp 上传 nai-vps.py 并通过 SSH 执行。也可以只上传 nai-vps.py，在其目录中运行以下命令。

    sudo python3 nai-vps.py

域名留空使用临时隧道，服务重启后地址会变化。固定地址需要先在 Cloudflare 创建远程管理的 Tunnel，将专用域名的服务配置成 http://127.0.0.1:8788，然后按提示填写域名和 Tunnel Token。切勿将 8787 接入隧道。首次安装或从旧版升级时，请设置至少 10 个字符的管理员密码。以后重新运行安装程序可以更换密码，留空保留原密码。安装完成后登录管理页，点击「配置 NAI 原始 Key」，粘贴令牌并保存。更换后下次调用立即生效。

## 使用

部署完成后直接打开输出的 HTTPS 根地址，输入管理员密码。控制台登录有效期为 12 小时，可随时退出。点击公网地址和复制中转 Key，分别填入客户端。绘图路径为 /ai/generate-image。客户端使用 Authorization 请求头，格式为 Bearer 加空格加中转 Key。Cloudflare 会终止公网 HTTPS，请求内容会经过 Cloudflare。

关闭 SSH 不影响中转。也可通过 SSH 访问本机管理端，在个人电脑执行以下命令后打开 http://127.0.0.1:18787 并登录。请替换用户名和地址。自定义 SSH 端口可添加 -p 端口号。

    ssh -N -L 127.0.0.1:18787:127.0.0.1:8787 用户名@VPS地址

## 运维

    sudo systemctl status nai-transit
    sudo journalctl -u nai-transit -n 50
    sudo systemctl restart nai-transit
    sudo systemctl disable --now nai-transit

重跑安装可更新程序、替换令牌或切换隧道。默认保留历史记录和中转 Key。更新前建议先停止服务并备份 /var/lib/nai-transit/data/ 下的 history.sqlite 和 relay.key。管理页保存的令牌使用 AES-256-GCM 加密，密文位于 /var/lib/nai-transit/data/token.enc，解密密钥通过 systemd 从 /etc/nai-transit/wrap 加载。备份时请分别保护这两个文件。旧版 /etc/nai-transit/novelai 明文文件如存在会保留，仅在没有前端配置时使用。历史请求和中转 Key 也未加密，请保护服务器和备份。管理员密码以加盐哈希保存在 /etc/nai-transit/admin。忘记密码可重新运行安装包设置新密码。

修改源码后执行 python build.py 重新打包。运行 node test.mjs 、node test-vps.mjs 和 node test-token.mjs 进行模拟测试。


