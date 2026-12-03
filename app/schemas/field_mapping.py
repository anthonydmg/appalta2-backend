from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FieldMappingCreate(BaseModel):
    uuid_local: UUID

    storage_id: str = Field(min_length=1, max_length=100)
    field_mapping_name: str = Field(min_length=1, max_length=100)
    flight_date: date
    field_id: int
    estimated_area: float
    num_images: int 
    num_detected_trees: int
    flight_altitude: float
    average_gsd: float


class FieldMappingResponse(BaseModel):
    id: int
    uuid_local: UUID
    storage_id: str
    field_mapping_name: str
    flight_date: date
    field_id: int
    status: str
    created_at: datetime
    updated_at: datetime
    estimated_area: float
    num_images: int 
    num_detected_trees: int
    flight_altitude: float
    average_gsd: float
    model_config = ConfigDict(from_attributes=True) 