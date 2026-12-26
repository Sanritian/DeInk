# DeInk

DeInk 是一个用于清理试卷做题痕迹、按题重新组卷的 Web 服务。上传 PDF 或多张试卷图片后，自动去除手写笔迹，可按题切分、手动调整题目框，并导出整卷或专项练习 PDF。

- 前端：原生 HTML / CSS / JavaScript，适配手机 H5
- 后端：FastAPI + Uvicorn
- 存储：本地文件系统（`data/`）

## 核心流程

1. 上传一份 PDF 或多张试卷图片作为同一个任务。
2. 选择清痕引擎（腾讯云手写擦除 / 百度智能云文档去手写）自动去除手写痕迹。
3. 预览、打印或下载整卷；也可先识别题目区域，再按题导出。
4. 识别后可手动新增、删除、合并题目框，或使用橡皮擦补擦残留笔迹。
5. 导出 PDF 及每页长图 PNG。

## 功能特性

### 清痕与切题

- 支持腾讯云 `EraseHandwrittenImageOCR`、百度智能云文档去手写 V2，以及腾讯云 `QuestionSplitOCR`、百度智能云试卷切题识别。
- 清痕与切题引擎可分别在后台切换，并配置各自的细调参数。
- 按页执行：单页失败不影响其他页，可对失败页单独重试清痕或重试识别。
- 题目识别结果会缓存复用，已识别页面不重复调用云 API、不重复扣次；整卷预览打印无需识别。
- 题目框支持手动新增、删除、合并，修改会保存到任务。
- 支持手动橡皮擦：涂抹残留笔迹后提交擦除，支持放大、移动画面做精细擦除，也可一键恢复自动清痕结果。
- 图片上传时自动提取纸张边界并校正透视，识别不可靠时退回轻量裁边和小角度转正（可关闭）。
- PDF 导出保留清痕图细节和原始像素，不强制提白或压缩为低分辨率位图。

### 导出

- 支持整卷预览、打印、下载。
- 支持选择部分题目导出错题或专项重练 PDF。
- 导出时同步生成每页长图 PNG，可逐页下载。
- PDF 预览与下载使用短期签名链接，方便移动端跨浏览器打开。

### 账号与次数

- 支持公开注册、手机号 + 密码登录，首次部署时在页面创建管理员。
- 新用户注册赠送次数（默认 10 次，后台可调）；清痕与识别共用次数，按成功页数每次扣 1 次，失败不扣，缓存复用不扣，管理员不限次。
- 支持发卡网卡密购买：工作台跳转购买链接并兑换卡密；后台可批量生成、复制、导出卡密。
- 历史任务按用户隔离，可删除自己的历史任务。
- 定时清理过期任务和日志。

### 管理后台

管理员访问 `/admin`（或首页点击「后台」），包含以下视图：

- **概览**：用户、任务等统计信息。
- **用户与次数**：新增、编辑、停用、删除用户、重置密码，手动调整用户次数，查看次数流水。
- **全部任务**：查看与删除所有用户任务。
- **云 API 调用**：按平台与清痕/切题统计今日、近 7 日、近 30 日、累计的成功/失败次数，含每日明细与最近调用记录。
- **系统设置**：注册赠送次数、发卡网购买链接、引擎选择、云厂商密钥与细调参数，保存后立即生效。
- **次数卡密**：批量生成与导出卡密。
- **外部调用密钥**：为指定用户创建 API Key。

### 外部调用 API

后台可为用户创建 `dink_...` 格式的 API Key（仅创建时显示一次，服务端只保存哈希）：

- `jobs` 作用域：调用 `/api/jobs*` 任务接口，权限等同所属用户。
- `admin` 作用域：额外可调用 `/api/admin/*` 管理接口，仅管理员账号可分配。
- 支持启用/停用、过期时间、删除、每日调用次数上限（超出返回 `429`，次日重置）。
- 完整接口说明见 [docs/api.md](docs/api.md)。

## 环境要求

- Python 3.12+
- Docker 与 Docker Compose（可选，推荐）
- 至少一个已开通的云 OCR 服务：腾讯云 OCR 或百度智能云 OCR

## 快速开始

### Docker 运行（推荐）

```bash
cp .env.example .env
# 编辑 .env，填写云厂商密钥（也可启动后在后台「系统设置」填写）
docker compose up -d --build
```

服务默认监听 `127.0.0.1:8091`，容器将 `./data` 挂载到 `/data`。生产环境请持久化该目录，不要提交到仓库。

### 本地运行

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8091
```

打开 `http://127.0.0.1:8091`。

### 首次登录

首次启动且系统中没有任何用户时，首页会进入「首次部署 · 创建管理员」页面，填写用户名、手机号和密码（至少 6 位）后创建 `admin` 账号并自动登录。初始化完成后该入口自动关闭，之后可正常登录或注册普通用户。

