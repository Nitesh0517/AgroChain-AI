"""Smart Logistics & Transportation router: providers, listings, matching, bookings, routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, get_optional_user
from app.models.models import (
    FarmerProfile,
    Notification,
    TransportBooking,
    TransportListing,
    TransportProvider,
    User,
)
from app.schemas.schemas import (
    TransportBookingCreate,
    TransportBookingOut,
    TransportBookingStatusUpdate,
    TransportListingCreate,
    TransportListingOut,
    TransportProviderOut,
)
from app.utils.geo import (
    estimate_transport_cost,
    estimated_road_distance_km,
    interpolated_route_points,
)

router = APIRouter(prefix="/api/logistics", tags=["Smart Logistics"])


@router.get("/providers", response_model=list[TransportProviderOut])
def list_providers(db: Session = Depends(get_db)):
    rows = db.query(TransportProvider).order_by(TransportProvider.rating.desc()).all()
    return [TransportProviderOut.model_validate(r) for r in rows]


@router.get("/listings")
def list_transport_listings(
    destination: Optional[str] = None,
    min_capacity: float = Query(default=0.0, ge=0),
    refrigerated_only: bool = False,
    quantity_quintals: float = Query(default=15.0, gt=0),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    profile = None
    if current_user:
        profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()
    origin_lat = profile.latitude if profile and profile.latitude is not None else 26.7271
    origin_lng = profile.longitude if profile and profile.longitude is not None else 88.3953

    q = (
        db.query(TransportListing, TransportProvider)
        .join(TransportProvider, TransportProvider.id == TransportListing.provider_id)
    )
    if destination:
        q = q.filter(TransportListing.destination_market.ilike(f"%{destination}%"))
    if min_capacity > 0:
        q = q.filter(TransportListing.available_capacity_quintals >= min_capacity)
    if refrigerated_only:
        q = q.filter(TransportListing.is_refrigerated == True)

    rows = q.order_by(TransportListing.available_date.asc()).all()
    items = []
    for lst, prov in rows:
        pickup_dist = estimated_road_distance_km(origin_lat, origin_lng, lst.origin_lat, lst.origin_lng)
        haul_dist = estimated_road_distance_km(origin_lat, origin_lng, lst.destination_lat, lst.destination_lng)
        est_cost = estimate_transport_cost(
            distance_km=haul_dist,
            rate_per_km_inr=lst.rate_per_km_inr,
            base_charge_inr=lst.base_charge_inr,
            quantity_quintals=quantity_quintals,
            capacity_quintals=lst.capacity_quintals,
        )

        # Transparent matching score (0-100) using distance, capacity fit, destination match, vehicle suitability
        dist_score = max(10.0, 40.0 - min(30.0, pickup_dist * 0.25))
        cap_fit = 25.0 if lst.available_capacity_quintals >= quantity_quintals else 5.0
        dest_bonus = 15.0 if (destination and destination.lower() in lst.destination_market.lower()) else 7.0
        reefer_bonus = 10.0 if lst.is_refrigerated else 5.0
        rating_bonus = min(10.0, (prov.rating / 5.0) * 10.0)
        match_score = round(min(100.0, dist_score + cap_fit + dest_bonus + reefer_bonus + rating_bonus), 1)

        item = TransportListingOut(
            id=lst.id,
            provider_id=prov.id,
            provider_name=prov.name,
            provider_phone=prov.contact_phone,
            provider_rating=prov.rating,
            vehicle_type=lst.vehicle_type,
            vehicle_number=lst.vehicle_number,
            origin_location=lst.origin_location,
            origin_lat=lst.origin_lat,
            origin_lng=lst.origin_lng,
            destination_market=lst.destination_market,
            destination_lat=lst.destination_lat,
            destination_lng=lst.destination_lng,
            capacity_quintals=lst.capacity_quintals,
            available_capacity_quintals=lst.available_capacity_quintals,
            rate_per_km_inr=lst.rate_per_km_inr,
            base_charge_inr=lst.base_charge_inr,
            is_refrigerated=lst.is_refrigerated,
            available_date=lst.available_date,
            status=lst.status,
            is_demo=lst.is_demo,
            estimated_distance_km=haul_dist,
            estimated_cost_inr=est_cost,
            match_score=match_score,
        ).model_dump()
        item["route_waypoints"] = interpolated_route_points(
            origin_lat, origin_lng, lst.destination_lat, lst.destination_lng, steps=6
        )
        item["pickup_distance_km"] = pickup_dist
        items.append(item)

    items.sort(key=lambda x: x["match_score"], reverse=True)
    return {
        "listings": items,
        "origin": {"lat": origin_lat, "lng": origin_lng},
        "route_note": "Routes shown are estimated straight-line corridors (1.28× road distance factor). Live vehicle GPS is not active in demo mode.",
        "data_source": "DEMO DATA",
    }


@router.post("/listings", status_code=status.HTTP_201_CREATED)
def create_listing(
    payload: TransportListingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    provider = None
    if payload.provider_id:
        provider = db.query(TransportProvider).filter(TransportProvider.id == payload.provider_id).first()
    if not provider:
        provider = db.query(TransportProvider).order_by(TransportProvider.id.asc()).first()
    if not provider:
        raise HTTPException(status_code=400, detail="No transport provider available.")

    avail = payload.available_capacity_quintals or payload.capacity_quintals
    if avail > payload.capacity_quintals:
        avail = payload.capacity_quintals

    listing = TransportListing(
        provider_id=provider.id,
        created_by_user_id=current_user.id,
        vehicle_type=payload.vehicle_type,
        vehicle_number=payload.vehicle_number.upper().strip(),
        origin_location=payload.origin_location,
        origin_lat=payload.origin_lat,
        origin_lng=payload.origin_lng,
        destination_market=payload.destination_market,
        destination_lat=payload.destination_lat,
        destination_lng=payload.destination_lng,
        capacity_quintals=payload.capacity_quintals,
        available_capacity_quintals=avail,
        rate_per_km_inr=payload.rate_per_km_inr,
        base_charge_inr=payload.base_charge_inr,
        is_refrigerated=payload.is_refrigerated,
        available_date=payload.available_date,
        status="Available",
        is_demo=False,
    )
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return {"id": listing.id, "message": "Transport listing created.", "vehicle_number": listing.vehicle_number}


@router.post("/bookings", response_model=TransportBookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: TransportBookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    listing = db.query(TransportListing).filter(TransportListing.id == payload.listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Transport listing not found.")
    if listing.status in ("Completed", "Booked") or listing.available_capacity_quintals <= 0:
        raise HTTPException(
            status_code=400,
            detail="This transport listing is no longer available for new bookings.",
        )
    if payload.quantity_quintals > listing.available_capacity_quintals:
        raise HTTPException(
            status_code=400,
            detail=f"Requested {payload.quantity_quintals} qtl exceeds available capacity ({listing.available_capacity_quintals} qtl).",
        )

    provider = db.query(TransportProvider).filter(TransportProvider.id == listing.provider_id).first()
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()
    olat = profile.latitude if profile and profile.latitude is not None else listing.origin_lat
    olng = profile.longitude if profile and profile.longitude is not None else listing.origin_lng

    dist_km = estimated_road_distance_km(olat, olng, listing.destination_lat, listing.destination_lng)
    cost_inr = estimate_transport_cost(
        distance_km=dist_km,
        rate_per_km_inr=listing.rate_per_km_inr,
        base_charge_inr=listing.base_charge_inr,
        quantity_quintals=payload.quantity_quintals,
        capacity_quintals=listing.capacity_quintals,
    )

    booking = TransportBooking(
        user_id=current_user.id,
        listing_id=listing.id,
        crop_name=payload.crop_name,
        quantity_quintals=payload.quantity_quintals,
        pickup_location=payload.pickup_location,
        delivery_destination=payload.delivery_destination,
        pickup_date=payload.pickup_date,
        estimated_distance_km=dist_km,
        estimated_cost_inr=cost_inr,
        status="Requested",
        notes=payload.notes,
    )
    listing.available_capacity_quintals = round(
        max(0.0, listing.available_capacity_quintals - payload.quantity_quintals), 1
    )
    if listing.available_capacity_quintals <= 0:
        listing.status = "Booked"

    db.add(booking)
    db.add(
        Notification(
            user_id=current_user.id,
            title=f"Booking Requested: {payload.crop_name}",
            message=f"Requested {payload.quantity_quintals} qtl via {provider.name if provider else 'Carrier'} to {payload.delivery_destination}. Est. freight: ₹{cost_inr:,.0f}.",
            category="logistics",
            severity="success",
            is_demo=False,
        )
    )
    db.commit()
    db.refresh(booking)

    return TransportBookingOut(
        id=booking.id,
        listing_id=listing.id,
        provider_name=provider.name if provider else "Transport Provider",
        vehicle_type=listing.vehicle_type,
        vehicle_number=listing.vehicle_number,
        crop_name=booking.crop_name,
        quantity_quintals=booking.quantity_quintals,
        pickup_location=booking.pickup_location,
        delivery_destination=booking.delivery_destination,
        pickup_date=booking.pickup_date,
        estimated_distance_km=booking.estimated_distance_km,
        estimated_cost_inr=booking.estimated_cost_inr,
        status=booking.status,
        notes=booking.notes,
        created_at=booking.created_at,
        updated_at=booking.updated_at,
    )


@router.get("/bookings", response_model=list[TransportBookingOut])
def list_my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(TransportBooking, TransportListing, TransportProvider)
        .join(TransportListing, TransportListing.id == TransportBooking.listing_id)
        .join(TransportProvider, TransportProvider.id == TransportListing.provider_id)
        .filter(TransportBooking.user_id == current_user.id)
        .order_by(TransportBooking.created_at.desc())
        .all()
    )
    return [
        TransportBookingOut(
            id=b.id,
            listing_id=l.id,
            provider_name=p.name,
            vehicle_type=l.vehicle_type,
            vehicle_number=l.vehicle_number,
            crop_name=b.crop_name,
            quantity_quintals=b.quantity_quintals,
            pickup_location=b.pickup_location,
            delivery_destination=b.delivery_destination,
            pickup_date=b.pickup_date,
            estimated_distance_km=b.estimated_distance_km,
            estimated_cost_inr=b.estimated_cost_inr,
            status=b.status,
            notes=b.notes,
            created_at=b.created_at,
            updated_at=b.updated_at,
        )
        for b, l, p in rows
    ]


@router.patch("/bookings/{booking_id}/status")
def update_booking_status(
    booking_id: int,
    payload: TransportBookingStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    booking = db.query(TransportBooking).filter(TransportBooking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found.")
    if booking.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to modify this booking.")

    old_status = booking.status
    if old_status in ("Cancelled", "Delivered") and payload.status != old_status:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot change status of a {old_status.lower()} booking.",
        )
    booking.status = payload.status
    if payload.status == "Cancelled" and old_status != "Cancelled":
        listing = db.query(TransportListing).filter(TransportListing.id == booking.listing_id).first()
        if listing:
            listing.available_capacity_quintals = min(
                listing.capacity_quintals,
                round(listing.available_capacity_quintals + booking.quantity_quintals, 1),
            )
            listing.status = "Available"

    db.commit()
    return {"id": booking.id, "status": booking.status}
