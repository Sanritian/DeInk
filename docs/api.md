# DeInk 外部调用 API 文档

服务地址（本地）：`http://127.0.0.1:8091`

## 鉴权

外部脚本在后台 `/admin` → 「外部调用密钥」创建 Key（格式 `dink_...`）。请求时放到请求头：

```http
Authorization: Bearer dink_xxxxxxxxxxxxxxxx
```

- 仅任务（`jobs`）作用域：可调用任务相关接口，权限等同所属用户。
- 全部接口（`admin`）作用域：额外可调用 `/api/admin/*`，仅管理员账号可分配。
- 所属用户停用、密钥停用/过期/删除后立即失效。
- 浏览器 Cookie 登录方式保持不变，两种方式不能混用一次请求。

## 响应与错误

- 成功返回 JSON；PDF/图片接口返回文件流。
- `401 {"detail": "not authenticated"}`：未登录或密钥无效。
- `402 {"detail": "可用次数不足：本次需要 N 次，当前剩余 M 次"}`：清痕/识别次数不足（清痕与识别共用，按成功页数扣 1 次，失败退回，缓存复用不扣，管理员不限次）。
- `429 {"detail": "该密钥今日调用次数已达上限（N 次/天），请明天再试或联系管理员调整"}`：API Key 超过每日调用上限，按自然日计数、次日自动重置，管理员在后台可修改 `daily_limit`（0 为不限）。
- `403 {"detail": "需要管理员权限"}` 或 `{"detail": "该密钥没有 admin 作用域"}`：权限不足。
- `404` / `409` / `400`：参数或资源问题，`detail` 为中文提示。

## 接口列表

### 健康检查

`GET /api/health`（无需鉴权）

```json
{"ok": true, "tencent_configured": false}
```

### 当前账号

`GET /api/auth/me`

返回当前用户及 `role`、`credits`（剩余次数），API Key 还包含 `auth_type`、`scope`。

### 注册与次数

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/public-config` | 公开配置：`{signup_credits, clean_provider, question_provider, job_retention_days, needs_setup}`（注册赠送次数、当前引擎、历史保留天数、是否需要首次部署初始化） |
| POST | `/api/auth/setup` | 首次部署创建管理员并自动登录：body JSON `{"username","phone","password","confirm_password"}`；仅当系统没有任何用户时可用，否则返回 `403` |
| POST | `/api/auth/register` | 公开注册并自动登录：body JSON `{"username","phone","password","confirm_password"}`；新用户默认赠送 `PAPER_CLEANER_SIGNUP_CREDITS`（默认 10）次清痕与识别；手机号重复返回 `409` |
| GET | `/api/credits` | 当前用户次数与流水：`{credits, unlimited, purchase_url, signup_credits, logs}` |
| POST | `/api/credits/redeem` | 卡密兑换次数：body JSON `{"code": "DINK-XXXX-XXXX-XXXX"}`；返回 `{credits, added, message}`；卡密仅能使用一次 |

### 任务

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/jobs` | 当前用户任务列表 |
| POST | `/api/jobs` | 上传文件创建任务，multipart 字段 `files`（可多个，PDF 或图片，最多 `PAPER_CLEANER_MAX_PAGES` 页）；按页预扣次数，清痕失败页退回 |
| GET | `/api/jobs/{job_id}` | 任务详情 |
| DELETE | `/api/jobs/{job_id}` | 删除自己的历史任务（同时删除原图、清痕/识别图片与导出 PDF，不可恢复） |
| POST | `/api/jobs/{job_id}/questions` | 识别题目区域（腾讯云 `QuestionSplitOCR`），按页逐页识别；已有识别缓存的页面会跳过（全部已缓存时不调用腾讯云）；仅为实际识别页预扣次数，失败页退回。返回任务详情，失败页的错误保存在 `pages[].question_error`；清痕与识别均记录在 `ocr_usage` 中 |
| POST | `/api/jobs/{job_id}/questions/retry` | 单页重试识别：body JSON `{"page": 1}`；成功返回更新后的任务详情，失败返回 `400`（错误同时写入 `pages[].question_error`） |
| POST | `/api/jobs/{job_id}/questions/manual` | 手动框选新增题目：body JSON `{"page": 1, "bbox": [x1, y1, x2, y2], "label": "可选标签"}`；坐标为题目预览图自然像素，保存后清空已有导出结果 |
| POST | `/api/jobs/{job_id}/questions/delete` | 删除题目框：body JSON `{"question_ids": ["p1-q1", ...]}`；返回更新后的任务详情 |
| POST | `/api/jobs/{job_id}/questions/merge` | 合并同一页的多个题目框：body JSON `{"question_ids": [...]}`（至少 2 个、必须同一页）；范围取并集，返回更新后的任务详情 |
| POST | `/api/jobs/{job_id}/cleaning/retry` | 单页重试清痕：body JSON `{"page": 1}`；成功返回更新后的任务详情，失败返回 `400`（错误同时写入 `pages[].cleaned_error`） |
| GET | `/api/jobs/{job_id}/pages/{page}` | 原始页图片（1 起始） |
| GET | `/api/jobs/{job_id}/cleaned-pages/{page}` | 清痕后页图片（1 起始） |
| GET | `/api/jobs/{job_id}/question-pages/{page}` | 题目预览图片 |
| POST | `/api/jobs/{job_id}/manual-erase` | 手动擦除：body JSON `{"page": 1, "mask": "data:image/png;base64,..."}`（mask 与清痕图同尺寸，白色=擦除）；返回更新后的任务元数据（题目识别与导出结果会失效，需重新识别） |
| POST | `/api/jobs/{job_id}/manual-erase/restore` | 恢复该页自动清痕结果：body JSON `{"page": 1}` |
| POST | `/api/jobs/{job_id}/export` | 导出 PDF 与每页长图 PNG，body JSON：`{"question_ids": [...]}` 或 `{"regions": [...]}`；返回 `preview_pdf_url` / `download_pdf_url` / `images`（每页一项：`page`、`width`、`height`、`download_url`，均带 2 小时有效的 `access_token`） |
| GET | `/api/jobs/{job_id}/preview.pdf` | 预览 PDF |
| GET | `/api/jobs/{job_id}/export.pdf` | 下载 PDF |
| GET | `/api/jobs/{job_id}/images/{page}` | 下载第 `page` 页长图 PNG（该页所有导出区域纵向拼接；全卷导出时为该页清痕图） |

