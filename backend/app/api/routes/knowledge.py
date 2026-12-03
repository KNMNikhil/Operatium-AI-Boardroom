"""Manage the documents the executives retrieve from."""

from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field

from app.constants import EXECUTIVE_ROLES, RED_TEAM
from app.db import vector_store
from app.db.document_processor import extract_text_from_file, source_slug_from_filename
from app.dependencies import limiter

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])

VALID_ROLES = [*EXECUTIVE_ROLES, RED_TEAM, "all"]
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


class DocumentsRequest(BaseModel):
    texts: list[str] = Field(..., min_length=1, max_length=100)
    role: str = Field(default="all", max_length=50)
    tags: list[str] = Field(default_factory=list, max_length=20)
    doc_type: str = Field(default="general", pattern="^(general|startup)$")
    startup_id: Optional[str] = Field(default=None, max_length=36)


class AddDocumentsRequest(DocumentsRequest):
    source: str = Field(default="", max_length=100)


class AddDocumentsResponse(BaseModel):
    chunks_inserted: int
    source: str
    role: str


class DeleteResponse(BaseModel):
    deleted: int
    source: str


class SourceSummary(BaseModel):
    source: str
    role: str
    doc_type: str
    chunk_count: int


def validate_target(role: str, doc_type: str, startup_id: Optional[str]) -> None:
    if role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role {role!r}. Valid roles: {VALID_ROLES}")
    if doc_type == "startup" and not startup_id:
        raise HTTPException(status_code=400, detail="startup_id is required when doc_type='startup'")


@router.get("/roles")
@limiter.limit("60/minute")
async def get_valid_roles(request: Request, response: Response):
    response.headers["Cache-Control"] = "public, max-age=3600"
    return {"roles": VALID_ROLES}


@router.get("/sources", response_model=list[SourceSummary])
@limiter.limit("30/minute")
async def list_sources(request: Request):
    return await vector_store.list_sources()


@router.post("/add", response_model=AddDocumentsResponse)
@limiter.limit("10/minute")
async def add_documents(request: Request, payload: AddDocumentsRequest):
    validate_target(payload.role, payload.doc_type, payload.startup_id)
    inserted = await vector_store.add_documents(**payload.model_dump())
    return AddDocumentsResponse(chunks_inserted=inserted, source=payload.source, role=payload.role)


@router.post("/bulk-import", response_model=AddDocumentsResponse)
@limiter.limit("5/minute")
async def bulk_import(
    request: Request,
    file: UploadFile = File(...),
    role: str = Form("all"),
    tags: str = Form(""),
    doc_type: str = Form("general"),
    startup_id: Optional[str] = Form(None),
    source_override: Optional[str] = Form(None),
):
    """Upload a PDF, Markdown or text file. `tags` is comma separated."""
    validate_target(role, doc_type, startup_id)
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File is larger than 10 MB")

    filename = file.filename or "upload"
    try:
        text = extract_text_from_file(data, filename)
    except ValueError as e:
        raise HTTPException(status_code=415, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Could not read the file: {e}")
    if not text.strip():
        raise HTTPException(status_code=422, detail="The file contains no extractable text")

    source = source_override or source_slug_from_filename(filename)
    inserted = await vector_store.add_documents(
        texts=[text],
        role=role,
        source=source,
        tags=[tag.strip() for tag in tags.split(",") if tag.strip()],
        doc_type=doc_type,
        startup_id=startup_id,
    )
    return AddDocumentsResponse(chunks_inserted=inserted, source=source, role=role)


# Startup memory sources contain slashes, hence the path converter.
@router.delete("/delete/{source:path}", response_model=DeleteResponse)
@limiter.limit("10/minute")
async def delete_document(request: Request, source: str):
    return DeleteResponse(deleted=await vector_store.delete_document(source), source=source)


@router.post("/reindex/{source:path}", response_model=AddDocumentsResponse)
@limiter.limit("5/minute")
async def reindex_document(request: Request, source: str, payload: DocumentsRequest):
    validate_target(payload.role, payload.doc_type, payload.startup_id)
    options = payload.model_dump(exclude={"texts"})
    inserted = await vector_store.reindex_document(source, payload.texts, **options)
    return AddDocumentsResponse(chunks_inserted=inserted, source=source, role=payload.role)
