"""Integration tests for Customer Portal APIs (/api/v1/customer-portal/{shop_id}/...)."""

from __future__ import annotations

from decimal import Decimal
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.database import get_session_factory
from app.core.roles import ShopRole
from app.core.security import hash_password
from app.core.session import InMemorySessionStore
from app.main import create_app
from app.models.application import Application, ApplicationStatus
from app.models.audit_log import AuditLog
from app.models.billing import Billing, BillingStatus, Payment, PaymentMethod, PaymentStatus
from app.models.customer import Customer, CustomerStatus
from app.models.customer_account import CustomerAccount, CustomerAccountStatus
from app.models.document import Document, DocumentStatus
from app.models.service import Service
from app.models.service_category import ServiceCategory
from app.modules.auth.dependencies import get_session_store
from app.modules.customers.auth.dependencies import get_customer_session_store


@pytest.fixture
async def portal_client() -> AsyncClient:
    """Async test client with in-memory session stores for both staff and customer auth."""
    app = create_app()
    staff_store = InMemorySessionStore()
    customer_store = InMemorySessionStore()
    app.dependency_overrides[get_session_store] = lambda: staff_store
    app.dependency_overrides[get_customer_session_store] = lambda: customer_store

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


async def _seed_portal_data(create_user, create_shop, create_membership):
    """Create two shops, staff, services, customers, accounts, applications, docs, and payments."""
    staff_user = await create_user("staff_portal@example.com")
    shop_a = await create_shop("PORTALA", "Portal Shop A", "portal-shop-a")
    shop_b = await create_shop("PORTALB", "Portal Shop B", "portal-shop-b")
    await create_membership(staff_user, shop_a, ShopRole.OWNER)

    factory = get_session_factory()
    async with factory() as session:
        cat = ServiceCategory(name="Gov Services", slug="gov-services")
        session.add(cat)
        await session.flush()

        service = Service(
            shop_id=shop_a.id,
            category_id=cat.id,
            name="Income Certificate",
            slug="income-certificate",
            base_price=Decimal("100.00"),
            status="active",
        )
        session.add(service)
        await session.flush()

        cust_1 = Customer(
            shop_id=shop_a.id,
            name="Customer One",
            mobile="+919876543210",
            email="cust1@example.com",
            address="123 Main St",
            status=CustomerStatus.ACTIVE.value,
        )
        cust_2 = Customer(
            shop_id=shop_a.id,
            name="Customer Two",
            mobile="+919876543211",
            email="cust2@example.com",
            status=CustomerStatus.ACTIVE.value,
        )
        cust_b = Customer(
            shop_id=shop_b.id,
            name="Customer Shop B",
            mobile="+919876543212",
            email="custb@example.com",
            status=CustomerStatus.ACTIVE.value,
        )
        session.add_all([cust_1, cust_2, cust_b])
        await session.flush()

        acc_1 = CustomerAccount(
            shop_id=shop_a.id,
            customer_id=cust_1.id,
            email="cust1@example.com",
            hashed_password=hash_password("CustPass123!"),
            status=CustomerAccountStatus.ACTIVE.value,
        )
        acc_2 = CustomerAccount(
            shop_id=shop_a.id,
            customer_id=cust_2.id,
            email="cust2@example.com",
            hashed_password=hash_password("CustPass123!"),
            status=CustomerAccountStatus.ACTIVE.value,
        )
        session.add_all([acc_1, acc_2])
        await session.flush()

        app_1 = Application(
            shop_id=shop_a.id,
            customer_id=cust_1.id,
            service_id=service.id,
            application_number="APP-PORTALA-2026-0001",
            status=ApplicationStatus.APPLIED.value,
            application_data={"income": "50000"},
        )
        app_2 = Application(
            shop_id=shop_a.id,
            customer_id=cust_2.id,
            service_id=service.id,
            application_number="APP-PORTALA-2026-0002",
            status=ApplicationStatus.COMPLETED.value,
            application_data={"income": "99999"},
        )
        session.add_all([app_1, app_2])
        await session.flush()

        doc_1_verified = Document(
            shop_id=shop_a.id,
            application_id=app_1.id,
            uploaded_by=staff_user.id,
            original_filename="id_proof.pdf",
            storage_key=f"shops/{shop_a.id}/apps/{app_1.id}/id_proof.pdf",
            mime_type="application/pdf",
            file_size=12345,
            status=DocumentStatus.VERIFIED.value,
        )
        doc_1_uploaded = Document(
            shop_id=shop_a.id,
            application_id=app_1.id,
            uploaded_by=staff_user.id,
            original_filename="pending.pdf",
            storage_key=f"shops/{shop_a.id}/apps/{app_1.id}/pending.pdf",
            mime_type="application/pdf",
            file_size=2345,
            status=DocumentStatus.UPLOADED.value,
        )
        doc_2 = Document(
            shop_id=shop_a.id,
            application_id=app_2.id,
            uploaded_by=staff_user.id,
            original_filename="other_cust.pdf",
            storage_key=f"shops/{shop_a.id}/apps/{app_2.id}/other_cust.pdf",
            mime_type="application/pdf",
            file_size=5432,
            status=DocumentStatus.VERIFIED.value,
        )
        session.add_all([doc_1_verified, doc_1_uploaded, doc_2])
        await session.flush()

        bill_1 = Billing(
            shop_id=shop_a.id,
            application_id=app_1.id,
            customer_id=cust_1.id,
            invoice_number="INV-PORTALA-2026-0001",
            total_amount=Decimal("100.00"),
            amount_paid=Decimal("100.00"),
            balance_amount=Decimal("0.00"),
            payment_status=PaymentStatus.PAID.value,
            billing_status=BillingStatus.ISSUED.value,
            created_by=staff_user.id,
        )
        bill_1_void = Billing(
            shop_id=shop_a.id,
            application_id=app_1.id,
            customer_id=cust_1.id,
            invoice_number="INV-PORTALA-2026-0002",
            total_amount=Decimal("50.00"),
            amount_paid=Decimal("50.00"),
            balance_amount=Decimal("0.00"),
            payment_status=PaymentStatus.PAID.value,
            billing_status=BillingStatus.VOID.value,
            created_by=staff_user.id,
        )
        bill_2 = Billing(
            shop_id=shop_a.id,
            application_id=app_2.id,
            customer_id=cust_2.id,
            invoice_number="INV-PORTALA-2026-0003",
            total_amount=Decimal("200.00"),
            amount_paid=Decimal("200.00"),
            balance_amount=Decimal("0.00"),
            payment_status=PaymentStatus.PAID.value,
            billing_status=BillingStatus.ISSUED.value,
            created_by=staff_user.id,
        )
        session.add_all([bill_1, bill_1_void, bill_2])
        await session.flush()

        pay_1 = Payment(
            shop_id=shop_a.id,
            billing_id=bill_1.id,
            amount=Decimal("100.00"),
            payment_method=PaymentMethod.UPI.value,
            reference_number="UPI123",
            recorded_by=staff_user.id,
        )
        pay_1_void = Payment(
            shop_id=shop_a.id,
            billing_id=bill_1_void.id,
            amount=Decimal("50.00"),
            payment_method=PaymentMethod.CASH.value,
            recorded_by=staff_user.id,
        )
        pay_2 = Payment(
            shop_id=shop_a.id,
            billing_id=bill_2.id,
            amount=Decimal("200.00"),
            payment_method=PaymentMethod.CASH.value,
            recorded_by=staff_user.id,
        )
        session.add_all([pay_1, pay_1_void, pay_2])
        await session.commit()

        return {
            "staff_user": staff_user,
            "shop_a": shop_a,
            "shop_b": shop_b,
            "cust_1": cust_1,
            "cust_2": cust_2,
            "app_1": app_1,
            "app_2": app_2,
            "doc_1_verified": doc_1_verified,
            "doc_1_uploaded": doc_1_uploaded,
            "doc_2": doc_2,
            "pay_1": pay_1,
            "pay_2": pay_2,
        }


