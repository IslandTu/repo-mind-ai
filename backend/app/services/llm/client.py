"""
LLM 客户端：封装"向大模型发一次聊天请求"这件底层事（P4）。

分层思路与 P3 的 GitHubClient 一致（K22）：
- 本文件只管"网络"：拼 URL、带鉴权头、按协议发请求、取响应；
- 上层（agents/issue_agent.py）只管"业务"：组织 prompt、校验输出、兜底。

为什么一个客户端能对接火山方舟 / DeepSeek / OpenAI 等多家厂商：
- 它们都实现了同一套 OpenAI 兼容的 Chat Completions 协议（K27），
  换厂商只改配置里的 base_url / api_key / model 三个值。

为什么直接用 httpx 而不是装 openai SDK：
- 保持零额外依赖（httpx 在 P3 已装），且直接看清 HTTP 协议本身长什么样（K30）。
"""

import json
from typing import Any

import httpx

from app.core.config import settings


class LLMClient:
    """大模型聊天客户端：提供 chat_json（结构化 JSON）与 chat_text（纯文本）两种调用。"""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ):
        # 构造参数是"显式覆盖"（方便测试时注入）；不传就回落到 settings（环境变量 > .env > 默认值，K29）
        # 用 `or` 而不是 `if x is not None`：空字符串也被当作"没传"回落到配置
        self.api_key = api_key or settings.llm_api_key
        # rstrip("/")：去掉末尾斜杠，防止拼出 .../v3//chat/completions 这种双斜杠 URL（K31）
        self.base_url = (base_url or settings.llm_base_url).rstrip("/")
        self.model = model or settings.llm_model

    async def chat_json(self, system_prompt: str, user_payload: dict[str, Any]) -> dict:
        """让模型返回一个 JSON 对象（结构化输出，K28）。

        返回值：解析后的 dict；没配 key 或请求/解析失败时返回 {}，交给上层决定是否走规则兜底（K36）。
        注意："失败返回空"是刻意设计——不能让 LLM 故障把整个接口打崩。
        """
        # 没配 key 直接降级：调用方拿到 {}，会回落到规则兜底
        if not self.api_key:
            return {}

        # 请求体遵循 Chat Completions 协议（K27）：
        # - model：用哪个模型
        # - messages：消息数组（system 定角色规则，user 放真实数据）
        # - response_format：要求模型只返回合法 JSON（结构化输出第一道闸，K35）
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    # 把 dict 序列化成 JSON 字符串塞进 user；
                    # ensure_ascii=False 保住中文不变成 \uXXXX 转义
                    "role": "user",
                    "content": json.dumps(user_payload, ensure_ascii=False),
                },
            ],
            "response_format": {"type": "json_object"},
        }

        # async with：请求结束自动释放连接池；timeout=60 秒（模型推理慢，比普通接口给足时间）
        async with httpx.AsyncClient(timeout=60) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    # Bearer token 鉴权；key 来自配置，绝不写死在代码里（K29）
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    # httpx 用 json= 传 JSON 请求体（不是 body=），会自动设 Content-Type
                    json=payload,
                )
                response.raise_for_status()  # 4xx/5xx 直接抛 HTTPStatusError
                # 响应是 dict 不是 SDK 对象：choices[0].message.content 里是模型输出的 JSON 字符串
                content = response.json()["choices"][0]["message"]["content"]
                return json.loads(content)  # JSON 字符串 -> dict；非法 JSON 会抛 ValueError
            except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
                # 网络错误 / 状态码错误 / 响应结构异常 / JSON 解析失败 → 一律返回 {} 兜底
                # 注意：宽泛 except 会把错误静默吞掉，调试时可临时打印 response.status_code / response.text（K32）
                return {}

    async def chat_text(self, system_prompt: str, user_message: str) -> str:
        """让模型返回纯文本（自由对话用）。失败或无 key 返回 ""。"""
        if not self.api_key:
            return ""

        # 与 chat_json 的区别：不带 response_format（否则模型会被迫输出 JSON）；
        # user 内容直接放原文字符串，不做 json.dumps
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": user_message,
                },
            ],
        }

        async with httpx.AsyncClient(timeout=60) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json=payload,
                )
                response.raise_for_status()
                # 有些响应里 content 可能是 null，用 or "" 兜成空字符串
                content = response.json()["choices"][0]["message"]["content"] or ""
                return str(content)
            except httpx.HTTPStatusError:
                # 状态码错误（如 401/404/429）返回空字符串兜底
                return ""