任务详情附加字段：

- `pages[]`：`cleaned_available`（是否有可用清痕图）、`cleaned_error`（清痕失败原因）、`question_error`（题目识别失败原因）、`manual_erased`（是否手动擦除过）。
- `ocr_usage`：`erase_calls`、`erase_failed`、`detect_calls`、`detect_failed`、`total_calls`、`failed_calls`、`records`（最近调用明细：`action` 为 `erase`/`detect`、`page`、`status` 为 `ok`/`failed`、`at`，以及 `request_id` 或 `error`）。
- 任务列表每项附带汇总字段 `ocr_calls`、`ocr_erase_calls`、`ocr_detect_calls`、`ocr_failed_calls`。

### 管理（需要 `admin` 作用域）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查：`{ok, tencent_configured, baidu_configured, clean_provider, question_provider}` |
| GET | `/api/admin/overview` | 统计概览 |
| GET | `/api/admin/api-usage?days=14` | 云 API 调用统计（管理员）：`{usage: {today, totals, today_counts, last7d, last30d, daily[], records[], updated_at}}`；按 `tencent` / `baidu` 平台与 `erase`（清痕）/ `detect`（切题）分类统计成功/失败次数及最近明细，持久化到 `data/api_usage.json` |
| GET | `/api/admin/settings` | 后台系统设置：`{settings: {signup_credits, faka_purchase_url, clean_provider, question_provider, tencent_secret_id_masked, tencent_secret_key_masked, tencent_secret_id_source, tencent_secret_key_source, tencent_configured, baidu_api_key_masked, baidu_secret_key_masked, baidu_api_key_source, baidu_secret_key_source, baidu_configured, baidu_enable_detect, baidu_enable_ori, tencent_erase_crop, tencent_erase_deskew, tencent_erase_sharpen, tencent_erase_color, tencent_q_enable_image_crop, tencent_q_only_border, tencent_q_use_new_model, tencent_q_allow_cross_column, baidu_q_detect_direction, baidu_q_enhance, baidu_q_splice_text, baidu_q_words_type, env_*, updated_at, overridden}}`（密钥只回显脱敏值，来源为 `admin` / `env` / `none`） |
| PUT | `/api/admin/settings` | 修改系统设置：body JSON `{"signup_credits": 10, "faka_purchase_url": "https://...", "clean_provider": "tencent|baidu", "question_provider": "tencent|baidu", "tencent_secret_id": "...", "tencent_secret_key": "...", "clear_tencent_credentials": false, "baidu_api_key": "...", "baidu_secret_key": "...", "clear_baidu_credentials": false, "baidu_enable_detect": true, "baidu_enable_ori": false, "tencent_erase_crop": false, "tencent_erase_deskew": false, "tencent_erase_sharpen": false, "tencent_erase_color": true, "tencent_q_enable_image_crop": true, "tencent_q_only_border": false, "tencent_q_use_new_model": true, "tencent_q_allow_cross_column": false, "baidu_q_detect_direction": false, "baidu_q_enhance": false, "baidu_q_splice_text": true, "baidu_q_words_type": "handprint_mix|handwring_only"}`；持久化到 `data/app_settings.json` 并立即生效；`faka_purchase_url` 需以 `http://` 或 `https://` 开头，留空可清除；密钥留空表示保持原值，非法字符返回 400，`clear_*_credentials=true` 清除后台配置回退到 `.env`；布尔参数非布尔值、`*_provider` 非 `tencent|baidu`、`baidu_q_words_type` 非枚举值均返回 400 |
| GET | `/api/admin/users` | 用户列表（不含密码哈希） |
| POST | `/api/admin/users` | 新增用户：`{"username","phone","password","role"}` |
| PATCH | `/api/admin/users/{phone}` | 更新用户（`username`/`password`/`role`/`active`） |
| DELETE | `/api/admin/users/{phone}` | 删除用户（至少保留一个可用管理员） |
| POST | `/api/admin/users/{phone}/credits` | 管理员调整用户次数：body JSON `{"mode": "set|add|subtract", "amount": 10, "reason": "可选备注"}`；记录次数流水 |
| GET | `/api/admin/credits/logs` | 次数流水列表，可选查询参数 `phone` |
| GET | `/api/admin/redeem-codes` | 卡密列表（含使用状态、批次、生成时间） |
| POST | `/api/admin/redeem-codes` | 批量生成卡密：body JSON `{"count": 10, "credits": 10, "prefix": "DINK"}`；生成后复制/导出到发卡网商品库存 |
| GET | `/api/admin/jobs` | 全部任务列表 |
| DELETE | `/api/admin/jobs/{owner_phone}/{job_id}` | 删除指定任务 |
| GET | `/api/admin/jobs/{owner_phone}/{job_id}/preview.pdf` | 预览任务 PDF |
| GET | `/api/admin/jobs/{owner_phone}/{job_id}/download.pdf` | 下载任务 PDF |
| GET | `/api/admin/api-keys` | 密钥列表（仅含前缀，不含明文与哈希） |
| POST | `/api/admin/api-keys` | 新增密钥：`{"name","owner_phone","scope":"jobs|admin","expires_days":7|30|90|null,"daily_limit":0}`；`daily_limit` 为每日调用上限（`0` 或省略表示不限）；返回明文 `secret`（仅此一次） |
| PATCH | `/api/admin/api-keys/{key_id}` | 更新 `name` / `active` / `daily_limit` |
| DELETE | `/api/admin/api-keys/{key_id}` | 删除密钥 |

