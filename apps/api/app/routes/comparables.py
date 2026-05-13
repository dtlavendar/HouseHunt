from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import PriceComparable
from app.schemas import ComparableOut, Envelope


router = APIRouter()


@router.get("/{zip_code}", response_model=Envelope)
def get_comparables(zip_code: str, db: Session = Depends(get_db)) -> Envelope:
    rows = db.scalars(
        select(PriceComparable).where(PriceComparable.zip == zip_code)
    ).all()
    return Envelope(data=[ComparableOut.model_validate(r).model_dump() for r in rows])
