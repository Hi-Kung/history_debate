import os
import json
from openai import OpenAI
from prompts import STYLE_CONFIGS, build_user_prompt
from characters import CHARACTERS
from rag_engine import get_vectorstore, retrieve_facts, format_facts_for_prompt

client = OpenAI(
    api_key=os.environ.get("SILICONFLOW_API_KEY"),
    base_url="https://api.siliconflow.cn/v1"
)

# 在模块加载时初始化向量库（只初始化一次）
_vectorstore = None

def get_vs():
    global _vectorstore
    if _vectorstore is None:
        _vectorstore = get_vectorstore()
    return _vectorstore

def generate_script(char_a: str, char_b: str, topic: str,
                    style: str, rounds: int = 6,
                    use_rag: bool = True) -> dict:
    """
    生成跨时空对话脚本。
    返回 dict，包含 opening/dialogue/ending/tags/facts_used。
    失败时返回 {"error": "错误信息"}。
    """
    cfg  = STYLE_CONFIGS[style]
    bg_a = CHARACTERS.get(char_a, {}).get("prompt_bg", char_a)
    bg_b = CHARACTERS.get(char_b, {}).get("prompt_bg", char_b)

    # ── RAG 检索史实 ─────────────────────────────────
    facts_used = []
    facts_text = ""
    if use_rag:
        try:
            vs     = get_vs()
            facts  = retrieve_facts(topic, [char_a, char_b], vs, k=3)
            facts_used = facts
            facts_text = format_facts_for_prompt(facts)
        except Exception as e:
            # RAG 失败不影响主流程，降级为无 RAG 版本
            print(f"RAG 检索失败（降级为无史实版本）：{e}")

    # ── 构建 Prompt ──────────────────────────────────
    user_prompt = build_user_prompt(
        char_a, char_b, topic, cfg,
        rounds, bg_a, bg_b, facts_text
    )
    print("-----------------")
    print(f"Prompt: {user_prompt}")
    print(f"Prompt 长度: {len(user_prompt)}")
    # ── 调用大模型 ────────────────────────────────────
    max_retries = 3
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model="deepseek-ai/DeepSeek-V3",
                messages=[
                    {"role": "system", "content": cfg["system"]},
                    {"role": "user",   "content": user_prompt},
                ],
                temperature=0.9,
                max_tokens=2000,
            )
            raw = response.choices[0].message.content.strip()

            # 清理可能的 ```json``` 包裹
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            raw = raw.strip()

            result = json.loads(raw)
            result["facts_used"] = facts_used   # 把用到的史实也带回去
            return result

        except json.JSONDecodeError as e:
            if attempt < max_retries - 1:
                print(f"JSON 解析失败，重试中（{attempt+1}/{max_retries}）：{e}")
                # 重试时增强提示词，强调格式错误
                user_prompt += f"\n上一次返回的JSON格式错误：{e}。请修正格式，确保返回严格有效的JSON。"
                continue
            else:
                return {"error": f"JSON 解析失败：{e}。原始输出：{raw}"}
        except Exception as e:
            return {"error": f"生成失败：{e}"}