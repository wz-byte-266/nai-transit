# VPS 无交互部署

推荐 Debian 12 或 Ubuntu 24.04，支持 amd64 和 arm64。需要 systemd 247+、Python 3、tar、gzip 和 CA 证书。服务器需要访问 Node.js、GitHub、NovelAI 和 Cloudflare，并允许出站 7844。无需开放入站 8787 和 8788。

## Agent 执行方式

在 Windows 项目目录或解压后的部署包中，指定已有 SSH 别名或 user@host。端口和私钥可省略，默认读取 SSH 配置。也可以设置 NAI_SSH_TARGET、NAI_SSH_PORT、NAI_SSH_IDENTITY、NAI_DEPLOY_CONFIG 后执行 deploy.bat。

    .\deploy.bat -Target root@vps.example.com -Port 22

脚本使用 SSH 密钥或 ssh-agent，需要已验证并记录的主机公钥，以及 root 或可用 sudo -n 的账户。连接失败直接退出。脚本通过 SCP 上传安装器，通过 SSH 标准输入发送配置，退出时清理远端临时脚本。

如果 Agent 已登录 VPS，只需上传 nai-vps.py 后执行以下命令。root 可省略 sudo -n。

    sudo -n python3 nai-vps.py

首次默认生成随机管理员密码并创建 Cloudflare 快速隧道。升级复用现有凭据、历史库和域名设置。快速隧道每次重启后地址会变化。安装会重启服务并清除登录会话。

退出码为 0 表示本机服务、未登录访问限制和隧道注册已通过检查。标准输出为一行 JSON，进度和错误走标准错误。Agent 应读取 url 字段，并从外部检查 HTTPS 根路径返回管理员登录页、未登录访问 /calls 返回 401。失败时检查 sudo -n journalctl -u nai-transit -n 40 --no-pager。不要把密码或令牌写入日志、聊天和 Git。

    {"status":"ok","url":"https://example.trycloudflare.com","admin":"generated","tunnel":"quick","password_file":"/etc/nai-transit/initial-password"}

首次自动生成的密码保存在 VPS 上仅 root 可读的 /etc/nai-transit/initial-password。请在私人终端查看并存入密码管理器，保存后可以删除该文件。登录校验使用 /etc/nai-transit/admin 中的加盐哈希。忘记密码时用下方配置指定新密码后重跑即可，安装器会清除旧初始密码文件。

## 可选配置

配置文件使用 UTF-8 JSON。以下字段均可省略。请放在仓库外并限制文件读取权限。

- admin_password 指定 10 至 256 个字符的管理员密码。未指定时保留现有密码，首次部署自动生成。
- domain 填写固定域名，不含协议。使用 - 切回快速隧道。首次使用固定域名时需在 Cloudflare 创建远程管理的 Tunnel，将专用域名指向 http://127.0.0.1:8788，切勿将 8787 暴露到公网。
- tunnel_token 填写该 Tunnel 的令牌。升级时省略即可沿用原令牌。

Windows 使用本地配置文件，或在 VPS 通过文件或标准输入传递配置。

    .\deploy.bat -Target my-vps -Config C:\private\deploy.json
    sudo -n python3 nai-vps.py --config /root/deploy.json
    sudo -n python3 nai-vps.py --config - < /private/deploy.json

## 使用

直接打开输出的 HTTPS 地址，输入管理员密码。登录有效期 12 小时。首次登录点击「配置 NAI 原始 Key」保存令牌，再点击「复制中转 Key」。客户端绘图路径为 /ai/generate-image，Authorization 请求头填 Bearer 加空格和中转 Key。Cloudflare 会终止公网 HTTPS，请求内容会经过 Cloudflare。

## 运维

    sudo -n systemctl status nai-transit --no-pager
    sudo -n systemctl restart nai-transit
    sudo -n systemctl disable --now nai-transit

更新前建议停服备份 /var/lib/nai-transit/data/ 和 /etc/nai-transit/。原始 Key 密文为 token.enc，AES-256-GCM 解密密钥在 /etc/nai-transit/wrap。旧版本的 /etc/nai-transit/novelai 明文文件如存在会保留，仅在没有前端配置时使用。历史请求和中转 Key 未加密，请保护服务器和备份。

修改源码后执行 python build.py 重新生成安装器，使用 python test_deploy.py 验证配置逻辑与包内文件。