async def _customer_login(client: AsyncClient, email: str, password: str, shop_id: int) -> str:
    resp = await client.post(
        "/api/v1/customer-auth/login",
        json={"email": email, "password": password},
        headers={"x-shop-id": str(shop_id)},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


async def test_portal_requires_authentication_and_rejects_staff_tokens(
    portal_client: AsyncClient, create_user, create_shop, create_membership
):
    data = await _seed_portal_data(create_user, create_shop, create_membership)
    shop_a = data["shop_a"]

    # No auth -> 401
    resp = await portal_client.get(f"/api/v1/customer-portal/{shop_a.id}/applications")
    assert resp.status_code == 401

    # Staff token cannot access customer portal -> 401
    staff_login = await portal_client.post(
        "/api/v1/auth/login",
        json={"email": "staff_portal@example.com", "password": "Password123!"},
    )
    assert staff_login.status_code == 200
    staff_token = staff_login.json()["access_token"]
    resp = await portal_client.get(
        f"/api/v1/customer-portal/{shop_a.id}/applications",
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert resp.status_code == 401

    # Customer token cannot access staff/platform endpoints -> 401
    cust_token = await _customer_login(portal_client, "cust1@example.com", "CustPass123!", shop_a.id)
    resp = await portal_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {cust_token}"},
    )
    assert resp.status_code == 401


async def test_portal_applications_isolation_and_pagination(
    portal_client: AsyncClient, create_user, create_shop, create_membership
):
    data = await _seed_portal_data(create_user, create_shop, create_membership)
    shop_a = data["shop_a"]
    shop_b = data["shop_b"]
    token = await _customer_login(portal_client, "cust1@example.com", "CustPass123!", shop_a.id)
    headers = {"Authorization": f"Bearer {token}"}

    # Own applications list
    resp = await portal_client.get(
        f"/api/v1/customer-portal/{shop_a.id}/applications?page=1&page_size=10",
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["total"] == 1
    assert len(body["items"]) == 1
    assert body["items"][0]["id"] == data["app_1"].id
    assert body["items"][0]["form_data"] == {"income": "50000"}
    assert body["items"][0]["service_name"] == "Income Certificate"

    # Own application detail
    resp = await portal_client.get(
        f"/api/v1/customer-portal/{shop_a.id}/applications/{data['app_1'].id}",
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["application_number"] == "APP-PORTALA-2026-0001"

    # Another customer's application in same shop -> 404
    resp = await portal_client.get(
        f"/api/v1/customer-portal/{shop_a.id}/applications/{data['app_2'].id}",
        headers=headers,
    )
    assert resp.status_code == 404

    # Wrong shop -> 403
    resp = await portal_client.get(
        f"/api/v1/customer-portal/{shop_b.id}/applications",
        headers=headers,
    )
    assert resp.status_code == 403

    # Invalid pagination -> 422
    resp = await portal_client.get(
        f"/api/v1/customer-portal/{shop_a.id}/applications?page=0&page_size=500",
        headers=headers,
    )
    assert resp.status_code == 422


async def test_portal_documents_and_signed_download_protection(
    portal_client: AsyncClient, create_user, create_shop, create_membership
):
    data = await _seed_portal_data(create_user, create_shop, create_membership)
    shop_a = data["shop_a"]
    token = await _customer_login(portal_client, "cust1@example.com", "CustPass123!", shop_a.id)
    headers = {"Authorization": f"Bearer {token}"}

    # List documents: only customer 1's 2 docs
    resp = await portal_client.get(
        f"/api/v1/customer-portal/{shop_a.id}/documents",
        headers=headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2
    assert {item["id"] for item in body["items"]} == {
        data["doc_1_verified"].id,
        data["doc_1_uploaded"].id,
    }

    # Download verified doc -> signed URL
    with patch(
        "app.modules.customers.portal.service.storage_service.generate_presigned_url",
        return_value="https://minio.local/signed-url",
    ):
        resp = await portal_client.get(
            f"/api/v1/customer-portal/{shop_a.id}/documents/{data['doc_1_verified'].id}/download",
            headers=headers,
        )
    assert resp.status_code == 200
    assert resp.json()["url"] == "https://minio.local/signed-url"
    assert resp.json()["filename"] == "id_proof.pdf"

    # Unverified doc download -> 403
    resp = await portal_client.get(
        f"/api/v1/customer-portal/{shop_a.id}/documents/{data['doc_1_uploaded'].id}/download",
        headers=headers,
    )
    assert resp.status_code == 403

    # Other customer's verified doc -> 404
    resp = await portal_client.get(
        f"/api/v1/customer-portal/{shop_a.id}/documents/{data['doc_2'].id}/download",
        headers=headers,
    )
    assert resp.status_code == 404


async def test_portal_payments_excludes_void_and_other_customers(
    portal_client: AsyncClient, create_user, create_shop, create_membership
):
    data = await _seed_portal_data(create_user, create_shop, create_membership)
    shop_a = data["shop_a"]
    token = await _customer_login(portal_client, "cust1@example.com", "CustPass123!", shop_a.id)
    headers = {"Authorization": f"Bearer {token}"}

    resp = await portal_client.get(
        f"/api/v1/customer-portal/{shop_a.id}/payments",
        headers=headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == data["pay_1"].id
    assert body["items"][0]["amount"] == 100.0
    assert body["items"][0]["reference_number"] == "UPI123"


async def test_portal_profile_and_change_password(
    portal_client: AsyncClient, create_user, create_shop, create_membership
):
    data = await _seed_portal_data(create_user, create_shop, create_membership)
    shop_a = data["shop_a"]
    token = await _customer_login(portal_client, "cust1@example.com", "CustPass123!", shop_a.id)
    headers = {"Authorization": f"Bearer {token}"}

    # Get profile
    resp = await portal_client.get(
        f"/api/v1/customer-portal/{shop_a.id}/profile",
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Customer One"

    # Update profile with duplicate mobile of cust_2 -> 409
    resp = await portal_client.patch(
        f"/api/v1/customer-portal/{shop_a.id}/profile",
        json={"mobile": "+919876543211"},
        headers=headers,
    )
    assert resp.status_code == 409

    # Valid profile update
    resp = await portal_client.patch(
        f"/api/v1/customer-portal/{shop_a.id}/profile",
        json={"name": "Customer One Updated", "address": "456 Park Ave"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Customer One Updated"
    assert resp.json()["address"] == "456 Park Ave"

    # Wrong current password -> 401
    resp = await portal_client.post(
        f"/api/v1/customer-portal/{shop_a.id}/change-password",
        json={"current_password": "WrongPassword1!", "new_password": "NewCustPass123!"},
        headers=headers,
    )
    assert resp.status_code == 401

    # Valid password change -> 200, then can login with new password
    resp = await portal_client.post(
        f"/api/v1/customer-portal/{shop_a.id}/change-password",
        json={"current_password": "CustPass123!", "new_password": "NewCustPass123!"},
        headers=headers,
    )
    assert resp.status_code == 200

    new_token = await _customer_login(portal_client, "cust1@example.com", "NewCustPass123!", shop_a.id)
    assert new_token

    # Audit log check
    factory = get_session_factory()
    async with factory() as session:
        logs = (
            await session.scalars(
                select(AuditLog).where(AuditLog.shop_id == shop_a.id)
            )
        ).all()
        actions = {log.action for log in logs}
        assert "customer.profile_updated" in actions
        assert "password.change" in actions
