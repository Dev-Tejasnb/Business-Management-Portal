"""Pydantic schemas for the Customer Portal module.

Matches the frontend customerPortalApi contracts in frontend/lib/api.ts.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CustomerApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shop_id: int
    customer_id: int
    service_id: int
    status: str
    application_number: str
    form_data: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime
    service_name: Optional[str] = None
    service_slug: Optional[str] = None


class CustomerApplicationListResponse(BaseModel):
    items: list[CustomerApplicationResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class CustomerDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shop_id: int
    customer_id: int
    application_id: Optional[int] = None
    service_field_id: Optional[int] = None
    file_name: str
    file_size: int
    mime_type: str
    storage_key: str
    status: str
    rejection_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class CustomerDocumentListResponse(BaseModel):
    items: list[CustomerDocumentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class CustomerDocumentDownloadResponse(BaseModel):
    url: str
    filename: str
    mime_type: str


class CustomerPaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shop_id: int
    billing_id: int
    recorded_by: int
    paid_at: datetime
    created_at: datetime
    updated_at: Optional[datetime] = None
    amount: float
    payment_method: str
    reference_number: Optional[str] = None
    notes: Optional[str] = None
    recorder_name: Optional[str] = None


class CustomerPaymentListResponse(BaseModel):
    items: list[CustomerPaymentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class CustomerProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shop_id: int
    name: str
    mobile: str
    email: Optional[str] = None
    address: Optional[str] = None
    notes: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime


class CustomerProfileUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    email: Optional[EmailStr] = None
    mobile: Optional[str] = Field(default=None, min_length=10, max_length=20)
    address: Optional[str] = Field(default=None, max_length=1000)


class CustomerChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)


class CustomerChangePasswordResponse(BaseModel):
    message: str
