# nai-transit

个人使用的 NovelAI API 中转站，支持独立中转 Key、完整请求归档、搜索、分类和命名。

## 快速开始

- VPS 部署请看 [部署说明](VPS.md)，也可以下载 [部署包](nai-vps.zip) 解压后运行 `.\deploy.bat -Target 用户名@服务器地址`。Agent 可通过已配置的 SSH 密钥无交互部署。
- Windows 本地使用需要 Node.js 24。运行 start.bat，打开 http://127.0.0.1:8787，点击「配置 NAI 原始 Key」，再复制中转 Key 给客户端。
- 本地可选的 Cloudflare 隧道依赖 data/cloudflared.exe，程序会检查文件哈希。仓库不包含该二进制文件。

VPS 首次部署默认生成管理员密码并保存到服务器的 /etc/nai-transit/initial-password，打开 Cloudflare HTTPS 地址登录后即可配置原始 Key。Windows 本机版可运行 setup-admin.bat 设置密码并重启服务，未设置时只允许本机管理。不要将管理端口直接暴露到公网。data 目录保存私人请求和凭据，请勿提交。

客户端使用 Authorization 请求头，值为 Bearer 加空格和中转 Key。绘图接口为 POST /ai/generate-image。
