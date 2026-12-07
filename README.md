# 松弛一点：社交情绪支持智能体原型

## 启动 HTTP 网站

在此文件夹打开终端，运行：

```bash
python server.py
```

然后打开：<http://127.0.0.1:8000>

如果希望同一 Wi-Fi 下的其他设备访问，使用运行电脑的局域网 IP 加端口，例如：

```text
http://192.168.x.x:8000
```

Windows 防火墙可能需要允许 Python 访问专用网络。

## 接入模型智能体

后端默认支持 OpenAI-compatible 的 `/v1/chat/completions` 接口。没有模型服务时，会自动使用本地安全回复；配置模型服务后，页面会调用智能体回答。

PowerShell 示例：

```powershell
$env:MODEL_BASE_URL = "http://localhost:11434/v1/chat/completions"
$env:MODEL_NAME = "你的本地模型名"
$env:MODEL_API_KEY = ""
python server.py
```

也可以把 `MODEL_BASE_URL` 指向你们使用的云端模型服务，并把密钥只放在服务器环境变量中，不要写进 `index.html`。

## 部署成公开网址

推荐使用 Render Web Service：

1. 把整个 `social-wellbeing-site` 文件夹上传到 GitHub 仓库；
2. 在 Render 中选择 `New` → `Web Service`；
3. 连接 GitHub 仓库；
4. 启动命令填写 `python server.py`；
5. 添加 `MODEL_BASE_URL`、`MODEL_NAME`、`MODEL_API_KEY` 环境变量；
6. 部署完成后，Render 会提供一个 `https://项目名.onrender.com` 的公开网址。

本项目已包含 `render.yaml`，可作为部署配置参考。不要把真实 API 密钥提交到 GitHub。

## 不使用 Render：用 Vercel 部署网页和智能体

本项目也包含 `api/chat.py` 和 `vercel.json`，可以直接把 GitHub 仓库导入 Vercel：

1. 打开 Vercel，选择 `New Project`；
2. 导入 GitHub 的 `songyi-yidian` 仓库；
3. Framework Preset 选择 `Other`，根目录保持默认；
4. 点击 `Deploy`；
5. 部署完成后，Vercel 会给出一个公开网址；
6. 在项目的 `Settings` → `Environment Variables` 添加 `MODEL_BASE_URL`、`MODEL_NAME`、`MODEL_API_KEY`。

如果不添加模型环境变量，网站仍会使用内置安全回复。Vercel 的 Python Functions 会把 `api/chat.py` 发布为 `/api/chat` 接口。

## 研究边界

这是基于 469 份问卷和 8 份访谈的研究原型，不是医疗诊断或治疗工具。网站不保存聊天记录；公开部署前仍应补充隐私政策、危机转介资源和访问控制。
# 松弛一点

## 新增功能

- `#guide`：非Z世代与Z世代沟通指南。
- 聊天会把最近12条消息发送给模型，支持上下文对话。
- `#admin`：网站制作者资料存档区。支持 `.txt`、`.md`、`.csv`、`.json`，资料保存到 Supabase 后会作为模型背景参考。

## Supabase 设置

1. 注册 Supabase，新建项目。
2. 打开 SQL Editor，执行本目录的 `supabase.sql`。
3. 在 Render 的 Environment Variables 添加：

```text
SUPABASE_URL=https://你的项目.supabase.co
SUPABASE_SERVICE_KEY=你的service_role_key
ADMIN_TOKEN=自定义的管理员密钥
MODEL_BASE_URL=https://api.deepseek.com/chat/completions
MODEL_NAME=deepseek-flash
MODEL_API_KEY=有效的DeepSeek Key
```

`SUPABASE_SERVICE_KEY` 只能放在 Render 环境变量中，不能写进网页代码，也不能发给别人。

## Render 部署

Build Command 保持为空或使用：

```text
pip install -r requirements.txt
```

Start Command：

```text
python server.py
```

部署完成后，打开网址，在页面底部“研究资料存档”中输入 `ADMIN_TOKEN`，上传脱敏后的资料。首次上传建议只使用已经删除姓名、电话、学校、住址等身份信息的文本。
