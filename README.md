# RepoMind AI

仓库的大脑。一个从零开始、亲手构建的全栈 AI Agent 项目：接入 GitHub，分析 Issue / PR / CI，给出结构化建议。

## 路线图

- [x] v0：项目骨架（FastAPI 后端）
- [ ] v1：接入 GitHub，拉取并展示 Issue
- [ ] v2：AI 分析 Issue（分类 / 优先级 / 建议）
- [ ] v3：问答对话

## 技术栈

- 后端：Python + FastAPI
- 前端：Next.js + TypeScript + Tailwind CSS（后续加入）

## 起步

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```