"""The four /records endpoints."""

from typing import Annotated

import aiosqlite
from fastapi import APIRouter, Depends, HTTPException, Path, status

import database
from auth import verify_token
from schemas import MessageResponse, RecordCreate, RecordResponse

# The dependency is set on the router, so it protects every endpoint below.
router = APIRouter(
    prefix="/records",
    tags=["records"],
    dependencies=[Depends(verify_token)],
    responses={401: {"description": "X-Token header missing or wrong"}},
)

Database = Annotated[aiosqlite.Connection, Depends(database.get_db)]

# SQLite stores integers in 64 bits; a larger id would crash the query.
MAX_ID = 2**63 - 1
RecordId = Annotated[int, Path(ge=-MAX_ID, le=MAX_ID)]

# Shown in Swagger UI for the endpoints that take an id.
NOT_FOUND_DOCS = {404: {"description": "Record with that id does not exist"}}


def record_not_found(record_id: int) -> HTTPException:
    """Build the 404 error shared by the endpoints that take an id."""
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Record with id {record_id} not found",
    )


@router.post("", response_model=RecordResponse, status_code=status.HTTP_201_CREATED)
async def create_record(record: RecordCreate, db: Database) -> dict:
    """Add a financial record."""
    record_id = await database.insert_record(db, record)
    return {"id": record_id, **record.model_dump()}


@router.get("", response_model=list[RecordResponse])
async def list_records(db: Database) -> list[dict]:
    """List all records."""
    return await database.fetch_all_records(db)


@router.get(
    "/{record_id}", response_model=RecordResponse, responses=NOT_FOUND_DOCS
)
async def get_record(record_id: RecordId, db: Database) -> dict:
    """Get one record by its id."""
    record = await database.fetch_record(db, record_id)
    if record is None:
        raise record_not_found(record_id)
    return record


@router.delete(
    "/{record_id}", response_model=MessageResponse, responses=NOT_FOUND_DOCS
)
async def delete_record(record_id: RecordId, db: Database) -> dict[str, str]:
    """Delete one record by its id."""
    if not await database.delete_record(db, record_id):
        raise record_not_found(record_id)
    return {"message": f"Record {record_id} deleted"}
