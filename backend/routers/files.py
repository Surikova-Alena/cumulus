import shutil
from pathlib import Path
from fastapi import APIRouter, UploadFile, File as UFile, Depends, HTTPException, Form
from fastapi.responses import FileResponse
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db.database import get_db
from db.models import File, Tag
from db.schemas import FileOut, TagCreate, TagOut, MoveFile
from config import UPLOAD_DIR, IMAGE_EXTS, VIDEO_EXTS

router = APIRouter(prefix="/api/files", tags=["files"])

def _classify_type(ext: str) -> str:
    ext = ext.lower()
    if ext in IMAGE_EXTS:
        return "image"
    if ext in VIDEO_EXTS:
        return "video"
    return "other"

@router.post("", response_model=FileOut)
async def upload_file(
    file: UploadFile = UFile(...),
    folder: str = Form("/"),
    db: AsyncSession = Depends(get_db),
):
    ext = Path(file.filename).suffix
    dest = UPLOAD_DIR / file.filename

    i = 1
    while dest.exists():
        dest = UPLOAD_DIR / f"{Path(file.filename).stem}_{i}{ext}"
        i += 1
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    record = File(
        name=dest.name,
        path=str(dest),
        type=_classify_type(ext),
        mime=file.content_type or "",
        size=dest.stat().st_size,
        folder=folder,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record, attribute_names=["tags"])
    return record

@router.get("", response_model=list[FileOut])
async def list_files(
    folder: str | None = None,
    q: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(File).options(selectinload(File.tags)).order_by(File.created_at.desc())
    if folder:
        stmt = stmt.where(File.folder == folder)
    rows = (await db.execute(stmt)).scalars().all()

    if q:
        ql = q.lower()
        rows = [
            f for f in rows
            if ql in f.name.lower()
            or any(ql in t.label.lower() for t in f.tags)
        ]
    return rows

@router.get("/{file_id}/raw")
async def get_raw(file_id: int, db: AsyncSession = Depends(get_db)):
    f = await db.get(File, file_id)
    if not f:
        raise HTTPException(404, "File not found")
    return FileResponse(f.path, filename=f.name)

@router.delete("/{file_id}")
async def delete_file(file_id: int, db: AsyncSession = Depends(get_db)):
    f = await db.get(File, file_id)
    if not f:
        raise HTTPException(404, "File not found")
    Path(f.path).unlink(missing_ok=True)
    await db.delete(f)
    await db.commit()
    return {"deleted": file_id}

@router.post("/{file_id}/tags", response_model=TagOut)
async def add_tag(
    file_id: int, body: TagCreate, db: AsyncSession = Depends(get_db)
):
    f = await db.get(File, file_id)
    if not f:
        raise HTTPException(404, "File not found")
    tag = Tag(file_id=file_id, label=body.label, confidence=1.0, source="manual")
    db.add(tag)
    await db.commit()
    await db.refresh(tag)
    return tag

@router.post("/{file_id}/move", response_model=FileOut)
async def move_file(
    file_id: int, body: MoveFile, db: AsyncSession = Depends(get_db)
):
    f = await db.get(File, file_id)
    if not f:
        raise HTTPException(404, "File not found")
    f.folder = body.folder
    await db.commit()
    await db.refresh(f, attribute_names=["tags"])
    return f
