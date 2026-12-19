"""Crop Quality visual assessment router with secure image upload validation."""

import re
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.ml.crop_quality.analyzer import SUPPORTED_CROPS, analyze_crop_image
from app.models.models import CropQualityAssessment, User
from app.schemas.schemas import CropQualityOut

router = APIRouter(prefix="/api/quality", tags=["Crop Quality"])

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


@router.post("/analyze", response_model=CropQualityOut, status_code=status.HTTP_201_CREATED)
async def analyze_crop_quality(
    crop_name: str = Form(...),
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if image.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Please upload a JPEG, PNG, or WebP image.",
        )

    orig_name = Path(image.filename or "crop.jpg").name
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        ext = ".jpg"

    contents = await image.read()
    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(contents) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    safe_filename = f"{uuid.uuid4().hex}{ext}"
    dest_path = settings.upload_path / safe_filename
    dest_path.write_bytes(contents)

    # Verify it is actually a valid image before running analysis
    try:
        with Image.open(dest_path) as check_img:
            check_img.verify()
    except (UnidentifiedImageError, Exception):
        dest_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail="Invalid or corrupted image file.",
        )

    analysis = analyze_crop_image(dest_path, crop_name=crop_name)

    record = CropQualityAssessment(
        user_id=current_user.id,
        crop_name=analysis["crop_name"],
        image_filename=safe_filename,
        original_filename=orig_name[:200],
        quality_grade=analysis["quality_grade"],
        confidence_score=analysis["confidence_score"],
        observations=analysis["observations"],
        next_steps=analysis["next_steps"],
        metrics_json=analysis["metrics_json"],
        model_mode=analysis["model_mode"],
        disclaimer=analysis["disclaimer"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    out = CropQualityOut.model_validate(record)
    out.image_url = f"/api/quality/images/{record.image_filename}"
    return out


@router.get("/supported-crops")
def get_supported_crops():
    return {"crops": SUPPORTED_CROPS}


@router.get("/history", response_model=list[CropQualityOut])
def get_quality_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(CropQualityAssessment)
        .filter(CropQualityAssessment.user_id == current_user.id)
        .order_by(CropQualityAssessment.created_at.desc())
        .limit(20)
        .all()
    )
    results = []
    for r in rows:
        item = CropQualityOut.model_validate(r)
        item.image_url = f"/api/quality/images/{r.image_filename}"
        results.append(item)
    return results


SAFE_IMAGE_NAME_RE = re.compile(r"^[a-f0-9]{32}\.(jpg|jpeg|png|webp)$")


@router.get("/images/{filename}")
def serve_uploaded_image(filename: str):
    # Strict allowlist prevents path traversal and arbitrary file access
    safe = Path(filename).name
    if not SAFE_IMAGE_NAME_RE.match(safe):
        raise HTTPException(status_code=404, detail="Image not found.")
    target = settings.upload_path / safe
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Image not found.")
    return FileResponse(target, headers={"X-Content-Type-Options": "nosniff"})
