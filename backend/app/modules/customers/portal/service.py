"""Customer Portal service with strict tenant and customer ownership isolation."""

from __future__ import annotations

from datetime import datetime, timezone
from math import ceil
from typing import Optional

from fastapi import Request
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import AuditAction, AuditService, Module
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from app.core.security import PasswordPolicyError, hash_password, verify_password
from app.core.storage import storage_service
from app.models.application import Application
from app.models.billing import Billing, BillingStatus, Payment
from app.models.customer import Customer, CustomerStatus
from app.models.customer_account import CustomerAccount
from app.models.document import Document, DocumentStatus
from app.models.service import Service
from app.models.user import User
from app.modules.customers.portal.schemas import (
    CustomerApplicationListResponse,
    CustomerApplicationResponse,
    CustomerDocumentDownloadResponse,
    CustomerDocumentListResponse,
    CustomerDocumentResponse,
    CustomerPaymentListResponse,
    CustomerPaymentResponse,
    CustomerProfileResponse,
    CustomerProfileUpdateRequest,
)
from app.utils.phone import normalize_phone


def _total_pages(total: int, page_size: int) -> int:
    return ceil(total / page_size) if total > 0 else 0


class CustomerPortalService:
    """Service layer for authenticated customer portal operations."""

    async def list_applications(
        self,
        db: AsyncSession,
        *,
        shop_id: int,
        customer_id: int,
        page: int = 1,
        page_size: int = 10,
        status: Optional[str] = None,
    ) -> CustomerApplicationListResponse:
        filters = [
            Application.shop_id == shop_id,
            Application.customer_id == customer_id,
        ]
        if status:
            filters.append(Application.status == status)

        total = await db.scalar(select(func.count(Application.id)).where(*filters)) or 0

        stmt = (
            select(Application, Service.name, Service.slug)
            .outerjoin(Service, Service.id == Application.service_id)
            .where(*filters)
            .order_by(Application.created_at.desc(), Application.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = (await db.execute(stmt)).all()

        items = [
            CustomerApplicationResponse(
                id=app.id,
                shop_id=app.shop_id,
                customer_id=app.customer_id,
                service_id=app.service_id,
                status=app.status,
                application_number=app.application_number,
                form_data=app.application_data or {},
                created_at=app.created_at,
                updated_at=app.updated_at,
                service_name=service_name,
                service_slug=service_slug,
            )
            for app, service_name, service_slug in rows
        ]
        return CustomerApplicationListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_total_pages(total, page_size),
        )

    async def get_application(
        self,
        db: AsyncSession,
        *,
        shop_id: int,
        customer_id: int,
        application_id: int,
    ) -> CustomerApplicationResponse:
        stmt = (
            select(Application, Service.name, Service.slug)
            .outerjoin(Service, Service.id == Application.service_id)
            .where(
                Application.id == application_id,
                Application.shop_id == shop_id,
                Application.customer_id == customer_id,
            )
        )
        row = (await db.execute(stmt)).first()
        if row is None:
            raise NotFoundError("Application not found.")

        app, service_name, service_slug = row
        return CustomerApplicationResponse(
            id=app.id,
            shop_id=app.shop_id,
            customer_id=app.customer_id,
            service_id=app.service_id,
            status=app.status,
            application_number=app.application_number,
            form_data=app.application_data or {},
            created_at=app.created_at,
            updated_at=app.updated_at,
            service_name=service_name,
            service_slug=service_slug,
        )

    async def list_documents(
        self,
        db: AsyncSession,
        *,
        shop_id: int,
        customer_id: int,
        page: int = 1,
        page_size: int = 10,
        status: Optional[str] = None,
    ) -> CustomerDocumentListResponse:
        filters = [
            Document.shop_id == shop_id,
            Application.shop_id == shop_id,
            Application.customer_id == customer_id,
        ]
        if status:
            filters.append(Document.status == status)
        else:
            filters.append(Document.status != DocumentStatus.ARCHIVED.value)

        total = (
            await db.scalar(
                select(func.count(Document.id))
                .join(Application, Application.id == Document.application_id)
                .where(*filters)
            )
            or 0
        )

        stmt = (
            select(Document, Application.customer_id)
            .join(Application, Application.id == Document.application_id)
            .where(*filters)
            .order_by(Document.created_at.desc(), Document.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = (await db.execute(stmt)).all()

        items = [
            CustomerDocumentResponse(
                id=doc.id,
                shop_id=doc.shop_id,
                customer_id=app_customer_id,
                application_id=doc.application_id,
                service_field_id=doc.required_document_id,
                file_name=doc.original_filename,
                file_size=doc.file_size,
                mime_type=doc.mime_type,
                storage_key=doc.storage_key,
                status=doc.status,
                rejection_reason=doc.rejection_reason,
                created_at=doc.created_at,
                updated_at=doc.updated_at,
            )
            for doc, app_customer_id in rows
        ]
        return CustomerDocumentListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_total_pages(total, page_size),
        )

    async def get_document_download_url(
        self,
        db: AsyncSession,
        *,
        shop_id: int,
        customer_id: int,
        document_id: int,
    ) -> CustomerDocumentDownloadResponse:
        stmt = (
            select(Document)
            .join(Application, Application.id == Document.application_id)
            .where(
                Document.id == document_id,
                Document.shop_id == shop_id,
                Application.shop_id == shop_id,
                Application.customer_id == customer_id,
                Document.status != DocumentStatus.ARCHIVED.value,
            )
        )
        doc = await db.scalar(stmt)
        if doc is None:
            raise NotFoundError("Document not found.")

        if doc.status != DocumentStatus.VERIFIED.value:
            raise ForbiddenError("Only verified documents can be downloaded.")

        url = storage_service.generate_presigned_url(
            doc.storage_key,
            expires_seconds=300,
            download_filename=doc.original_filename,
        )
        return CustomerDocumentDownloadResponse(
            url=url,
            filename=doc.original_filename,
            mime_type=doc.mime_type,
        )

    async def list_payments(
        self,
        db: AsyncSession,
        *,
        shop_id: int,
        customer_id: int,
        page: int = 1,
        page_size: int = 10,
    ) -> CustomerPaymentListResponse:
        filters = [
            Payment.shop_id == shop_id,
            Billing.shop_id == shop_id,
            Billing.customer_id == customer_id,
            Billing.billing_status != BillingStatus.VOID.value,
        ]

        total = (
            await db.scalar(
                select(func.count(Payment.id))
                .join(Billing, Billing.id == Payment.billing_id)
                .where(*filters)
            )
            or 0
        )

        stmt = (
            select(Payment, User.full_name)
            .join(Billing, Billing.id == Payment.billing_id)
            .outerjoin(User, User.id == Payment.recorded_by)
            .where(*filters)
            .order_by(Payment.paid_at.desc(), Payment.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = (await db.execute(stmt)).all()

        items = [
            CustomerPaymentResponse(
                id=payment.id,
                shop_id=payment.shop_id,
                billing_id=payment.billing_id,
                recorded_by=payment.recorded_by,
                paid_at=payment.paid_at,
                created_at=payment.created_at,
                updated_at=payment.updated_at,
                amount=float(payment.amount),
                payment_method=payment.payment_method,
                reference_number=payment.reference_number,
                notes=payment.notes,
                recorder_name=recorder_name,
            )
            for payment, recorder_name in rows
        ]
        return CustomerPaymentListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_total_pages(total, page_size),
        )

    async def get_profile(
        self,
        db: AsyncSession,
        *,
        shop_id: int,
        customer_id: int,
    ) -> CustomerProfileResponse:
        customer = await db.scalar(
            select(Customer).where(
                Customer.id == customer_id,
                Customer.shop_id == shop_id,
            )
        )
        if customer is None:
            raise NotFoundError("Customer profile not found.")
        return CustomerProfileResponse.model_validate(customer)

    async def update_profile(
        self,
        db: AsyncSession,
        *,
        shop_id: int,
        customer_id: int,
        customer_account: CustomerAccount,
        payload: CustomerProfileUpdateRequest,
        audit: AuditService,
        request: Request,
    ) -> CustomerProfileResponse:
        customer = await db.scalar(
            select(Customer).where(
                Customer.id == customer_id,
                Customer.shop_id == shop_id,
            )
        )
        if customer is None:
            raise NotFoundError("Customer profile not found.")

        old_values = {
            "name": customer.name,
            "mobile": customer.mobile,
            "email": customer.email,
            "address": customer.address,
        }

        if payload.name is not None:
            customer.name = payload.name.strip()

        if payload.mobile is not None:
            normalized_mobile = normalize_phone(payload.mobile)
            if not normalized_mobile:
                raise ValidationError("Invalid mobile number.")
            existing_mobile = await db.scalar(
                select(Customer).where(
                    and_(
                        Customer.shop_id == shop_id,
                        Customer.mobile == normalized_mobile,
                        Customer.id != customer_id,
                        Customer.status != CustomerStatus.ARCHIVED.value,
                    )
                )
            )
            if existing_mobile is not None:
                raise ConflictError("Another customer in this shop already uses this mobile number.")
            customer.mobile = normalized_mobile

        if payload.email is not None:
            normalized_email = payload.email.strip().lower()
            if normalized_email != customer_account.email:
                existing_account = await db.scalar(
                    select(CustomerAccount).where(
                        CustomerAccount.email == normalized_email,
                        CustomerAccount.id != customer_account.id,
                    )
                )
                if existing_account is not None:
                    raise ConflictError("Email is already in use.")
                customer_account.email = normalized_email
            customer.email = normalized_email

        if payload.address is not None:
            customer.address = payload.address.strip() or None

        await db.flush()
        await db.refresh(customer)

        new_values = {
            "name": customer.name,
            "mobile": customer.mobile,
            "email": customer.email,
            "address": customer.address,
        }
        await audit.record_from_request(
            request,
            action="customer.profile_updated",
            module=Module.CUSTOMER,
            actor_user_id=None,
            actor_role="CUSTOMER",
            shop_id=shop_id,
            entity_type="customer",
            entity_id=str(customer.id),
            old_values=old_values,
            new_values=new_values,
        )
        return CustomerProfileResponse.model_validate(customer)

    async def change_password(
        self,
        db: AsyncSession,
        *,
        shop_id: int,
        customer_account: CustomerAccount,
        current_password: str,
        new_password: str,
        audit: AuditService,
        request: Request,
    ) -> None:
        if not verify_password(current_password, customer_account.hashed_password):
            raise UnauthorizedError("Current password is incorrect.")

        if current_password == new_password:
            raise ValidationError("New password must differ from current password.")

        try:
            new_hash = hash_password(new_password)
        except PasswordPolicyError as exc:
            raise ValidationError(str(exc)) from exc

        customer_account.hashed_password = new_hash
        customer_account.password_changed_at = datetime.now(timezone.utc)
        await db.flush()

        await audit.record_from_request(
            request,
            action=AuditAction.PASSWORD_CHANGE,
            module=Module.CUSTOMER,
            actor_user_id=None,
            actor_role="CUSTOMER",
            shop_id=shop_id,
            entity_type="customer_account",
            entity_id=str(customer_account.id),
            old_values=None,
            new_values={"password_changed_at": customer_account.password_changed_at.isoformat()},
        )


customer_portal_service = CustomerPortalService()