也可通过命令行管理用户：

```bash
python -m app.auth add-user <用户名> <手机号> <密码> [admin|user]
python -m app.auth set-password <手机号> <新密码>
python -m app.auth list-users
```

Docker 环境在命令前加 `docker exec -it paper-cleaner`。

## 配置说明

配置默认值来自 `.env`，常用项可直接在后台「系统设置」修改，保存到 `data/app_settings.json` 并立即生效，无需重启，也无需改写 `.env`。

| 变量 | 说明 | 默认值 |
| --- | --- | --- |
| `TENCENTCLOUD_SECRET_ID` / `TENCENTCLOUD_SECRET_KEY` | 腾讯云 API 密钥 | 空 |
| `TENCENTCLOUD_REGION` | 腾讯云地域 | `ap-guangzhou` |
| `BAIDU_OCR_API_KEY` / `BAIDU_OCR_SECRET_KEY` | 百度智能云 OCR 密钥 | 空 |
| `PAPER_CLEANER_CLEAN_PROVIDER` | 清痕引擎：`tencent` / `baidu` | `tencent` |
| `PAPER_CLEANER_QUESTION_PROVIDER` | 切题引擎：`tencent` / `baidu` | `tencent` |
| `PAPER_CLEANER_SIGNUP_CREDITS` | 新用户注册赠送次数 | `10` |
| `PAPER_CLEANER_FAKA_PURCHASE_URL` | 发卡网购买链接 | 空 |
| `PAPER_CLEANER_AUTO_CROP_IMAGES` | 图片自动裁边与透视校正 | `true` |
| `PAPER_CLEANER_ENHANCE_PRINT_BACKGROUND` | 打印背景增强（可能损伤细线） | `false` |
| `PAPER_CLEANER_MAX_PAGES` | 单任务最大页数 | `20` |
| `PAPER_CLEANER_TENCENT_USE_NEW_MODEL` | 腾讯云切题新模型默认值 | `true` |
| `PAPER_CLEANER_BAIDU_ENABLE_DETECT` | 百度去边缘背景 | `true` |
| `PAPER_CLEANER_BAIDU_ENABLE_ORI` | 百度自动方向转正 | `false` |
| `PAPER_CLEANER_JOB_RETENTION_DAYS` | 任务保留天数 | `7` |
| `PAPER_CLEANER_LOG_RETENTION_DAYS` | 日志保留天数 | `7` |
| `PAPER_CLEANER_CLEANUP_INTERVAL_MINUTES` | 清理间隔（分钟） | `360` |
| `PAPER_CLEANER_COOKIE_SECURE` | 仅通过 HTTPS 发送登录 Cookie | `false` |

引擎细调参数的默认值见 `.env.example`，包括腾讯云清痕 `Crop/Deskew/Sharpen/Grayscale`、腾讯云切题 `EnableImageCrop/EnableOnlyDetectBorder/UseNewModel/AllowCrossColumn`、百度切题 `detect_direction/enhance/splice_text/words_type`，均可在后台调整并立即生效。

> 不要把 `.env`、`data/` 中的密钥、用户数据、上传文件和导出文件提交到 git。

## 反向代理与部署

生产环境建议在 Nginx 后部署并启用 HTTPS，示例配置见 [deploy/nginx.conf.example](deploy/nginx.conf.example)，部署说明见 [deploy/README.md](deploy/README.md)。

基本 Nginx 配置：

```nginx
server {
    server_name paper.example.com;

    client_max_body_size 100M;

    location / {
        proxy_pass http://127.0.0.1:8091;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 600s;
        proxy_send_timeout 600s;
    }
}
```

## 数据与清理

- 运行时数据保存在 `data/`，包括用户、密钥、任务文件、设置、次数流水、卡密和云 API 调用统计。
- 过期任务与日志按配置的保留天数定时清理，间隔由 `PAPER_CLEANER_CLEANUP_INTERVAL_MINUTES` 控制。
- 云 API 调用统计持久化到 `data/api_usage.json`；缓存复用与手动擦除不调用云 API，不计入统计。

## 项目结构

```text
app/
  main.py            FastAPI 路由与业务接口
  auth.py            账号、会话与权限
  pipeline.py        清痕、切题与 PDF 导出流程
  storage.py         本地数据持久化
  admin.py           管理后台逻辑
  api_keys.py        外部调用密钥
  api_usage.py       云 API 调用统计
  credits.py         次数与卡密
  runtime_settings.py 运行时设置
  cleanup.py         过期数据清理
  providers/         云 OCR 服务封装（腾讯云、百度智能云）
  static/            前端脚本、样式与图标
  templates/         页面模板（首页、管理后台）
deploy/              部署说明与 Nginx 示例
docs/api.md          外部调用 API 文档
tests/               自动化测试
```

## 测试

```bash
pytest
```

## 许可证

当前尚未添加开源许可证文件。
