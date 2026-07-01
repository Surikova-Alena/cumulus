from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.database import get_db
from db.models import Folder, FolderGroup, File, Tag
from db.schemas import (
    FolderOut, FolderCreate, FolderRename, FolderGroupOut, GroupCreate,
    SortResult, SortResultItem,
)
from cv import categorizer

router = APIRouter(prefix="/api/folders", tags=["folders"])

@router.get("/groups", response_model=list[FolderGroupOut])
async def list_groups(db: AsyncSession = Depends(get_db)):
    return (await db.execute(select(FolderGroup).order_by(FolderGroup.name))).scalars().all()

@router.post("/groups", response_model=FolderGroupOut)
async def create_group(body: GroupCreate, db: AsyncSession = Depends(get_db)):
    exists = (await db.execute(
        select(FolderGroup).where(FolderGroup.name == body.name)
    )).scalar_one_or_none()
    if exists:
        raise HTTPException(400, "Group already exists")
    g = FolderGroup(name=body.name)
    db.add(g)
    await db.commit()
    await db.refresh(g)
    return g

@router.delete("/groups/{group_id}")
async def delete_group(group_id: int, db: AsyncSession = Depends(get_db)):
    g = await db.get(FolderGroup, group_id)
    if not g:
        raise HTTPException(404, "Group not found")
    await db.delete(g)
    await db.commit()
    return {"deleted": group_id}

@router.get("", response_model=list[FolderOut])
async def list_folders(db: AsyncSession = Depends(get_db)):
    return (await db.execute(select(Folder).order_by(Folder.name))).scalars().all()

@router.post("", response_model=FolderOut)
async def create_folder(body: FolderCreate, db: AsyncSession = Depends(get_db)):
    exists = (await db.execute(
        select(Folder).where(Folder.name == body.name)
    )).scalar_one_or_none()
    if exists:
        raise HTTPException(400, "Folder already exists")
    f = Folder(name=body.name, group_id=body.group_id)
    db.add(f)
    await db.commit()
    await db.refresh(f)
    return f

@router.patch("/{folder_id}", response_model=FolderOut)
async def rename_folder(folder_id: int, body: FolderRename, db: AsyncSession = Depends(get_db)):
    f = await db.get(Folder, folder_id)
    if not f:
        raise HTTPException(404, "Folder not found")
    old_name = f.name
    f.name = body.name

    files = (await db.execute(select(File).where(File.folder == old_name))).scalars().all()
    for fl in files:
        fl.folder = body.name
    await db.commit()
    await db.refresh(f)
    return f

@router.delete("/{folder_id}")
async def delete_folder(folder_id: int, db: AsyncSession = Depends(get_db)):
    f = await db.get(Folder, folder_id)
    if not f:
        raise HTTPException(404, "Folder not found")

    files = (await db.execute(select(File).where(File.folder == f.name))).scalars().all()
    for fl in files:
        fl.folder = "/"
    await db.delete(f)
    await db.commit()
    return {"deleted": folder_id}

async def _ensure_folder(db: AsyncSession, name: str):
    exists = (await db.execute(select(Folder).where(Folder.name == name))).scalar_one_or_none()
    if not exists:
        db.add(Folder(name=name))

@router.post("/autosort", response_model=SortResult)
async def autosort(db: AsyncSession = Depends(get_db)):
    files = (await db.execute(select(File).where(File.folder == "/"))).scalars().all()

    for cat in categorizer.all_categories():
        await _ensure_folder(db, cat)
    await db.commit()

    items: list[SortResultItem] = []
    for f in files:
        try:
            if f.type == "video":
                res = categorizer.categorize_video(f.path)
            elif f.type == "image":
                res = categorizer.categorize_image(f.path)
            else:
                res = {"category": categorizer.CATEGORY_OTHER,
                       "reason": "type", "detail": "non-media"}
        except Exception as e:
            res = {"category": categorizer.CATEGORY_OTHER,
                   "reason": "error", "detail": str(e)[:80]}

        f.folder = res["category"]
        await _ensure_folder(db, res["category"])
        db.add(Tag(file_id=f.id, label=res["category"],
                   confidence=1.0, source="cv"))
        items.append(SortResultItem(
            file_id=f.id, name=f.name, category=res["category"],
            reason=res["reason"], detail=res["detail"],
        ))

    await db.commit()
    return SortResult(moved=len(items), items=items)
