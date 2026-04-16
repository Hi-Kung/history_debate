# 🎭 跨时空历史人物辩论生成器

> 让诸葛亮与乔布斯辩论创新，让武则天与拿破仑交锋领导力——AI 驱动的历史人物跨时空对话生成器。

---

## ✨ 功能特性

- **8 位历史人物**：诸葛亮、武则天、苏轼、乔布斯、毛泽东、达芬奇、孔子、拿破仑
- **3 种对话风格**：无厘头搞笑 / 严肃辩论 / 戏剧冲突
- **RAG 史实增强**：可选开启，从本地知识库检索历史资料注入 Prompt，让对话有据可查
- **预设 + 自定义辩题**：覆盖人生哲学、领导力、技术与人文三大类，也支持自由输入
- **可调对话轮数**：4～10 轮，灵活控制内容长度
- **一键复制全文**：生成完毕即可导出纯文本，方便二次创作
- **史实来源展示**：RAG 模式下展示检索到的原始片段，透明可溯源

---

## 🖼️ 界面预览

![](img/screenshot.png)

![](img/screenshot2.png)



---

## 🏗️ 项目结构

```
.
├── app.py            # Streamlit 主界面
├── generator.py      # 脚本生成逻辑，调用大模型 API
├── rag_engine.py     # RAG 检索引擎（Chroma 向量库 + LangChain）
├── characters.py     # 历史人物数据 & 预设辩题
├── prompts.py        # 风格配置 & Prompt 模板
├── docs/             # 各人物历史资料文本（RAG 知识库原料）
│   ├── zhugeliang.txt
│   ├── jobs.txt
│   └── ...
└── tmp/
    └── chroma_debate/  # 向量库持久化目录（自动生成）
```

---

## 🚀 快速开始

### 1. 克隆仓库

```bash
git clone https://github.com/Hi-Kung/history_debate.git
cd history_debate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置 API Key

本项目默认使用 [SiliconFlow](https://siliconflow.cn) 作为 LLM & Embedding 接口（兼容 OpenAI SDK）。

```bash
export SILICONFLOW_API_KEY="your_api_key_here"
```

或在项目根目录创建 `.env` 文件：

```
SILICONFLOW_API_KEY=your_api_key_here
```

### 4. 准备知识库文档（RAG）

在 `docs/` 目录下放置对应人物的文本文件：

| 文件名 | 人物 |
|--------|------|
| `zhugeliang.txt` | 诸葛亮 |
| `wuzetian.txt` | 武则天 |
| `sushi.txt` | 苏轼 |
| `jobs.txt` | 乔布斯 |
| `maozedong.txt` | 毛泽东 |
| `davinci.txt` | 达芬奇 |
| `kongzi.txt` | 孔子 |
| `napoleon.txt` | 拿破仑 |

文本内容建议包含人物生平、代表事件、思想主张等，每份 500～2000 字为佳。首次启动时会自动构建向量库（约 30 秒），之后复用缓存。

### 5. 启动应用

```bash
streamlit run app.py
```

浏览器打开 `http://localhost:8501` 即可使用。

---

## ⚙️ 技术架构

```
用户选择参数
    │
    ▼
RAG 检索（可选）
  LangChain + Chroma
  ↓ 相关史实片段
    │
    ▼
Prompt 构建（prompts.py）
  人物背景 + 风格指令 + Few-shot 示例 + 史实注入
    │
    ▼
大模型调用（generator.py）
  SiliconFlow → DeepSeek-V3
  JSON 结构化输出
    │
    ▼
Streamlit 渲染（app.py）
  开场 / 对话气泡 / 结尾 / 史实展示 / 标签
```

### 核心技术选型

| 模块 | 技术 |
|------|------|
| 前端界面 | Streamlit |
| 大语言模型 | DeepSeek-V3（via SiliconFlow） |
| Embedding 模型 | BAAI/bge-m3（via SiliconFlow） |
| 向量数据库 | Chroma（本地持久化） |
| RAG 框架 | LangChain |

---

## 🔧 自定义与扩展

### 添加新人物

在 `characters.py` 的 `CHARACTERS` 字典中添加：

```python
"新人物名": {
    "dynasty": "朝代/时代",
    "tags": ["标签1", "标签2"],
    "intro": "一句话简介",
    "prompt_bg": "用于 Prompt 的详细背景描述，决定 AI 如何扮演该人物",
},
```

同时在 `rag_engine.py` 的 `CHAR_TO_FILE` 中注册文档文件名，并在 `docs/` 下放置对应文本。

### 添加新辩题

在 `characters.py` 的 `DEBATE_TOPICS` 中添加新分类或新条目：

```python
"新分类": [
    "辩题一",
    "辩题二",
],
```

### 更换大模型

在 `generator.py` 中修改 `model` 参数，或替换 `client` 的 `base_url` 和 `api_key` 以对接其他 OpenAI 兼容接口（如 OpenAI 官方、Ollama 等）。

### 新增对话风格

在 `prompts.py` 的 `STYLE_CONFIGS` 中添加新风格配置：

```python
"新风格": {
    "label": "🎨 新风格名",
    "system": "系统提示词",
    "style_desc": "风格描述与要求",
    "few_shot": "可选：few-shot 示例",
},
```

---

## 💡 使用技巧

- **开启 RAG** 能让对话更有历史依据，适合严肃辩论风格；关闭 RAG 则创作更自由，适合无厘头风格
- **"换一版"** 按钮在相同参数下重新生成，适合快速筛选满意版本
- **增加对话轮数** 会让内容更充分，但生成时间也会相应增加
- 对于中文内容，bge-m3 的检索效果明显优于通用英文 Embedding 模型

---

## 📄 License

MIT License © 2024
