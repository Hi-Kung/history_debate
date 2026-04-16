import streamlit as st
from generator import generate_script
from rag_engine import get_vectorstore
from characters import CHARACTERS, DEBATE_TOPICS
from prompts import STYLE_CONFIGS

st.set_page_config(
    page_title="跨时空辩论生成器",
    page_icon="🎭",
    layout="wide"
)

# ── 侧边栏：输入区 ───────────────────────────────────
with st.sidebar:
    st.title("🎭 跨时空辩论")
    st.caption("让历史人物跨越时空，辩出新高度")
    st.markdown("---")

    char_list = list(CHARACTERS.keys())

    col1, col2 = st.columns(2)
    with col1:
        char_a = st.selectbox("人物 A", char_list, index=0)
    with col2:
        char_b = st.selectbox("人物 B", char_list, index=3)

    if char_a == char_b:
        st.warning("请选择两个不同的人物")

    st.markdown("---")

    # 辩题选择
    topic_category = st.selectbox("辩题类别", list(DEBATE_TOPICS.keys()))
    if topic_category == "自定义":
        topic = st.text_input("输入你的辩题", placeholder="例如：996是否合理")
    else:
        preset_topics = DEBATE_TOPICS[topic_category]
        topic = st.selectbox("选择辩题", preset_topics)

    st.markdown("---")

    style = st.radio(
        "对话风格",
        list(STYLE_CONFIGS.keys()),
        format_func=lambda x: STYLE_CONFIGS[x]["label"]
    )

    # ── 在侧边栏加 RAG 开关 ───────────────────────────
    use_rag = st.toggle("📚 启用史实依据（RAG）", value=True,
                        help="开启后 AI 会检索历史资料作为对话依据")

    rounds = st.slider("对话轮数", 4, 10, 6,
                       help="每人发言的次数，轮数越多内容越长")

    st.markdown("---")
    generate_btn = st.button("🎬 生成脚本", use_container_width=True,
                             type="primary",
                             disabled=(char_a == char_b or not topic))

# ── 主区域 ────────────────────────────────────────────
st.title("🎭 跨时空历史人物辩论")

# 应用启动时预热向量库
# @st.cache_resource 保证只初始化一次，不会每次 rerun 都重建
if "vs_ready" not in st.session_state:
    with st.spinner("正在初始化知识库，首次启动约需 30 秒..."):
        get_vectorstore()
    st.session_state.vs_ready = True
    
# 首屏引导
if "result" not in st.session_state:
    st.session_state.result = None

if st.session_state.result is None:
    st.info("👈 在左侧选择人物、辩题和风格，点击'生成脚本'开始")
    st.markdown("### 来几个有趣的组合？")
    examples = [
        ("诸葛亮", "乔布斯", "创新的本质是什么", "无厘头搞笑"),
        ("武则天", "拿破仑", "好领导应该让人爱戴还是让人敬畏", "严肃辩论"),
        ("苏轼",   "达芬奇", "失败是成功之母，还是失败就是失败", "戏剧冲突"),
    ]
    for a, b, t, s in examples:
        st.markdown(f"- **{a}** vs **{b}**：{t}（{s}）")

# 触发生成
if generate_btn:
    with st.spinner(f"正在生成 {char_a} vs {char_b} 的对话…"):
        # ── 触发生成时传入 use_rag ────────────────────────
        result = generate_script(
            char_a, char_b, topic, style, rounds,
            use_rag=use_rag          # 新增参数
        )

    st.session_state.result = result
    st.session_state.last_params = {
        "char_a": char_a, "char_b": char_b,
        "topic": topic, "style": style, "rounds": rounds
    }
    st.rerun()

# 展示结果
if st.session_state.result:
    result = st.session_state.result

    if "error" in result:
        st.error(f"生成失败：{result['error']}")
        st.info("请点击左侧'生成脚本'重试")
    else:
        params = st.session_state.get("last_params", {})
        st.markdown(f"### {params.get('char_a','')} × {params.get('char_b','')}")
        st.caption(f"辩题：{params.get('topic','')} · 风格：{params.get('style','')}")

        # 操作按钮行
        col_copy, col_retry, _ = st.columns([1, 1, 3])
        with col_retry:
            if st.button("🔄 换一版", use_container_width=True):
                with st.spinner("重新生成中…"):
                    new_result = generate_script(
                        params["char_a"], params["char_b"],
                        params["topic"], params["style"], params["rounds"],
                        use_rag=use_rag          # 新增参数
                    )
                st.session_state.result = new_result
                st.rerun()

        st.markdown("---")

        # 开场白
        st.markdown("#### 📍 开场")
        st.markdown(f"> {result.get('opening', '')}")

        # 对话正文
        st.markdown("#### 💬 对话")
        dialogue = result.get("dialogue", [])
        for turn in dialogue:
            speaker = turn.get("speaker", "")
            content = turn.get("content", "")
            icon = "🔵" if speaker == params.get("char_a") else "🔴"
            with st.chat_message("user" if speaker == params.get("char_a") else "assistant"):
                st.markdown(f"**{icon} {speaker}**")
                st.markdown(content)

        # 结尾
        st.markdown("#### 🎬 结尾")
        st.markdown(f"> {result.get('ending', '')}")

        facts_used = result.get("facts_used", [])
        if facts_used and use_rag:
            st.markdown("---")
            st.markdown("#### 📚 本次用到的史实依据")
            st.caption("RAG 从知识库中检索到以下内容，作为对话的创作素材")

            # 按人物分组展示
            chars_seen = []
            for fact in facts_used:
                char = fact["character"]
                if char not in chars_seen:
                    chars_seen.append(char)

            tabs = st.tabs([f"关于 {c}" for c in chars_seen])
            for tab, char in zip(tabs, chars_seen):
                with tab:
                    char_facts = [f for f in facts_used
                                  if f["character"] == char]
                    for i, f in enumerate(char_facts, 1):
                        st.markdown(f"**片段 {i}**")
                        st.caption(f["content"][:200] + "...")
                        if i < len(char_facts):
                            st.divider()

        # 标签
        tags = result.get("tags", [])
        if tags:
            st.markdown("#### 🏷️ 话题标签")
            st.markdown("  ".join(tags))

        # 一键复制：拼成纯文本
        st.markdown("---")
        full_text = f"【{params.get('char_a')} × {params.get('char_b')}】{params.get('topic')}\n\n"
        full_text += f"{result.get('opening','')}\n\n"
        for turn in dialogue:
            full_text += f"{turn['speaker']}：{turn['content']}\n\n"
        full_text += f"{result.get('ending','')}\n\n"
        full_text += "  ".join(result.get("tags", []))
        st.text_area("📋 复制全文", value=full_text, height=200)