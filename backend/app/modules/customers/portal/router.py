"""Customer Portal API endpoints under /api/v1/customer-portal/{shop_id}."""

from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import AuditService, get_audit_service
from app.core.database import get_db_session
from app.models.customer_account import CustomerAccount
from app.models.shop import Shop
from app.modules.customers.auth.dependencies import (
    get_current_customer,
    get_customer_shop,
)
from app.modules.customers.portal.schemas import (
    CustomerApplicationListResponse,
    CustomerApplicationResponse,
    CustomerChangePasswordRequest,
    CustomerChangePasswordResponse,
    CustomerDocumentDownloadResponse,
    CustomerDocumentListResponse,
    CustomerPaymentListResponse,
    CustomerProfileResponse,
    CustomerProfileUpdateRequest,
)
from app.modules.customers.portal.service import customer_portal_service

router = APIRouter(prefix="/customer-portal/{shop_id}", tags=["customer-portal"])

DbDep = Annotated[AsyncSession, Depends(get_db_session)]
AuditDep = Annotated[AuditService, Depends(get_audit_service)]
CurrentCustomer = Annotated[CustomerAccount, Depends(get_current_customer)]
CustomerShop = Annotated[Shop, Depends(get_customer_shop)]


@router.get("/applications", response_model=CustomerApplicationListResponse)
async def list_customer_applications(
    shop: CustomerShop,
    customer_account: CurrentCustomer,
    db: DbDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
    status: Optional[str] = Query(default=None),
) -> CustomerApplicationListResponse:
    """List paginated applications belonging to the authenticated customer."""
    return await customer_portal_service.list_applications(
        db,
        shop_id=shop.id,
        customer_id=customer_account.customer_id,
        page=page,
        page_size=page_size,
        status=status,
    )


@router.get("/applications/{application_id}", response_model=CustomerApplicationResponse)
async def get_customer_application(
    application_id: int,
    shop: CustomerShop,
    customer_account: CurrentCustomer,
    db: DbDep,
) -> CustomerApplicationResponse:
    """Get a single application belonging to the authenticated customer."""
    return await customer_portal_service.get_application(
        db,
        shop_id=shop.id,
        customer_id=customer_account.customer_id,
        application_id=application_id,
    )


@router.get("/documents", response_model=CustomerDocumentListResponse)
async def list_customer_documents(
    shop: CustomerShop,
    customer_account: CurrentCustomer,
    db: DbDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
    status: Optional[str] = Query(default=None),
) -> CustomerDocumentListResponse:
    """List paginated documents belonging to the authenticated customer's applications."""
    return await customer_portal_service.list_documents(
        db,
        shop_id=shop.id,
        customer_id=customer_account.customer_id,
        page=page,
        page_size=page_size,
        status=status,
    )


@router.get("/documents/{document_id}/download", response_model=CustomerDocumentDownloadResponse)
async def get_customer_document_download_url(
    document_id: int,
    shop: CustomerShop,
    customer_account: CurrentCustomer,
    db: DbDep,
) -> CustomerDocumentDownloadResponse:
    """Return a short-lived signed download URL for a verified customer document."""
    return await customer_portal_service.get_document_download_url(
        db,
        shop_id=shop.id,
        customer_id=customer_account.customer_id,
        document_id=document_id,
    )


@router.get("/payments", response_model=CustomerPaymentListResponse)
async def list_customer_payments(
    shop: CustomerShop,
    customer_account: CurrentCustomer,
    db: DbDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> CustomerPaymentListResponse:
    """List paginated payments for the authenticated customer's billings."""
    return await customer_portal_service.list_payments(
        db,
        shop_id=shop.id,
        customer_id=customer_account.customer_id,
        page=page,
        page_size=page_size,
    )


@router.get("/profile", response_model=CustomerProfileResponse)
async def get_customer_profile(
    shop: CustomerShop,
    customer_account: CurrentCustomer,
    db: DbDep,
) -> CustomerProfileResponse:
    """Return the authenticated customer's profile."""
    return await customer_portal_service.get_profile(
        db,
        shop_id=shop.id,
        customer_id=customer_account.customer_id,
    )


@router.patch("/profile", response_model=CustomerProfileResponse)
async def update_customer_profile(
    payload: CustomerProfileUpdateRequest,
    request: Request,
    shop: CustomerShop,
    customer_account: CurrentCustomer,
    db: DbDep,
    audit: AuditDep,
) -> CustomerProfileResponse:
    """Update allowed profile fields for the authenticated customer."""
    return await customer_portal_service.update_profile(
        db,
        shop_id=shop.id,
        customer_id=customer_account.customer_id,
        customer_account=customer_account,
        payload=payload,
        audit=audit,
        request=request,
    )


@router.post("/change-password", response_model=CustomerChangePasswordResponse)
async def change_customer_password(
    payload: CustomerChangePasswordRequest,
    request: Request,
    shop: CustomerShop,
    customer_account: CurrentCustomer,
    db: DbDep,
    audit: AuditDep,
) -> CustomerChangePasswordResponse:
    """Change the authenticated customer's password."""
    await customer_portal_service.change_password(
        db,
        shop_id=shop.id,
        customer_account=customer_account,
        current_password=payload.current_password,
        new_password=payload.new_password,
        audit=audit,
        request=request,
    )
    return CustomerChangePasswordResponse(message="Password changed successfully.")
