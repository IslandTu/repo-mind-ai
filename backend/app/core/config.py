"""
应用配置模块：集中管理所有"可配置的值"（数据库地址、密钥、API Key……）。

为什么用 pydantic-settings：
- 自动从【环境变量】→【.env 文件】→【代码默认值】三层取配置，优先级从高到低。
- 这解决了"key 不能写死在代码里"的痛点：.env 已被 .gitignore 忽略，密钥安全。
- 以后新增配置项（GitHub Token、LLM API Key）只需在 Settings 里加一个字段，其余自动生效。
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用全局配置：从环境变量 + .env 文件读取."""

    # --- LLM 配置（P4）：对应 .env 里的 LLM_API_KEY / LLM_BASE_URL / LLM_MODEL ---
    # 三层取值优先级：环境变量 > .env > 这里的默认值（K29）。
    # 注意：base_url 要包含完整前缀（含版本段），客户端会固定拼 /chat/completions（K31）。
    llm_api_key: str | None = None  # API Key；None 表示没配，LLMClient 会走无 key 降级
    llm_base_url: str = "https://ark.cn-beijing.volces.com/api/coding/v3"
    llm_model: str = "deepseek-v4.1-flash-1214"

    database_url: str = "sqlite:///./repo_mind.db"
    # └─ 默认值兜底：SQLite 就一个文件，路径相对于【启动时的工作目录】。
    #    以后换 PostgreSQL 只需改成 postgresql://user:pass@host:5432/dbname，业务代码不用动
    #    （这就是 ORM 的好处，见 K10）。

    model_config = SettingsConfigDict(
        # env_file 相对【启动时的工作目录】找（不是相对本文件，K32）：
        # 从 backend/ 启动时读 ../.env（仓库根目录）；也兼容放在 backend/.env，后者优先级更高
        env_file=(
            "../.env",
            ".env",
        ),
    )


# 模块级单例：整个进程只有一个 settings，到处 import 它都是同一份配置。
settings = Settings()
