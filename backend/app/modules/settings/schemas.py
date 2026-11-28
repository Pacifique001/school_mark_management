from typing import Any, Dict, Optional
from pydantic import BaseModel


class SchoolSettingsResponse(BaseModel):
    id: int
    school_code: str
    school_name: str
    logo_object_key: Optional[str] = None
    settings: Dict[str, Any]


class SchoolSettingsUpdate(BaseModel):
    school_name: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None
