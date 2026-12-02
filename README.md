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

## 研究边界

这是基于 469 份问卷和 8 份访谈的研究原型，不是医疗诊断或治疗工具。网站不保存聊天记录；公开部署前仍应补充隐私政策、危机转介资源和访问控制。
