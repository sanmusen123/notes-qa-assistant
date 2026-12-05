"""笔记问答 + 小测验助手 — Build Your First AI App 最小原型（首选 A）
用法：pip install -r requirements.txt 后运行 streamlit run app.py
API Key 只填在侧边栏或 .streamlit/secrets.toml，绝不提交到 GitHub。
没有 Key 时可用「离线演示」跑通摘要 + 填空式小测验，验证整条链路。
"""
import json
import re
from collections import Counter

import streamlit as st

MAX_CHARS = 12000


def read_uploaded(file):
    name = file.name.lower()
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(file)
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    return file.read().decode("utf-8", errors="ignore")


def sentences(text):
    parts = re.split(r"(?<=[。！？.!?])\s*", text.strip())
    return [p.strip() for p in parts if len(p.strip()) > 4]


def offline_summary(text):
    s = sentences(text)
    return "【离线演示摘要】\n" + "\n".join("- " + x for x in s[:3])


def offline_quiz(text, n=5):
    """无 Key 时的填空式小测验：按双字词频从笔记里挖空出题。

    修复 2026-12-05：旧版要求候选词在全文出现 >=3 次且至少 4 个候选词
    才能凑出 4 个选项，秦朝统一那份示例笔记只有 3 个候选词
    （秦朝/统一/中央），结果返回 0 道题，页面上什么都不显示；
    而且正确答案永远排在第 1 个选项。新版把出题词门槛降到 >=2 次，
    干扰项可用出现 1 次的词，上限提到 5 道，并打乱选项顺序。
    """
    import random

    from collections import Counter as _C
    chars = re.findall(r"[\u4e00-\u9fa5]", text)
    pairs = ["".join(chars[i:i + 2]) for i in range(len(chars) - 1)]
    stop = set("的是在和把与为由对将要会可也都就")
    pair_counts = _C(pairs)
    first_seen = {}
    for i, p in enumerate(pairs):
        first_seen.setdefault(p, i)
    # 上下文多样性：真词前后搭配多变；“央集”（只出现在“中央集权”里）
    # 这类跨词边界的双字串前后搭配几乎固定，用来排除它们当答案词。
    left_ctx, right_ctx = {}, {}
    for i, p in enumerate(pairs):
        left_ctx.setdefault(p, set()).add(chars[i - 1] if i > 0 else "")
        right_ctx.setdefault(p, set()).add(chars[i + 2] if i + 2 < len(chars) else "")
    # 候选词按词频降序、首次出现顺序排列；干扰项可用低频词
    ranked = sorted(
        (p for p in pair_counts if not (set(p) & stop)),
        key=lambda p: (-pair_counts[p], first_seen[p]),
    )
    eng = re.findall(r"[A-Za-z]{3,}", text)
    for w, c in _C(eng).items():
        if c >= 2 and w not in ranked:
            ranked.append(w)
    # 出题词：出现 >=2 次、上下文多样（前后搭配总数 >=3）、
    # 且不以“了/着/过”等虚词结尾——“一了”这种挖空毫无意义。
    # 实在没有才退到只出现 1 次的词。
    particles = set("了着过地得吗呢吧啊")
    answers = [
        w for w in ranked
        if pair_counts.get(w, _C(eng).get(w, 0)) >= 2
        and w[-1] not in particles
        and len(left_ctx.get(w, set())) + len(right_ctx.get(w, set())) >= 3
    ]
    if not answers:
        answers = [w for w in ranked if pair_counts.get(w, _C(eng).get(w, 0)) >= 2]
    if not answers:
        answers = ranked
    # 干扰项也优先用上下文多样的词（去掉“合作/央集”这类跨词假词）；
    # 池子不够 4 个时才退回不过滤的候选词，保证短笔记也能出题。
    diverse = [
        w for w in ranked
        if len(left_ctx.get(w, set())) + len(right_ctx.get(w, set())) >= 3
    ]
    pool = diverse if len(diverse) >= 4 else ranked
    rng = random.Random(text)  # 同一份笔记每次出题顺序固定，方便复现
    quiz, used = [], set()
    for sent in sentences(text):
        for w in answers:
            if w in sent and w not in used and len(sent) > len(w) + 6:
                others = [x for x in pool if x != w][:3]
                if len(others) < 3:
                    continue
                options = [w] + others
                rng.shuffle(options)
                quiz.append({
                    "question": sent.replace(w, "____", 1),
                    "options": options,
                    "answer": options.index(w),
                    "explain": "原文提到：" + sent,
                })
                used.add(w)
                break
        if len(quiz) >= n:
            break
    return quiz


