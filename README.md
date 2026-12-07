# 松弛一点：研究型AI网站

## 功能

- 首页入口卡片，进入后只显示当前板块。
- 四个探索主题点击后进入聊天，并自动预填问题。
- AI使用最近12条消息保持上下文。
- 关于研究：展示469份问卷的研究图表。
- `#admin`：管理员上传脱敏后的访谈、问卷和研究结论到知识库。
- `#save`：用户明确同意后，匿名保存话题、帮助程度、心情变化和最近对话样本。
- 指南页支持搜索建议，并可提交匿名相处经验；经验进入 `guide_submissions` 表后由制作者审核。

## Supabase

在 Supabase 的 SQL Editor 执行 `supabase.sql`。然后在 Render 添加环境变量：

```text
SUPABASE_URL=https://你的项目.supabase.co
SUPABASE_SERVICE_KEY=服务器端密钥
ADMIN_TOKEN=自己设置的管理员密钥
MODEL_BASE_URL=https://api.deepseek.com/chat/completions
MODEL_NAME=deepseek-flash
MODEL_API_KEY=有效的DeepSeek Key
```

`SUPABASE_SERVICE_KEY` 和 `ADMIN_TOKEN` 只能放在 Render 环境变量中，不能写进网页。

## Render

Build Command：`pip install -r requirements.txt`

Start Command：`python server.py`

部署后：

- 普通访客使用首页和聊天。
- 制作者打开 `网站地址/#admin` 上传研究资料。
- 用户聊天结束后，可以自主进入“结束后匿名保存本次对话”。

不要收集姓名、电话、微信号、住址、IP等身份信息。未成年人聊天样本尤其需要自愿、匿名和明确说明用途；正式用于论文或模型训练前，应按学校/机构要求完成伦理审查和数据管理说明。
