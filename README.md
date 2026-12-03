# RepoMind AI

仓库的大脑。一个从零开始、亲手构建的全栈 AI Agent 项目：接入 GitHub，分析 Issue / PR / CI，给出结构化建议。

## 路线图

| 阶段 | 内容 | 状态 |
|------|------|------|
| P0 地基 | FastAPI 后端骨架：backend 结构 + uv 环境 | 🚧 进行中（环境已就绪，接口待写） |

## 技术栈

- 后端：Python 3.13 + FastAPI + uvicorn + uv（环境与依赖管理）

## 目录结构

```
repo-mind-ai/
├── README.md          # 项目说明 + 路线图 + 技术栈 + 开发过程记录
└── backend/           # Python 后端（当前 P0）
    ├── pyproject.toml   # 项目声明：名称 / Python 版本范围 / 依赖
    ├── uv.lock          # 依赖锁定文件，保证任何机器安装结果一致
    ├── .python-version  # 固定本项目用 Python 3.13
    └── .venv/           # 虚拟环境（uv 自动管理，不提交 git）
```

## 快速开始

已有代码的新机器（或重装环境）只需一步同步依赖：

```bash
cd backend
uv sync                                  # 按 uv.lock 建 .venv 并安装全部依赖
uv run uvicorn app.main:app --reload    # 启动开发服务器（app/main.py 就绪后可用）
```

打开 http://127.0.0.1:8000 和自动生成的接口文档 http://127.0.0.1:8000/docs 。

## 开发过程记录

按阶段追加，记录"做了什么 / 装了什么 / 踩了什么坑"，保证只看本文件就能重现整个开发过程。

### P0 · 2026-12-04：用 uv 初始化 backend

**背景**：项目按仓库拆成 backend（Python）与 frontend（Node.js）：两种语言依赖互不干扰。

**做了什么**：用 uv 替代 `venv + pip + requirements.txt`，一个工具同时管理虚拟环境、依赖安装与版本锁定。

新老工具的对应关系：

| 以前（pip + venv） | 现在（uv） | 作用 |
|---|---|---|
| `python -m venv .venv` | `uv add` 时自动创建 `.venv` | 虚拟环境照样有，只是不用手动管 |
| `requirements.txt` | `pyproject.toml` | 声明"我要哪些依赖" |
| 无 | `uv.lock` | 记录每个包（含间接依赖）的精确版本，相当于前端的 `package-lock.json` |
| 手动选 Python | `.python-version` | 固定项目用哪个 Python |
| `activate` + `pip install` | `uv add` / `uv sync` / `uv run` | 不需要激活，`uv run` 会自动用项目的 `.venv` |

**执行过的命令**：

```bash
cd backend
uv init --bare                        # 仅生成 pyproject.toml，不生成示例代码
uv python pin 3.13                    # 固定本项目使用 Python 3.13
uv add fastapi "uvicorn[standard]"    # 添加依赖并自动生成 uv.lock
```

**踩过的坑**：

- `uv init --bare` 默认按 uv 自带的 Python 3.14 生成 `requires-python = ">=3.14"`，此时 `uv python pin 3.13` 会报不兼容。
  解决：把 pyproject.toml 的 `requires-python` 改为 `>=3.13` 后再 pin。
  区别：`requires-python` 声明项目支持的版本**范围**，`.python-version` 指定本机实际**使用**的版本。