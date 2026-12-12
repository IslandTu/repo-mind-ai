from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import Repository
from app.schemas.repos import RepoCreate, RepoResponse

router = APIRouter()


@router.post("")
async def create_repo(
    payload: RepoCreate, db: Session = Depends(get_db)
) -> RepoResponse:
    repo = Repository(name=payload.name, owner=payload.owner)
    db.add(repo)
    db.commit()
    db.refresh(repo)
    return repo


@router.get("", response_model=list[RepoResponse])
async def get_repo_list(db: Session = Depends(get_db)) -> list[RepoResponse]:
    return db.query(Repository).all()


@router.get("/{repo_id}", response_model=RepoResponse)
async def get_repo(repo_id: UUID, db: Session = Depends(get_db)) -> RepoResponse:
    # repo = db.query(Repository).filter(Repository.id == repo_id).first()
    repo = db.get(Repository, repo_id)
    if repo is None:
        raise HTTPException(status_code=404, detail="仓库不存在")
    return repo


@router.delete("/{repo_id}", status_code=204)
async def delete_repo(repo_id: UUID, db: Session = Depends(get_db)) -> None:
    # repo = db.query(Repository).filter(Repository.id == repo_id).first()
    repo = db.get(Repository, repo_id)
    if repo is None:
        raise HTTPException(status_code=404, detail="仓库不存在")
    db.delete(repo)
    db.commit()
