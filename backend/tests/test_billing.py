"""
Tests for billing endpoints.

Tests:
- GET /api/billing/status — free plan when no subscription, pro when subscription exists, 401 unauthorized
- POST /api/billing/checkout — 401 unauthorized, 503 when Stripe not configured
- POST /api/billing/portal — 404 when no subscription with Stripe customer
- POST /api/billing/webhook — 400 when no stripe-signature header
"""

from unittest.mock import MagicMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy.orm import Session

from app.config import get_settings
from app.middleware.feature_gate import get_period_start, increment_usage
from app.models.subscription import Subscription
from app.models.user import User


class TestBillingStatus:
    """Tests for GET /api/billing/status."""

    @pytest.mark.asyncio
    async def test_status_unauthorized(self, client: AsyncClient):
        """Returns 401 when no auth token provided."""
        response = await client.get("/api/billing/status")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_status_free_when_no_subscription(
        self, client: AsyncClient, test_user: User, auth_headers: dict
    ):
        """Returns free plan and active status when user has no subscription record."""
        response = await client.get("/api/billing/status", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["plan"] == "free"
        assert data["status"] == "active"
        assert data["current_period_end"] is None
        assert data["usage"] == []

    @pytest.mark.asyncio
    async def test_status_pro_when_subscription_exists(
        self, client: AsyncClient, db: Session, test_user: User, auth_headers: dict
    ):
        """Returns pro plan details when a subscription record exists."""
        sub = Subscription(
            user_id=test_user.id,
            plan="pro_monthly",
            status="active",
            stripe_customer_id="cus_test123",
            stripe_subscription_id="sub_test123",
        )
        db.add(sub)
        db.commit()

        response = await client.get("/api/billing/status", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["plan"] == "pro_monthly"
        assert data["status"] == "active"

    @pytest.mark.asyncio
    async def test_status_past_due_subscription(
        self, client: AsyncClient, db: Session, test_user: User, auth_headers: dict
    ):
        """Returns past_due status when subscription is past due."""
        sub = Subscription(
            user_id=test_user.id,
            plan="pro_monthly",
            status="past_due",
            stripe_customer_id="cus_pastdue",
        )
        db.add(sub)
        db.commit()

        response = await client.get("/api/billing/status", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["plan"] == "pro_monthly"
        assert data["status"] == "past_due"


class TestCheckout:
    """Tests for POST /api/billing/checkout."""

    @pytest.mark.asyncio
    async def test_checkout_unauthorized(self, client: AsyncClient):
        """Returns 401 when no auth token provided."""
        response = await client.post(
            "/api/billing/checkout",
            json={"plan": "pro_monthly"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_checkout_stripe_not_configured(
        self, client: AsyncClient, test_user: User, auth_headers: dict
    ):
        """Returns 503 when Stripe is not configured (billing disabled in test env)."""
        response = await client.post(
            "/api/billing/checkout",
            json={
                "plan": "pro_monthly",
                "success_url": "http://localhost:3000/settings?tab=billing&success=true",
                "cancel_url": "http://localhost:3000/settings?tab=billing",
            },
            headers=auth_headers,
        )
        assert response.status_code == 503

    @pytest.mark.asyncio
    async def test_checkout_missing_plan(
        self, client: AsyncClient, test_user: User, auth_headers: dict
    ):
        """Returns 422 when plan is missing."""
        response = await client.post(
            "/api/billing/checkout",
            json={},
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_checkout_sends_the_configured_price(
        self, client: AsyncClient, test_user: User, auth_headers: dict, monkeypatch
    ):
        """The plan picks the Stripe price, and Stripe is told which plan it was."""
        settings = get_settings()
        monkeypatch.setattr(settings, "enable_billing", True)
        monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_stub")
        monkeypatch.setattr(settings, "stripe_pro_annual_price_id", "price_annual_stub")
        with patch("app.services.billing_service.stripe") as mock_stripe:
            mock_stripe.checkout.Session.create.return_value = MagicMock(
                id="cs_1", url="https://checkout.stripe.com/cs_1"
            )
            response = await client.post(
                "/api/billing/checkout", json={"plan": "pro_annual"}, headers=auth_headers
            )

        assert response.json() == {"checkout_url": "https://checkout.stripe.com/cs_1"}
        kwargs = mock_stripe.checkout.Session.create.call_args.kwargs
        assert kwargs["line_items"] == [{"price": "price_annual_stub", "quantity": 1}]
        assert kwargs["metadata"] == {"user_id": str(test_user.id), "plan": "pro_annual"}
        assert kwargs["success_url"].endswith("/settings?tab=billing&success=true")

    @pytest.mark.asyncio
    async def test_checkout_refuses_a_second_subscription(
        self, client: AsyncClient, db: Session, test_user: User, auth_headers: dict, monkeypatch
    ):
        """A subscriber who asks again is not charged for two subscriptions."""
        settings = get_settings()
        monkeypatch.setattr(settings, "enable_billing", True)
        monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_stub")
        monkeypatch.setattr(settings, "stripe_pro_annual_price_id", "price_annual_stub")
        db.add(
            Subscription(
                user_id=test_user.id,
                plan="pro_monthly",
                status="active",
                stripe_subscription_id="sub_1",
            )
        )
        db.commit()
        with patch("app.services.billing_service.stripe") as mock_stripe:
            response = await client.post(
                "/api/billing/checkout", json={"plan": "pro_annual"}, headers=auth_headers
            )

        assert response.status_code == 409
        mock_stripe.checkout.Session.create.assert_not_called()

    @pytest.mark.asyncio
    async def test_checkout_without_a_price_is_unavailable(
        self, client: AsyncClient, test_user: User, auth_headers: dict, monkeypatch
    ):
        """Billing switched on but half configured says so and never calls Stripe."""
        settings = get_settings()
        monkeypatch.setattr(settings, "enable_billing", True)
        monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_stub")
        with patch("app.services.billing_service.stripe") as mock_stripe:
            response = await client.post(
                "/api/billing/checkout", json={"plan": "pro_monthly"}, headers=auth_headers
            )

        assert response.status_code == 503
        mock_stripe.checkout.Session.create.assert_not_called()


class TestUsage:
    """Usage shown on the billing tab."""

    @pytest.mark.asyncio
    async def test_free_user_sees_metered_usage_when_billing_is_on(
        self, client: AsyncClient, db: Session, test_user: User, auth_headers: dict, monkeypatch
    ):
        monkeypatch.setattr(get_settings(), "enable_billing", True)
        increment_usage(db, test_user.id, "ai_generation", get_period_start("daily"))

        data = (await client.get("/api/billing/status", headers=auth_headers)).json()

        usage = {row["feature"]: (row["used"], row["limit"]) for row in data["usage"]}
        assert usage == {"AI generation": (1, 3), "Job import": (0, 5), "Interview prep": (0, 1)}


class TestPortal:
    """Tests for POST /api/billing/portal."""

    @pytest.mark.asyncio
    async def test_portal_unauthorized(self, client: AsyncClient):
        """Returns 401 when no auth token provided."""
        response = await client.post("/api/billing/portal")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_portal_no_subscription(
        self, client: AsyncClient, test_user: User, auth_headers: dict
    ):
        """Returns 404 when user has no subscription."""
        response = await client.post("/api/billing/portal", headers=auth_headers)
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_portal_subscription_without_customer_id(
        self, client: AsyncClient, db: Session, test_user: User, auth_headers: dict
    ):
        """Returns 404 when subscription exists but has no Stripe customer ID."""
        sub = Subscription(
            user_id=test_user.id,
            plan="pro_monthly",
            status="active",
            stripe_customer_id=None,
        )
        db.add(sub)
        db.commit()

        response = await client.post("/api/billing/portal", headers=auth_headers)
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_portal_stripe_not_configured(
        self, client: AsyncClient, db: Session, test_user: User, auth_headers: dict
    ):
        """Returns 503 when subscription exists with customer ID but Stripe not configured."""
        sub = Subscription(
            user_id=test_user.id,
            plan="pro_monthly",
            status="active",
            stripe_customer_id="cus_test123",
        )
        db.add(sub)
        db.commit()

        response = await client.post("/api/billing/portal", headers=auth_headers)
        assert response.status_code == 503


class TestWebhook:
    """Tests for POST /api/billing/webhook."""

    @pytest.mark.asyncio
    async def test_webhook_no_signature_header(self, client: AsyncClient):
        """Returns 400 when stripe-signature header is missing."""
        response = await client.post(
            "/api/billing/webhook",
            content=b'{"type": "checkout.session.completed"}',
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_webhook_does_not_require_auth(self, client: AsyncClient):
        """Webhook endpoint does not require JWT auth (returns 400, not 401, without signature)."""
        response = await client.post(
            "/api/billing/webhook",
            content=b"{}",
        )
        # 400 (missing signature) not 401 (unauthorized) confirms no auth required
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_webhook_invalid_signature(self, client: AsyncClient):
        """Returns 400 when stripe-signature header is present but invalid."""
        response = await client.post(
            "/api/billing/webhook",
            content=b'{"type": "checkout.session.completed"}',
            headers={
                "Content-Type": "application/json",
                "stripe-signature": "t=invalid,v1=badsig",
            },
        )
        # Billing is disabled in tests so the service returns False → 400
        assert response.status_code == 400
