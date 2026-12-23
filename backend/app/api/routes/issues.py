"""
Issue 的 API 路由（接口层，见 K16）。

职责：把 HTTP 请求 → 查数据库 → 返回 JSON。
关键设计（都是 P3 踩坑总结出的，见对应笔记）：
- repo_id 必须标注 : UUID，FastAPI 才自动校验并转换参数（K18）。
- 同步数据库操作的接口用 def；内部要 await LLM 的 analyze 接口用 async def（K25）。
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.models import Issue, Repository
from app.db.session import get_db
from app.schemas.issues import IssueResponse
from app.schemas.analysis import IssueAnalysisOutput
from app.services.agents.issue_agent import IssueAgent


router = APIRouter()


@router.get("", response_model=list[IssueResponse])
def list_issues(repo_id: UUID, db: Session = Depends(get_db)) -> list[IssueResponse]:
    """列出某个仓库的全部 Issue：GET /api/issues?repo_id={repo_id}。

    repo_id —— 查询参数（不是路径参数），FastAPI 从 query string 解析。
    注意这里是【按 repo_id 过滤出列表】，不是按主键查单条（K18 的 db.get 是主键查询）。
    可能返回空列表 []——仓库还没同步过，或没有 Issue，这不算错误不该 404。
    """
    issues = db.query(Issue).filter(Issue.repo_id == repo_id).all()
    return issues  # FastAPI 按 response_model 把 ORM 对象序列化成 JSON


@router.get("/{issue_id}", response_model=IssueResponse)
def get_issue(issue_id: int, db: Session = Depends(get_db)) -> IssueResponse:
    """查询单条 Issue：GET /api/issues/{issue_id}。

    issue_id —— 路径参数，int 类型。FastAPI 自动校验：不是整数直接 422。
    github_issue_id 是 Issue 的主键（BigInteger=int），所以这里能用 db.get 按主键查。
    """
    issue = db.get(Issue, issue_id)  # 按主键查，查不到返回 None（K18）
    if issue is None:
        raise HTTPException(status_code=404, detail="issue不存在")
    return issue


@router.post("/{issue_id}/analyze", response_model=IssueAnalysisOutput)
async def analyze_issue(
    issue_id: int, db: Session = Depends(get_db)
) -> IssueAnalysisOutput:
    """分析单条 Issue：POST /api/issues/{issue_id}/analyze。

    用 async def 是因为内部要 await IssueAgent.run（LLM 网络调用，K25）。
    issue_id 是 Issue 的主键 github_issue_id（int），FastAPI 自动校验（非法数字 422）。
    """
    # 按主键查 Issue，找不到返回 404（必须在取 issue.repo_id 之前判断，否则 500）
    issue = db.get(Issue, issue_id)
    if issue is None:
        raise HTTPException(status_code=404, detail="issue不存在")
    # 查所属仓库，拼成 "owner/name" 放进上下文给 Agent 参考
    repo = db.get(Repository, issue.repo_id)
    # 组装 input_data：只放 Agent 需要的 Issue 字段（日期转字符串方便序列化）
    input_data = {
        "github_issue_id": issue.github_issue_id,
        "title": issue.title,
        "state": issue.state,
        "author": issue.author,
        "created_at": str(issue.created_at),
    }
    # context：Agent 的额外上下文（仓库名）
    context = {"repo": f"{repo.owner}/{repo.name}"}

    # 创建 Agent 并运行：内部会调 LLM，失败自动回落规则兜底（P4）
    issue_agent = IssueAgent()
    analysis = await issue_agent.run(input_data, context)
    return analysis
