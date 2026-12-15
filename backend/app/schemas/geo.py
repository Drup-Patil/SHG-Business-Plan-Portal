import uuid

from pydantic import BaseModel, ConfigDict


class GpOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    taluka_id: uuid.UUID
    code: str
    name_en: str
    name_mr: str
    lgd_code: str | None


class BranchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    bank_name: str
    branch_name: str
    ifsc: str
    gp_ids: list[uuid.UUID]
