# 飞书文档接入说明

## 接入方式

使用飞书开放平台 **Docx API**，通过 `write_to_feishu.py` 程序化创建文档并插入脚本内容，全程无需人工操作。

---

## 接入步骤

### Step 1：创建飞书自建应用

1. 进入 [飞书开放平台](https://open.feishu.cn) → 开发者后台 → 创建企业自建应用
2. 记录 `App ID` 和 `App Secret`
3. 在「机器人」功能中启用机器人

### Step 2：配置权限

在应用管理 → 权限管理中开启以下权限：

| 权限标识 | 用途 |
|---------|------|
| `docs:doc:create` | 创建文档 |
| `docs:doc` | 编辑文档内容 |
| `drive:drive:readonly` | 读取云空间（指定存储位置） |

开启后需重新发布应用版本权限才生效。

### Step 3：配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`：

```
FEISHU_APP_ID=cli_xxxxxxxxxxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
FEISHU_FOLDER_TOKEN=xxxxxxxxxxxxxx   # 可选，指定文档存储目录
```

### Step 4：运行完整工作流并写入飞书

```bash
python run_workflow.py ^
  --brief examples/brief_轻醒.txt ^
  --samples examples/凌二七_samples.txt ^
  --influencer-name 凌二七 ^
  --scene 早餐场景 ^
  --job-name 凌二七_早餐_feishu ^
  --write-feishu ^
  --feishu-title "轻醒-凌二七-早餐场景脚本"
```

工作流运行成功后：

- 终端输出飞书文档 URL
- 任务目录下生成 `feishu_url.txt`
- `final_script.md` 为写入飞书的原始 Markdown 版本

如只想测试飞书写入，不走前面的 AI 工作流，也可以直接执行：

```bash
python feishu/write_to_feishu.py --script output/凌二七_早餐_正式版/final_script.md --title "轻醒-凌二七-早餐场景脚本"
```

---

## 遇到的问题与排查记录

### 问题1：权限申请后仍返回 99991663

- 原因：权限开启后未重新发布应用版本
- 解决：飞书开放平台 → 应用版本 → 创建新版本 → 提交审核（企业内部应用通常即时生效）

### 问题2：tenant_access_token 过期（错误码 99991661）

- 原因：token 有效期 2 小时，长时间运行会过期
- 解决：`write_to_feishu.py` 中实现自动刷新，每次请求前检查 token 剩余时间，不足 10 分钟则重新获取

### 问题3：个人版飞书无法使用 Docx API

- 原因：Docx API 需要企业版飞书应用
- 替代方案：使用飞书机器人 Webhook，将脚本内容以消息形式发送到指定群，再手动存档。Webhook 方式无需企业应用权限，5 分钟内可完成配置。

```bash
# Webhook 替代方案
python feishu/send_via_webhook.py --script output/凌二七_早餐_正式版/final_script.md --webhook https://open.feishu.cn/open-apis/bot/v2/hook/xxxxxxxx
```

---

## 飞书文档截图

见 `feishu/screenshots/` 目录。
