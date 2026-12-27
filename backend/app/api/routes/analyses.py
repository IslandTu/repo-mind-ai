"""
分析结果的 API 路由（P5）。

职责：提供"按 id 查单条分析记录"的接口，供前端/调用方在拿到 analysis_id 后回查详情。
挂在 main.py 的 prefix="/api/analyses" 下（K17）：
- GET /api/analyses/{analysis_id} -> 单条分析记录（含 input_snapshot / result_json / model_name 等）。

为什么单独一个路由文件而不是塞进 issues.py：
分析结果是独立资源（以后 PR/CI 分析也会查详情），URL 前缀是 /api/analyses 而不是 /api/issues，
单独一个 APIRouter 挂载最清晰。
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.models import AnalysisResult
from app.db.session import get_db
from app.schemas.analyses import AnalysisResultResponse


router = APIRouter()


@router.get("/{analysis_id}", response_model=AnalysisResultResponse)
def get_analysis_result(
    analysis_id: UUID, db: Session = Depends(get_db)
) -> AnalysisResultResponse:
    """查询单条分析记录：GET /api/analyses/{analysis_id}。

    analysis_id —— 路径参数，UUID 类型（非法 UUID 由 FastAPI 自动返回 422）。
    查数据库是同步操作，所以用 def（K25）。
    """
    # db.get 按主键查，查不到返回 None（K18）；AnalysisResult 的主键是 UUID 的 id
    analysis_result = db.get(AnalysisResult, analysis_id)
    if analysis_result is None:
        # 找不到返回 404，而不是 200 + null
        raise HTTPException(status_code=404, detail="分析结果不存在")
    # 直接返回 ORM 对象：response_model 里的 from_attributes=True 负责从 ORM 属性构造响应（P2）
    return analysis_result
