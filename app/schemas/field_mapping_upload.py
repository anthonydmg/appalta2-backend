# app/schemas/field_mapping_upload.py

from typing import Literal

from pydantic import BaseModel


class UploadFileRequest(BaseModel):
    name: Literal[
        "mosaic_rgb_cog.tif",
        "trees_ndvi.geojson",
    ]


class UploadUrlsRequest(BaseModel):
    files: list[UploadFileRequest]


class UploadUrlResponse(BaseModel):
    name: str
    object_key: str
    upload_url: str
    expires_in: int


class UploadUrlsResponse(BaseModel):
    files: list[UploadUrlResponse]


class UploadCompleteResponse(BaseModel):
    storage_id: str
    status: str
    uploaded_files: list[str]