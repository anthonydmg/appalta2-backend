# app/api/v1/endpoints/field_mapping_uploads.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.field_mapping import FieldMapping
from app.services import auth
from app.services.rustfs import (
    generate_upload_url,
    object_exists,
)

from app.schemas.field_mapping_upload import (
    UploadUrlsRequest,
    UploadUrlsResponse,
    UploadUrlResponse,
    UploadCompleteResponse,
)


router = APIRouter(
    prefix="/field-mappings",
    tags=["Field Mapping Uploads"],
)


# --------------------------------------------------
# Archivos permitidos
# --------------------------------------------------

ALLOWED_FILES = {
    "mosaic_rgb_cog.tif": {
        "folder": "raster",
        "content_type": "image/tiff",
    },
    "trees_ndvi.geojson": {
        "folder": "vectors",
        "content_type": "application/geo+json",
    },
}


def get_field_mapping(
    db: Session,
    storage_id: str,
) -> FieldMapping:

    field_mapping = db.scalar(
        select(FieldMapping).where(
            FieldMapping.storage_id == storage_id
        )
    )

    if field_mapping is None:
        raise HTTPException(
            status_code=404,
            detail="No se encontró el mapeo indicado.",
        )

    return field_mapping


def build_object_key(
    storage_id: str,
    filename: str,
) -> str:

    file_config = ALLOWED_FILES.get(filename)

    if file_config is None:
        raise HTTPException(
            status_code=400,
            detail=f"Archivo no permitido: {filename}",
        )

    return (
        f"mosaics/{storage_id}/"
        f"{file_config['folder']}/"
        f"{filename}"
    )


# --------------------------------------------------
# 1. Generar URLs prefirmadas
# --------------------------------------------------

@router.post(
    "/{storage_id}/upload-urls",
    response_model=UploadUrlsResponse,
)
def create_upload_urls(
    storage_id: str,
    request: UploadUrlsRequest,
    email: str = Depends(auth.verify_token),
    db: Session = Depends(get_db),
):

    # 1. Verificar que el mapeo exista.
    get_field_mapping(
        db=db,
        storage_id=storage_id,
    )

    result = []

    # 2. Generar una URL por cada archivo solicitado.
    for file in request.files:

        object_key = build_object_key(
            storage_id=storage_id,
            filename=file.name,
        )

        file_config = ALLOWED_FILES[file.name]

        upload_url = generate_upload_url(
            object_key=object_key,
            content_type=file_config["content_type"],
            expiration=600,
        )

        result.append(
            UploadUrlResponse(
                name=file.name,
                object_key=object_key,
                upload_url=upload_url,
                expires_in=600,
            )
        )

    return UploadUrlsResponse(files=result)


# --------------------------------------------------
# 2. Confirmar la carga
# --------------------------------------------------

@router.post(
    "/{storage_id}/uploads/complete",
    response_model=UploadCompleteResponse,
)
def complete_uploads(
    storage_id: str,
    request: UploadUrlsRequest,
    email: str = Depends(auth.verify_token),
    db: Session = Depends(get_db),
):

    # 1. Verificar que el mapeo exista.
    field_mapping = get_field_mapping(
        db=db,
        storage_id=storage_id,
    )

    uploaded_files = []

    # 2. Comprobar que los archivos existan en RustFS.
    for file in request.files:

        object_key = build_object_key(
            storage_id=storage_id,
            filename=file.name,
        )

        if not object_exists(object_key):
            raise HTTPException(
                status_code=409,
                detail=f"El archivo no existe en RustFS: {file.name}",
            )

        uploaded_files.append(file.name)

    # 3. Actualizar el estado del mapeo.
    field_mapping.status = "COMPLETED"

    db.commit()
    db.refresh(field_mapping)

    return UploadCompleteResponse(
        storage_id=field_mapping.storage_id,
        status=field_mapping.status,
        uploaded_files=uploaded_files,
    )