## 调用示例

```bash
# 上传并创建任务
curl -s -X POST \
  -H "Authorization: Bearer dink_xxxxxxxx" \
  -F "files=@page1.png" \
  http://127.0.0.1:8091/api/jobs
```

```bash
# 查询某个任务并下载导出的 PDF（access_token 可直接放在查询参数）
curl -s -H "Authorization: Bearer dink_xxxxxxxx" \
  http://127.0.0.1:8091/api/jobs/<job_id>
curl -s -o deink.pdf \
  "http://127.0.0.1:8091/api/jobs/<job_id>/export.pdf?access_token=<token>"
```

## 注意

- 腾讯云密钥优先读取后台「系统设置」保存的值，否则回退到 `.env` 的 `TENCENTCLOUD_SECRET_ID` / `TENCENTCLOUD_SECRET_KEY`；都未配置时清痕与拆题不可用（`/api/health` 的 `tencent_configured=false`）。修改后下一次清痕/识别立即生效。
- 完整密钥只在创建时显示一次，请妥善保存；遗失请删除后重建。
- 用户次数与清痕/识别共用：新注册赠送 `signup_credits`（默认 10，可在后台「系统设置」修改），管理员不限次；上传/识别/单页重试按成功页数扣 1 次，失败退回。
- 次数购买采用发卡网卡密模式：在后台「系统设置」填写发卡网商品链接（或作为默认值配置 `.env` 的 `PAPER_CLEANER_FAKA_PURCHASE_URL`）；后台「次数卡密」生成卡密后上传到发卡网库存，用户买后在工作台「购买 / 兑换次数」输入卡密兑换。
