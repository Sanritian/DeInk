# 公网部署说明（Nginx 反向代理 + HTTPS）

应用本身只监听 `127.0.0.1:8091`，由宿主机 Nginx 对外提供 HTTPS。

## 1. 服务器准备

- 安装 Docker 与 Docker Compose 插件。
- 安装 Nginx（或已有反代）。
- 准备域名，解析 A 记录到服务器公网 IP。

## 2. 拉取代码与配置

```bash
git clone <你的仓库地址> deink && cd deink
cp .env.example .env
```

编辑 `.env`：

```env
TENCENTCLOUD_SECRET_ID=...
TENCENTCLOUD_SECRET_KEY=...
TENCENTCLOUD_REGION=ap-guangzhou
PAPER_CLEANER_DEFAULT_ADMIN_PHONE=13800000000
PAPER_CLEANER_COOKIE_SECURE=true   # 启用 HTTPS 后必须为 true，否则无法登录
```

`.env`、`data/` 已加入 `.gitignore`，不会入库。

## 3. 启动服务

```bash
docker compose up -d --build
```

验证仅本机可访问：

```bash
curl -s http://127.0.0.1:8091/api/health
```

首次启动后打开首页会进入「首次部署 · 创建管理员」页面，填写管理员用户名、手机号和密码即可创建并自动登录；创建完成后该入口自动关闭。也可用下方命令行方式添加管理员。

建议登录后在网页端管理账号：管理员登录首页后，顶部会出现「后台」入口（`/admin`），可新增/编辑/停用/删除用户、重置密码、查看全部任务与存储统计。也可用命令：

```bash
docker exec -it paper-cleaner python -m app.auth add-user <用户名> <手机号> <密码> [admin|user]
docker exec -it paper-cleaner python -m app.auth set-password <手机号> <新密码>
docker exec -it paper-cleaner python -m app.auth list-users
```

只有 `role=admin` 的账号能进入后台；系统始终保留至少一个可用的管理员。

外部程序调用使用 API Key：在后台「外部调用密钥」生成，可设置每日调用上限（0 为不限），请求头带 `Authorization: Bearer dink_...`，完整接口说明见仓库 `docs/api.md`。

## 4. 配置 Nginx 与证书

参考 `deploy/nginx.conf.example`，将 `paper.example.com` 换成你的域名，放到 `/etc/nginx/conf.d/`。

用 certbot 申请证书：

```bash
sudo certbot --nginx -d paper.example.com
sudo nginx -t && sudo systemctl reload nginx
```

注意：`docker-compose.yml` 中已把应用端口绑定在 `127.0.0.1:8091`，不要在云安全组/防火墙对外开放 8091，只开放 80/443。

## 5. 验证

- `https://paper.example.com/api/health` 返回 `{"ok":true,"tencent_configured":true}`
- 打开首页，用管理员账号登录并上传一张试卷图片，确认清痕流程可用。

## 6. 更新与备份

更新：

```bash
git pull
docker compose up -d --build
```

备份 `data/` 目录（包含用户、任务、导出结果）。默认保留天数由 `PAPER_CLEANER_JOB_RETENTION_DAYS` 控制。
