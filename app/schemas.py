from pydantic import BaseModel
from typing import Optional, List

class OperatorBase(BaseModel):
    name: str
    is_active: bool = True
    max_load: int = 10

class OperatorCreate(OperatorBase):
    pass

class OperatorUpdate(BaseModel):
    name: Optional[str] = None
    is_active: Optional[bool] = None
    max_load: Optional[int] = None

class Operator(OperatorBase):
    id: int
    current_load: int

    class Config:
        from_attributes = True

class LeadBase(BaseModel):
    external_id: str

class LeadCreate(LeadBase):
    pass

class Lead(LeadBase):
    id: int

    class Config:
        from_attributes = True

class LeadWithContacts(Lead):
    contacts: List["Contact"] = []

class SourceBase(BaseModel):
    name: str

class SourceCreate(SourceBase):
    pass

class Source(SourceBase):
    id: int

    class Config:
        from_attributes = True

class OperatorWeightCreate(BaseModel):
    operator_id: int
    weight: int

class SourceOperatorWeight(BaseModel):
    operator_id: int
    source_id: int
    weight: int
    operator: Operator

    class Config:
        from_attributes = True

class ContactBase(BaseModel):
    lead_external_id: str
    source_id: int

class ContactCreate(ContactBase):
    pass

class Contact(ContactBase):
    id: int
    operator_id: Optional[int] = None

    class Config:
        from_attributes = True

class OperatorStats(BaseModel):
    operator: Operator
    contacts_count: int
    current_load: int
    max_load: int