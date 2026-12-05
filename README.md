# 笔记问答 + 小测验助手

上传学习笔记（txt / md / PDF）→ 生成摘要 → 出 5 道选择题 → 还能针对笔记提问。
为 [Build Your First AI App](https://devpost.com) 做的第一个 AI 应用最小原型。

## 演示

- 在线演示：<填入 Streamlit Cloud / Hugging Face Spaces 链接>
- 演示视频：<填入 1–2 分钟录屏链接或截图>

## 怎么跑

```bash
pip install -r requirements.txt
streamlit run app.py
```

在侧边栏填入 OpenAI 兼容服务的 API Key（或写进 `.streamlit/secrets.toml` 的
`OPENAI_API_KEY`），也可以勾选「离线演示」先跑通全流程。
**Key 不要提交到 GitHub。**

## AI 是怎么实现的

- 摘要：把笔记（最多 12000 字）连同「浓缩成 3–5 条要点」的指令发给大语言模型。
- 出题：要求模型只返回 JSON 数组，每题含 `question`、`options`（4 个）、
  `answer`（下标）、`explain`，前端直接渲染成选择题。
- 问答：把笔记作为上下文，要求模型「只根据笔记回答，不知道就说没提到」，
  减少编造。
- 离线演示：无 Key 时用抽取式摘要 + 高频词填空出题，保证链路可验证。

## 测试笔记

`sample-notes/` 里有 3 份真实笔记：光合作用、Python 列表、秦朝统一，
每份都能跑出摘要、离线 4–5 道题（有 Key 时为 5 道）和问答。

## 提交清单（对照官方要求，提交前逐项打勾）

- [ ] 标题、简介已填
- [ ] 能跑的原型链接（Streamlit Cloud / Spaces）
- [ ] GitHub 源码公开
- [ ] AI 实现说明（见上）
- [ ] 1–2 分钟演示视频或 3–5 张关键截图
- [ ] README 完整
- [ ] 资格已确认：学生身份 / 年龄 / 常住地符合官方 Rules