def call_llm(api_key, base_url, model, system, user_text):
    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url=base_url or None)
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user_text},
        ],
        temperature=0.3,
    )
    return resp.choices[0].message.content or ""


st.set_page_config(page_title="笔记问答 + 小测验助手", layout="wide")
st.title("📝 笔记问答 + 小测验助手")
st.caption("上传笔记 → 生成摘要 → 出 5 道选择题 → 还能针对笔记提问。只做这一个端到端功能。")

with st.sidebar:
    st.header("设置")
    api_key = st.text_input("API Key", type="password", help="填 OpenAI 兼容服务的 Key；也可以写在 .streamlit/secrets.toml 里")
    if not api_key:
        api_key = st.secrets.get("OPENAI_API_KEY", "")
    base_url = st.text_input("Base URL（可选）", value="", help="用其他兼容服务时填，如 https://api.deepseek.com/v1")
    model = st.text_input("模型", value="gpt-4o-mini")
    demo_mode = st.checkbox("离线演示（无 Key 也能跑）", value=not bool(api_key))

uploaded = st.file_uploader("上传笔记（txt / md / PDF）", type=["txt", "md", "pdf"])
pasted = st.text_area("或直接粘贴笔记", height=180, placeholder="粘贴一段学习笔记，例如：光合作用是植物利用光能……")
text = ""
if uploaded:
    text = read_uploaded(uploaded)
elif pasted.strip():
    text = pasted
if text:
    text = text[:MAX_CHARS]
    st.success("已读入 %d 字" % len(text))
    st.session_state["notes"] = text

notes = st.session_state.get("notes", "")
if not notes:
    st.info("先上传或粘贴笔记，再点下面的按钮。")
    st.stop()

col1, col2 = st.columns(2)
with col1:
    if st.button("1️⃣ 生成摘要", type="primary"):
        if demo_mode:
            st.session_state["summary"] = offline_summary(notes)
        else:
            with st.spinner("AI 正在读笔记……"):
                st.session_state["summary"] = call_llm(api_key, base_url, model, "你是一位耐心的高中老师，用中文把笔记浓缩成 3-5 条要点。", "笔记：\n" + notes)
with col2:
    if st.button("2️⃣ 出 5 道选择题"):
        if demo_mode:
            st.session_state["quiz"] = offline_quiz(notes)
        else:
            with st.spinner("AI 正在出题……"):
                raw = call_llm(api_key, base_url, model, "你是一位出题老师。只返回 JSON 数组，每题含 question、options（4 个）、answer（正确选项下标 0-3）、explain。", "根据以下笔记出 5 道中文单项选择题：\n" + notes)
                st.session_state["quiz"] = json.loads(raw[raw.find("["):raw.rfind("]") + 1])

if st.session_state.get("summary"):
    st.subheader("📌 摘要")
    st.write(st.session_state["summary"])

if st.session_state.get("quiz"):
    st.subheader("✏️ 小测验")
    for i, q in enumerate(st.session_state["quiz"]):
        choice = st.radio("Q%d. %s" % (i + 1, q["question"]), q["options"], key="q%d" % i)
        if st.button("看第 %d 题解析" % (i + 1), key="a%d" % i):
            ok = q["options"].index(choice) == q["answer"]
            st.write("✅ 答对了！" if ok else "❌ 正确答案是：" + q["options"][q["answer"]])
            st.write(q.get("explain", ""))
elif "quiz" in st.session_state:
    st.info("离线演示没能从这份笔记里出题：笔记太短或重复词太少。换一份长一点的笔记，或填 API Key 用 AI 出题。")

st.divider()
st.subheader("💬 针对笔记提问")
question = st.text_input("问一个关于这份笔记的问题", placeholder="例如：光合作用分哪两个阶段？")
if st.button("提问") and question.strip():
    if demo_mode:
        hits = [s for s in sentences(notes) if any(w in s for w in re.findall(r"[\u4e00-\u9fa5]{2,}|[A-Za-z]{3,}", question))]
        st.write("【离线演示】最相关的原文句子：")
        st.write("\n".join(hits[:3]) or "笔记里没找到相关句子，换个词试试。")
    else:
        with st.spinner("AI 正在翻笔记……"):
            st.write(call_llm(api_key, base_url, model, "只根据提供的笔记回答，不知道就说笔记里没提到，不要编造。", "笔记：\n" + notes + "\n\n问题：" + question))
