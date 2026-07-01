from datetime import datetime
from pydantic import BaseModel

class TagOut(BaseModel):
    id: int
    label: str
    confidence: float
    source: str

    class Config:
        from_attributes = True

class FileOut(BaseModel):
    id: int
    name: str
    type: str
    mime: str
    size: int
    folder: str
    created_at: datetime
    tags: list[TagOut] = []

    class Config:
        from_attributes = True

class TagCreate(BaseModel):
    label: str

class CVRequest(BaseModel):
    file_id: int
    task: str
    models: list[str]
    save_tags: bool = True

class ModelMetric(BaseModel):
    model: str
    inference_ms: float
    fps: float | None = None
    result: dict

class CVResponse(BaseModel):
    task: str
    file_id: int
    output_url: str | None = None
    metrics: list[ModelMetric]

class FolderGroupOut(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True

class FolderOut(BaseModel):
    id: int
    name: str
    group_id: int | None = None

    class Config:
        from_attributes = True

class FolderCreate(BaseModel):
    name: str
    group_id: int | None = None

class FolderRename(BaseModel):
    name: str

class GroupCreate(BaseModel):
    name: str

class MoveFile(BaseModel):
    folder: str

class SortResultItem(BaseModel):
    file_id: int
    name: str
    category: str
    reason: str
    detail: str

class SortResult(BaseModel):
    moved: int
    items: list[SortResultItem]
