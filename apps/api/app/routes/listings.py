import hashlib
import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Listing, ModerationQueue, Report
from app.schemas import (
    Envelope,
    ListingDetail,
    ListingOut,
    ListingSubmitIn,
    ReportIn,
)
from app.scoring import price_score_label


router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


def _serialize(listing: Listing) -> dict:
    out = ListingOut.model_validate(listing).model_dump()
    out["price_score_label"] = price_score_label(listing.price_score)
    return out


@router.get("/search", response_model=Envelope)
@limiter.limit("60/minute")
def search(
    request: Request,
    location: str | None = None,
    radius_miles: int = Query(10, ge=1, le=50),
    listing_type: Literal["rent", "sale"] | None = None,
    price_min: int | None = Query(None, ge=0),
    price_max: int | None = Query(None, ge=0),
    bedrooms: int | None = Query(None, ge=0, le=20),
    bathrooms: float | None = Query(None, ge=0, le=20),
    pets: bool | None = None,
    parking: bool | None = None,
    laundry: bool | None = None,
    deals_only: bool = False,
    page: int = Query(1, ge=1),
    per_page: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> Envelope:
    now = datetime.now(timezone.utc)

    # Aggregated listings are always shown; user submissions require is_moderated=true.
    stmt = select(Listing).where(
        Listing.is_active.is_(True),
        ((Listing.source != "user_submitted") | (Listing.is_moderated.is_(True))),
        ((Listing.expires_at.is_(None)) | (Listing.expires_at > now)),
    )

    if listing_type:
        stmt = stmt.where(Listing.listing_type == listing_type)
    if price_min is not None:
        stmt = stmt.where(Listing.price >= price_min)
    if price_max is not None:
        stmt = stmt.where(Listing.price <= price_max)
    if bedrooms is not None:
        stmt = stmt.where(Listing.bedrooms == bedrooms)
    if bathrooms is not None:
        stmt = stmt.where(Listing.bathrooms >= bathrooms)
    if pets:
        stmt = stmt.where(Listing.amenities["pets"].as_boolean().is_(True))
    if parking:
        stmt = stmt.where(Listing.amenities["parking"].as_boolean().is_(True))
    if laundry:
        stmt = stmt.where(Listing.amenities["laundry"].as_boolean().is_(True))
    if deals_only:
        stmt = stmt.where(Listing.price_score < 0)

    # Geo filter — supports "lat,lng" or zip/city string fallback.
    if location:
        if "," in location and all(p.strip().lstrip("-").replace(".", "").isdigit() for p in location.split(",")[:2]):
            lat_s, lng_s = [p.strip() for p in location.split(",")[:2]]
            radius_m = radius_miles * 1609.34
            stmt = stmt.where(
                func.ST_DWithin(
                    Listing.location,
                    func.ST_SetSRID(func.ST_MakePoint(float(lng_s), float(lat_s)), 4326),
                    radius_m,
                )
            )
        elif location.strip().isdigit() and len(location.strip()) == 5:
            stmt = stmt.where(Listing.zip == location.strip())
        else:
            # City name (case-insensitive substring)
            stmt = stmt.where(func.lower(Listing.city).contains(location.lower().split(",")[0].strip()))

    stmt = stmt.order_by(Listing.price_score.asc().nulls_last(), Listing.ingested_at.desc())

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.offset((page - 1) * per_page).limit(per_page)).all()

    return Envelope(
        data=[_serialize(r) for r in rows],
        meta={"total": total, "page": page, "per_page": per_page},
    )


@router.get("/{listing_id}", response_model=Envelope)
def get_listing(listing_id: uuid.UUID, db: Session = Depends(get_db)) -> Envelope:
    listing = db.get(Listing, listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    detail = ListingDetail.model_validate(listing).model_dump()
    detail["price_score_label"] = price_score_label(listing.price_score)
    return Envelope(data=detail)


@router.post("/submit", response_model=Envelope)
@limiter.limit("5/minute")
def submit(
    request: Request, payload: ListingSubmitIn, db: Session = Depends(get_db)
) -> Envelope:
    if payload.honeypot:
        # Bot detection: pretend success but skip insert.
        return Envelope(data={"submitted": True})

    listing = Listing(
        source="user_submitted",
        listing_type=payload.listing_type,
        address_raw=payload.address,
        city=payload.city,
        state=payload.state,
        zip=payload.zip,
        price=payload.price,
        bedrooms=payload.bedrooms,
        bathrooms=payload.bathrooms,
        sqft=payload.sqft,
        amenities=payload.amenities,
        description=payload.description,
        photos=payload.photos,
        contact_method=payload.contact_method,
        is_active=True,
        is_moderated=False,
    )
    db.add(listing)
    db.flush()
    db.add(ModerationQueue(listing_id=listing.id, status="pending"))
    db.commit()
    return Envelope(data={"id": str(listing.id), "submitted": True})


@router.post("/{listing_id}/report", response_model=Envelope)
@limiter.limit("10/minute")
def report(
    request: Request,
    listing_id: uuid.UUID,
    payload: ReportIn,
    db: Session = Depends(get_db),
) -> Envelope:
    listing = db.get(Listing, listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    ip = request.client.host if request.client else ""
    ip_hash = hashlib.sha256(ip.encode()).hexdigest() if ip else None

    db.add(Report(listing_id=listing_id, reason=payload.reason, ip_hash=ip_hash))
    db.flush()

    report_count = db.scalar(
        select(func.count(Report.id)).where(Report.listing_id == listing_id)
    )
    if report_count and report_count >= 5:
        listing.is_active = False
    db.commit()
    return Envelope(data={"reported": True})
