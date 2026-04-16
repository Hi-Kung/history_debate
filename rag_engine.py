import os
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
import streamlit as st

SILICONFLOW_KEY = os.environ.get("SILICONFLOW_API_KEY")
BASE_URL        = "https://api.siliconflow.cn/v1"
DOCS_FOLDER     = "./docs"
DB_PATH         = "./tmp/chroma_debate"

# 人物名 → 文件名的映射（characters.py 里的 key → docs/ 里的文件名）
CHAR_TO_FILE = {
    "诸葛亮": "zhugeliang.txt",
    "武则天": "wuzetian.txt",
    "苏轼":   "sushi.txt",
    "乔布斯": "jobs.txt",
    "毛泽东": "maozedong.txt",
    "达芬奇": "davinci.txt",
    "孔子":   "kongzi.txt",
    "拿破仑": "napoleon.txt",
}

def get_embeddings():
    return OpenAIEmbeddings(
        model="BAAI/bge-m3",
        openai_api_key=SILICONFLOW_KEY,
        openai_api_base=BASE_URL
    )

def build_vectorstore() -> Chroma:
    """从 docs/ 目录加载所有人物文档，建立向量库。"""
    documents = []
    for char_name, filename in CHAR_TO_FILE.items():
        filepath = os.path.join(DOCS_FOLDER, filename)
        if not os.path.exists(filepath):
            print(f"警告：找不到 {filepath}，跳过")
            continue
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read().strip()
        documents.append(Document(
            page_content=content,
            metadata={"character": char_name, "source": filename}
        ))

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=300, chunk_overlap=30, length_function=len
    )
    chunks = splitter.split_documents(documents)
    print(f"知识库：{len(documents)} 个人物，{len(chunks)} 个片段")

    vs = Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        persist_directory=DB_PATH
    )
    return vs

def load_vectorstore() -> Chroma:
    """加载已有向量库。"""
    return Chroma(
        persist_directory=DB_PATH,
        embedding_function=get_embeddings()
    )

@st.cache_resource
def get_vectorstore() -> Chroma:
    """自动判断：有向量库就加载，没有就建。"""
    if os.path.exists(DB_PATH) and os.listdir(DB_PATH):
        return load_vectorstore()
    return build_vectorstore()

def retrieve_facts(query: str, char_names: list,
                   vectorstore: Chroma, k: int = 4) -> list[dict]:
    """
    检索与 query 和人物相关的史实片段。
    先按人物名过滤，再做语义检索。
    返回 list of {"character": str, "content": str}
    """
    results = []
    for char in char_names:
        # 使用 metadata 过滤，只检索该人物的片段
        docs = vectorstore.similarity_search(
            query,
            k=k,
            filter={"character": char}
        )
        for doc in docs:
            results.append({
                "character": char,
                "content": doc.page_content,
                "source": doc.metadata.get("source", "")
            })
    return results

def format_facts_for_prompt(facts: list[dict]) -> str:
    """把检索结果格式化成可以注入 Prompt 的文本。"""
    if not facts:
        return ""
    lines = ["以下是两位人物的相关历史资料，请在对话中自然地体现这些内容：\n"]
    current_char = None
    for fact in facts:
        if fact["character"] != current_char:
            current_char = fact["character"]
            lines.append(f"\n【关于{current_char}】")
        lines.append(f"- {fact['content'][:150]}")
    return "\n".join(lines)