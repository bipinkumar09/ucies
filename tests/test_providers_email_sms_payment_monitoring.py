"""Provider tests for email/SMS, payment, and monitoring modules.

Covers src/ucies/providers/email_sms.py, payment.py, and monitoring.py.
All tests are deterministic: no network, no sleeps. Implementations are
mock-returning stubs asserted as such.
"""

import asyncio

from ucies.providers.base import ProviderConfig, ProviderType
from ucies.providers.email_sms import (
    MailgunEmailProvider,
    Message,
    MessageChannel,
    PlivoSMSProvider,
    SendGridEmailProvider,
    SendResult,
    SESEmailProvider,
    SMTPEmailProvider,
    TwilioSMSProvider,
    VonageSMSProvider,
)
from ucies.providers.monitoring import (
    Alert,
    AlertRule,
    AlertSeverity,
    AlertStatus,
    CustomMonitoringProvider,
    Dashboard,
    DatadogProvider,
    GrafanaCloudProvider,
    Metric,
    MetricType,
    NewRelicProvider,
    NotificationChannel,
    PrometheusProvider,
    QueryResult,
)
from ucies.providers.payment import (
    AdyenPaymentProvider,
    Customer,
    CustomPaymentProvider,
    PaymentMethod,
    PaymentRequest,
    PaymentResult,
    PaymentStatus,
    PayPalPaymentProvider,
    PaytmPaymentProvider,
    RazorpayPaymentProvider,
    RefundRequest,
    StripePaymentProvider,
)


def _run(coro):
    """Run an async coroutine synchronously."""
    return asyncio.run(coro)


# ===================================================================
# EMAIL/SMS DATA CLASSES
# ===================================================================


class TestEmailSmsDataclasses:
    def test_message_defaults(self):
        msg = Message(to="user@example.com")
        assert msg.to == "user@example.com"
        assert msg.subject == ""
        assert msg.body == ""
        assert msg.channel == MessageChannel.EMAIL
        assert msg.metadata == {}
        assert msg.template_data == {}

    def test_send_result_defaults(self):
        sr = SendResult(success=True)
        assert sr.success is True
        assert sr.message_id == ""
        assert sr.cost == 0.0
        assert sr.channel == MessageChannel.EMAIL

    def test_message_channel_values(self):
        assert MessageChannel.EMAIL == "email"
        assert MessageChannel.SMS == "sms"
        assert MessageChannel.WHATSAPP == "whatsapp"
        assert MessageChannel.PUSH == "push"


# ===================================================================
# SMTP EMAIL PROVIDER
# ===================================================================


class TestSMTPEmailProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="smtp-test",
            provider_type=ProviderType.EMAIL_SMS,
            settings={
                "from_address": "noreply@test.com",
                "from_name": "Test",
                "host": "smtp.test.com",
                "port": 587,
            },
            credentials={"username": "user", "password": "pass"},
        )
        return SMTPEmailProvider(cfg)

    def test_provider_type(self):
        assert self._provider().provider_type == ProviderType.EMAIL_SMS

    def test_required_settings(self):
        assert set(self._provider().required_settings) == {
            "from_address", "from_name", "host", "port"
        }

    def test_required_credentials(self):
        assert set(self._provider().required_credentials) == {"username", "password"}

    def test_settings_schema_has_host_port(self):
        schema = self._provider().settings_schema
        assert "host" in schema["properties"]
        assert "port" in schema["properties"]

    def test_credentials_schema(self):
        schema = self._provider().credentials_schema
        assert "username" in schema["properties"]
        assert "password" in schema["properties"]

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        result = _run(self._provider().health_check())
        assert result["healthy"] is True
        assert result["details"]["provider"] == "smtp-test"

    def test_shutdown(self):
        p = self._provider()
        p._client = object()
        _run(p.shutdown())
        assert p._client is None

    def test_send(self):
        result = _run(self._provider().send(Message(to="x@y.com", subject="Hi", body="Body")))
        assert result.success is True
        assert result.message_id == "smtp_msg_123"
        assert result.channel == MessageChannel.EMAIL

    def test_get_from_address(self):
        assert self._provider().get_from_address() == "noreply@test.com"

    def test_get_from_name(self):
        assert self._provider().get_from_name() == "Test"

    def test_send_batch(self):
        msgs = [Message(to=f"a{i}@b.com") for i in range(2)]
        results = _run(self._provider().send_batch(msgs))
        assert len(results) == 2
        assert all(r.success for r in results)

    def test_send_template(self):
        result = _run(
            self._provider().send_template("tpl-1", "x@y.com", {"name": "Alice"})
        )
        assert result.success is True


# ===================================================================
# SENDGRID EMAIL PROVIDER
# ===================================================================


class TestSendGridEmailProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="sg-test",
            provider_type=ProviderType.EMAIL_SMS,
            settings={"from_address": "sg@test.com", "from_name": "SG"},
            credentials={"api_key": "sg-key"},
        )
        return SendGridEmailProvider(cfg)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://api.sendgrid.com/v3"

    def test_provider_type(self):
        assert self._provider().provider_type == ProviderType.EMAIL_SMS

    def test_send(self):
        result = _run(self._provider().send(Message(to="a@b.com", subject="T", body="B")))
        assert result.success is True
        assert result.message_id == "sg_msg_123"
        assert result.cost == 0.001

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        r = _run(self._provider().health_check())
        assert r["healthy"] is True


# ===================================================================
# SES EMAIL PROVIDER
# ===================================================================


class TestSESEmailProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="ses-test",
            provider_type=ProviderType.EMAIL_SMS,
            settings={"from_address": "ses@test.com", "from_name": "SES"},
            credentials={"api_key": "key", "access_key_id": "AK", "secret_access_key": "SK"},
        )
        return SESEmailProvider(cfg)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["region"] == "us-east-1"

    def test_send(self):
        result = _run(self._provider().send(Message(to="a@b.com", subject="T", body="B")))
        assert result.success is True
        assert result.message_id == "ses_msg_123"
        assert result.cost == 0.0001

    def test_credentials_schema(self):
        schema = self._provider().credentials_schema
        assert "access_key_id" in schema["properties"]
        assert "secret_access_key" in schema["properties"]
        assert "access_key_id" in schema["required"]
        assert "secret_access_key" in schema["required"]

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True


# ===================================================================
# MAILGUN EMAIL PROVIDER
# ===================================================================


class TestMailgunEmailProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="mg-test",
            provider_type=ProviderType.EMAIL_SMS,
            settings={
                "from_address": "mg@test.com",
                "from_name": "MG",
                "domain": "test.com",
            },
            credentials={"api_key": "mg-key"},
        )
        return MailgunEmailProvider(cfg)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://api.mailgun.net/v3"

    def test_send(self):
        result = _run(self._provider().send(Message(to="a@b.com", subject="T", body="B")))
        assert result.success is True
        assert result.message_id == "mg_msg_123"
        assert result.cost == 0.0008

    def test_settings_schema_has_domain(self):
        schema = self._provider().settings_schema
        assert "domain" in schema["properties"]
        assert "domain" in schema["required"]

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True


# ===================================================================
# TWILIO SMS PROVIDER
# ===================================================================


class TestTwilioSMSProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="tw-test",
            provider_type=ProviderType.EMAIL_SMS,
            settings={"from_number": "+1234567890", "account_sid": "AC123"},
            credentials={"auth_token": "tok"},
        )
        return TwilioSMSProvider(cfg)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://api.twilio.com/2010-04-01"

    def test_provider_type(self):
        assert self._provider().provider_type == ProviderType.EMAIL_SMS

    def test_required_settings(self):
        assert set(self._provider().required_settings) == {"from_number", "account_sid"}

    def test_required_credentials(self):
        assert self._provider().required_credentials == ["auth_token"]

    def test_send_sms(self):
        msg = Message(to="+0987654321", body="Hello", channel=MessageChannel.SMS)
        result = _run(self._provider().send(msg))
        assert result.success is True
        assert result.message_id == "twilio_msg_123"
        assert result.cost == 0.0075

    def test_send_wrong_channel(self):
        msg = Message(to="a@b.com", subject="Nope", body="Email", channel=MessageChannel.EMAIL)
        result = _run(self._provider().send(msg))
        assert result.success is False
        assert "SMS" in result.error

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True

    def test_shutdown(self):
        p = self._provider()
        p._client = object()
        _run(p.shutdown())
        assert p._client is None


# ===================================================================
# PLIVO SMS PROVIDER
# ===================================================================


class TestPlivoSMSProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="plivo-test",
            provider_type=ProviderType.EMAIL_SMS,
            settings={"from_number": "+1111111111", "auth_id": "AUTH123"},
            credentials={"auth_token": "tok"},
        )
        return PlivoSMSProvider(cfg)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://api.plivo.com/v1"

    def test_send_sms(self):
        msg = Message(to="+2222222222", body="Hi", channel=MessageChannel.SMS)
        result = _run(self._provider().send(msg))
        assert result.success is True
        assert result.message_id == "plivo_msg_123"
        assert result.cost == 0.0065

    def test_send_wrong_channel(self):
        msg = Message(to="a@b.com", subject="X", body="Y", channel=MessageChannel.EMAIL)
        result = _run(self._provider().send(msg))
        assert result.success is False

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True


# ===================================================================
# VONAGE SMS PROVIDER
# ===================================================================


class TestVonageSMSProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="vonage-test",
            provider_type=ProviderType.EMAIL_SMS,
            settings={"from_number": "+3333333333", "api_key": "vkey"},
            credentials={"api_secret": "vsecret"},
        )
        return VonageSMSProvider(cfg)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://rest.nexmo.com"

    def test_send_sms(self):
        msg = Message(to="+4444444444", body="Hey", channel=MessageChannel.SMS)
        result = _run(self._provider().send(msg))
        assert result.success is True
        assert result.message_id == "vonage_msg_123"
        assert result.cost == 0.0070

    def test_send_wrong_channel(self):
        msg = Message(to="a@b.com", subject="X", body="Y", channel=MessageChannel.EMAIL)
        result = _run(self._provider().send(msg))
        assert result.success is False

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True
# ===================================================================
# PAYMENT DATA CLASSES
# ===================================================================


class TestPaymentDataclasses:
    def test_payment_method_defaults(self):
        pm = PaymentMethod(type="card")
        assert pm.type == "card"
        assert pm.id == ""
        assert pm.metadata == {}

    def test_payment_request_defaults(self):
        pr = PaymentRequest(amount=1000)
        assert pr.amount == 1000
        assert pr.currency == "USD"
        assert pr.capture is True
        assert pr.confirm is True
        assert pr.metadata == {}

    def test_payment_result_defaults(self):
        pr = PaymentResult(success=True)
        assert pr.success is True
        assert pr.status == PaymentStatus.PENDING
        assert pr.metadata == {}
        assert pr.next_action == {}

    def test_refund_request_defaults(self):
        rr = RefundRequest(payment_id="pi_123")
        assert rr.payment_id == "pi_123"
        assert rr.amount is None
        assert rr.metadata == {}

    def test_customer_defaults(self):
        c = Customer()
        assert c.id == ""
        assert c.metadata == {}
        assert c.payment_methods == []


# ===================================================================
# STRIPE PAYMENT PROVIDER
# ===================================================================


class TestStripePaymentProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="stripe-test",
            provider_type=ProviderType.PAYMENT,
            settings={
                "merchant_name": "Test",
                "currency": "USD",
                "webhook_secret": "whsec",
            },
            credentials={"secret_key": "sk_test"},
        )
        return StripePaymentProvider(cfg)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://api.stripe.com/v1"
        assert "USD" in p.config.settings["supported_currencies"]

    def test_provider_type(self):
        assert self._provider().provider_type == ProviderType.PAYMENT

    def test_process_payment_capture(self):
        req = PaymentRequest(amount=5000, currency="USD", capture=True)
        result = _run(self._provider().process_payment(req))
        assert result.success is True
        assert result.status == PaymentStatus.SUCCEEDED
        assert result.payment_id.startswith("pi_5000_")
        assert result.client_secret != ""

    def test_process_payment_no_capture(self):
        req = PaymentRequest(amount=2000, currency="USD", capture=False)
        result = _run(self._provider().process_payment(req))
        assert result.status == PaymentStatus.PROCESSING

    def test_refund(self):
        req = RefundRequest(payment_id="pi_123", amount=500)
        result = _run(self._provider().refund(req))
        assert result.success is True
        assert result.status == PaymentStatus.REFUNDED

    def test_get_payment(self):
        result = _run(self._provider().get_payment("pi_abc"))
        assert result.success is True
        assert result.payment_id == "pi_abc"

    def test_create_customer(self):
        c = Customer(email="test@example.com")
        result = _run(self._provider().create_customer(c))
        assert result.id.startswith("cus_")

    def test_attach_payment_method(self):
        pm = PaymentMethod(type="card", brand="visa", last4="4242")
        result = _run(self._provider().attach_payment_method("cus_1", pm))
        assert result.id.startswith("pm_")

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True

    def test_shutdown(self):
        p = self._provider()
        p._client = object()
        _run(p.shutdown())
        assert p._client is None


# ===================================================================
# RAZORPAY PAYMENT PROVIDER
# ===================================================================


class TestRazorpayPaymentProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="razorpay-test",
            provider_type=ProviderType.PAYMENT,
            settings={
                "merchant_name": "RZP",
                "currency": "INR",
                "webhook_secret": "whsec",
            },
            credentials={"secret_key": "rzp_secret"},
        )
        return RazorpayPaymentProvider(cfg)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://api.razorpay.com/v1"
        assert p.config.settings["currency"] == "INR"
        assert p.config.settings["supported_currencies"] == ["INR"]

    def test_process_payment(self):
        req = PaymentRequest(amount=1000, currency="INR", capture=True)
        result = _run(self._provider().process_payment(req))
        assert result.success is True
        assert result.payment_id.startswith("pay_1000_")

    def test_refund(self):
        result = _run(self._provider().refund(RefundRequest(payment_id="pay_x")))
        assert result.status == PaymentStatus.REFUNDED

    def test_get_payment(self):
        result = _run(self._provider().get_payment("pay_123"))
        assert result.success is True

    def test_create_customer(self):
        c = Customer(email="rz@test.com")
        result = _run(self._provider().create_customer(c))
        assert result.id.startswith("cust_")

    def test_attach_payment_method(self):
        pm = PaymentMethod(type="upi")
        result = _run(self._provider().attach_payment_method("cust_1", pm))
        assert result.id.startswith("pm_")

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True


# ===================================================================
# PAYPAL PAYMENT PROVIDER
# ===================================================================


class TestPayPalPaymentProvider:
    def _provider(self, env="sandbox"):
        cfg = ProviderConfig(
            name="paypal-test",
            provider_type=ProviderType.PAYMENT,
            settings={
                "merchant_name": "PP",
                "currency": "USD",
                "webhook_secret": "whsec",
                "environment": env,
            },
            credentials={"secret_key": "pp_secret"},
        )
        return PayPalPaymentProvider(cfg)

    def test_defaults_sandbox(self):
        p = self._provider("sandbox")
        assert p.config.settings["api_base_url"] == "https://api-m.sandbox.paypal.com"

    def test_defaults_live(self):
        p = self._provider("live")
        assert p.config.settings["api_base_url"] == "https://api-m.paypal.com"

    def test_process_payment(self):
        req = PaymentRequest(amount=2500, currency="USD")
        result = _run(self._provider().process_payment(req))
        assert result.success is True
        assert result.payment_id.startswith("PAY-")
        assert result.status == PaymentStatus.SUCCEEDED

    def test_refund(self):
        result = _run(self._provider().refund(RefundRequest(payment_id="PAY-123")))
        assert result.status == PaymentStatus.REFUNDED

    def test_get_payment(self):
        result = _run(self._provider().get_payment("PAY-456"))
        assert result.success is True

    def test_create_customer(self):
        c = Customer(email="pp@test.com")
        result = _run(self._provider().create_customer(c))
        assert result.id.startswith("CUST-")

    def test_attach_payment_method(self):
        pm = PaymentMethod(type="card")
        result = _run(self._provider().attach_payment_method("CUST-1", pm))
        assert result.id.startswith("TOKEN-")

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True


# ===================================================================
# PAYTM PAYMENT PROVIDER
# ===================================================================


class TestPaytmPaymentProvider:
    def _provider(self, env="staging"):
        cfg = ProviderConfig(
            name="paytm-test",
            provider_type=ProviderType.PAYMENT,
            settings={
                "merchant_name": "PT",
                "currency": "INR",
                "webhook_secret": "whsec",
                "environment": env,
            },
            credentials={"secret_key": "paytm_secret"},
        )
        return PaytmPaymentProvider(cfg)

    def test_defaults_staging(self):
        p = self._provider("staging")
        assert p.config.settings["api_base_url"] == "https://securegw-stage.paytm.in"

    def test_defaults_production(self):
        p = self._provider("production")
        assert p.config.settings["api_base_url"] == "https://securegw.paytm.in"

    def test_process_payment(self):
        req = PaymentRequest(amount=100, currency="INR")
        result = _run(self._provider().process_payment(req))
        assert result.success is True
        assert result.payment_id.startswith("TXN")
        assert result.status == PaymentStatus.SUCCEEDED

    def test_refund(self):
        result = _run(self._provider().refund(RefundRequest(payment_id="TXN123")))
        assert result.status == PaymentStatus.REFUNDED

    def test_get_payment(self):
        result = _run(self._provider().get_payment("TXN456"))
        assert result.success is True

    def test_create_customer(self):
        c = Customer(email="pt@test.com")
        result = _run(self._provider().create_customer(c))
        assert result.id.startswith("CUST")

    def test_attach_payment_method(self):
        pm = PaymentMethod(type="card")
        result = _run(self._provider().attach_payment_method("CUST1", pm))
        assert result.id.startswith("TOKEN")

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True


# ===================================================================
# ADYEN PAYMENT PROVIDER
# ===================================================================


class TestAdyenPaymentProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="adyen-test",
            provider_type=ProviderType.PAYMENT,
            settings={
                "merchant_name": "AD",
                "currency": "USD",
                "webhook_secret": "whsec",
            },
            credentials={"secret_key": "adyen_key"},
        )
        return AdyenPaymentProvider(cfg)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://checkout-test.adyen.com/v68"
        assert "JPY" in p.config.settings["supported_currencies"]

    def test_process_payment(self):
        req = PaymentRequest(amount=3000, currency="USD")
        result = _run(self._provider().process_payment(req))
        assert result.success is True
        assert result.payment_id.startswith("adyen_")
        assert result.status == PaymentStatus.SUCCEEDED

    def test_refund(self):
        result = _run(self._provider().refund(RefundRequest(payment_id="adyen_x")))
        assert result.status == PaymentStatus.REFUNDED

    def test_get_payment(self):
        result = _run(self._provider().get_payment("adyen_123"))
        assert result.success is True

    def test_create_customer(self):
        c = Customer(email="ad@test.com")
        result = _run(self._provider().create_customer(c))
        assert result.id.startswith("shopper_")

    def test_attach_payment_method(self):
        pm = PaymentMethod(type="card")
        result = _run(self._provider().attach_payment_method("shopper_1", pm))
        assert result.id.startswith("token_")

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True


# ===================================================================
# CUSTOM PAYMENT PROVIDER
# ===================================================================


class TestCustomPaymentProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="custom-pay",
            provider_type=ProviderType.PAYMENT,
            settings={
                "merchant_name": "CP",
                "currency": "USD",
                "webhook_secret": "whsec",
            },
            credentials={"secret_key": "ck"},
        )
        return CustomPaymentProvider(cfg)

    def test_process_payment(self):
        req = PaymentRequest(amount=999, currency="USD")
        result = _run(self._provider().process_payment(req))
        assert result.success is True
        assert result.payment_id.startswith("custom_")
        assert result.status == PaymentStatus.SUCCEEDED

    def test_refund(self):
        result = _run(self._provider().refund(RefundRequest(payment_id="custom_x")))
        assert result.status == PaymentStatus.REFUNDED

    def test_get_payment(self):
        result = _run(self._provider().get_payment("custom_1"))
        assert result.success is True

    def test_create_customer(self):
        c = Customer(email="cp@test.com")
        result = _run(self._provider().create_customer(c))
        assert result.id.startswith("custom_")

    def test_attach_payment_method(self):
        pm = PaymentMethod(type="wallet")
        result = _run(self._provider().attach_payment_method("custom_c", pm))
        assert result.id.startswith("custom_")

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True
# ===================================================================
# MONITORING DATA CLASSES
# ===================================================================


class TestMonitoringDataclasses:
    def test_metric_defaults(self):
        m = Metric(name="cpu_usage", value=0.75)
        assert m.name == "cpu_usage"
        assert m.value == 0.75
        assert m.metric_type == MetricType.GAUGE
        assert m.labels == {}

    def test_alert_defaults(self):
        a = Alert(id="a1", name="HighCPU")
        assert a.severity == AlertSeverity.MEDIUM
        assert a.status == AlertStatus.FIRING
        assert a.labels == {}

    def test_alert_rule_defaults(self):
        r = AlertRule(name="rule1", expr="cpu > 0.9")
        assert r.name == "rule1"
        assert r.expr == "cpu > 0.9"
        assert r.severity == AlertSeverity.MEDIUM
        assert r.for_duration == "5m"

    def test_dashboard_defaults(self):
        d = Dashboard(id="d1", title="Main")
        assert d.title == "Main"
        assert d.panels == []
        assert d.tags == []
        assert d.time_range == "1h"

    def test_notification_channel_defaults(self):
        nc = NotificationChannel(id="nc1", name="slack", type="slack")
        assert nc.type == "slack"
        assert nc.enabled is True
        assert nc.config == {}

    def test_query_result_defaults(self):
        qr = QueryResult(success=True)
        assert qr.success is True
        assert qr.data == []
        assert qr.execution_time_ms == 0.0


# ===================================================================
# PROMETHEUS PROVIDER
# ===================================================================


class TestPrometheusProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="prom-test",
            provider_type=ProviderType.MONITORING,
            settings={"default_datasource": "prom", "retention_days": 90},
            credentials={"api_key": "prom-key"},
        )
        return PrometheusProvider(cfg)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "http://prometheus:9090"
        assert p.config.settings["query_engine"] == "promql"

    def test_provider_type(self):
        assert self._provider().provider_type == ProviderType.MONITORING

    def test_write_metrics(self):
        m = [Metric(name="up", value=1.0)]
        assert _run(self._provider().write_metrics(m)) is True

    def test_query_metrics(self):
        result = _run(self._provider().query_metrics("up"))
        assert result.success is True
        assert result.data[0]["metric"]["__name__"] == "up"
        assert result.execution_time_ms == 15.5

    def test_create_alert_rule(self):
        rule = AlertRule(name="alert1", expr="up == 0")
        result = _run(self._provider().create_alert_rule(rule))
        assert result.id.startswith("rule_")

    def test_get_alert_rule(self):
        assert _run(self._provider().get_alert_rule("rule_1")) is None

    def test_delete_alert_rule(self):
        assert _run(self._provider().delete_alert_rule("rule_1")) is True

    def test_list_alert_rules(self):
        assert _run(self._provider().list_alert_rules()) == []

    def test_get_active_alerts(self):
        assert _run(self._provider().get_active_alerts()) == []

    def test_create_dashboard(self):
        d = Dashboard(id="", title="MyDash")
        result = _run(self._provider().create_dashboard(d))
        assert result.id.startswith("dash_")

    def test_get_dashboard(self):
        assert _run(self._provider().get_dashboard("dash_1")) is None

    def test_delete_dashboard(self):
        assert _run(self._provider().delete_dashboard("dash_1")) is True

    def test_list_dashboards(self):
        assert _run(self._provider().list_dashboards()) == []

    def test_create_notification_channel(self):
        nc = NotificationChannel(id="", name="pager", type="pagerduty")
        result = _run(self._provider().create_notification_channel(nc))
        assert result.id.startswith("chan_")

    def test_test_notification_channel(self):
        assert _run(self._provider().test_notification_channel("chan_1")) is True

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True

    def test_shutdown(self):
        p = self._provider()
        p._client = object()
        _run(p.shutdown())
        assert p._client is None


# ===================================================================
# DATADOG PROVIDER
# ===================================================================


class TestDatadogProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="dd-test",
            provider_type=ProviderType.MONITORING,
            settings={"default_datasource": "dd", "retention_days": 30},
            credentials={"api_key": "dd-key"},
        )
        return DatadogProvider(cfg)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://api.datadoghq.com"
        assert p.config.settings["site"] == "datadoghq.com"

    def test_write_metrics(self):
        assert _run(self._provider().write_metrics([Metric(name="m", value=1)])) is True

    def test_query_metrics(self):
        result = _run(self._provider().query_metrics("avg:system.cpu.user{*}"))
        assert result.success is True
        assert result.data[0]["metric"] == "system.cpu.user"
        assert result.execution_time_ms == 25.0

    def test_create_alert_rule(self):
        rule = AlertRule(name="dd_rule", expr="avg(last_5m):anomaly_detector(...)")
        result = _run(self._provider().create_alert_rule(rule))
        assert result.id.startswith("dd_rule_")

    def test_get_alert_rule(self):
        assert _run(self._provider().get_alert_rule("x")) is None

    def test_delete_alert_rule(self):
        assert _run(self._provider().delete_alert_rule("x")) is True

    def test_list_alert_rules(self):
        assert _run(self._provider().list_alert_rules()) == []

    def test_get_active_alerts(self):
        assert _run(self._provider().get_active_alerts()) == []

    def test_create_dashboard(self):
        d = Dashboard(id="", title="DDDash")
        result = _run(self._provider().create_dashboard(d))
        assert result.id.startswith("dd_dash_")

    def test_get_dashboard(self):
        assert _run(self._provider().get_dashboard("x")) is None

    def test_delete_dashboard(self):
        assert _run(self._provider().delete_dashboard("x")) is True

    def test_list_dashboards(self):
        assert _run(self._provider().list_dashboards()) == []

    def test_create_notification_channel(self):
        nc = NotificationChannel(id="", name="dd_slack", type="slack")
        result = _run(self._provider().create_notification_channel(nc))
        assert result.id.startswith("dd_chan_")

    def test_test_notification_channel(self):
        assert _run(self._provider().test_notification_channel("c1")) is True

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True


# ===================================================================
# NEW RELIC PROVIDER
# ===================================================================


class TestNewRelicProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="nr-test",
            provider_type=ProviderType.MONITORING,
            settings={"default_datasource": "nr", "retention_days": 30},
            credentials={"api_key": "nr-key"},
        )
        return NewRelicProvider(cfg)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://api.newrelic.com"
        assert p.config.settings["region"] == "US"

    def test_write_metrics(self):
        assert _run(self._provider().write_metrics([Metric(name="m", value=1)])) is True

    def test_query_metrics(self):
        result = _run(self._provider().query_metrics("SELECT average(duration) FROM Transaction"))
        assert result.success is True
        assert result.data[0]["nrql"] == "SELECT average(duration) FROM Transaction"
        assert result.data[0]["results"][0]["count"] == 100
        assert result.execution_time_ms == 30.0

    def test_create_alert_rule(self):
        rule = AlertRule(name="nr_rule", expr="nrql(...)")
        result = _run(self._provider().create_alert_rule(rule))
        assert result.id.startswith("nr_rule_")

    def test_get_alert_rule(self):
        assert _run(self._provider().get_alert_rule("x")) is None

    def test_delete_alert_rule(self):
        assert _run(self._provider().delete_alert_rule("x")) is True

    def test_list_alert_rules(self):
        assert _run(self._provider().list_alert_rules()) == []

    def test_get_active_alerts(self):
        assert _run(self._provider().get_active_alerts()) == []

    def test_create_dashboard(self):
        d = Dashboard(id="", title="NRDash")
        result = _run(self._provider().create_dashboard(d))
        assert result.id.startswith("nr_dash_")

    def test_get_dashboard(self):
        assert _run(self._provider().get_dashboard("x")) is None

    def test_delete_dashboard(self):
        assert _run(self._provider().delete_dashboard("x")) is True

    def test_list_dashboards(self):
        assert _run(self._provider().list_dashboards()) == []

    def test_create_notification_channel(self):
        nc = NotificationChannel(id="", name="nr_email", type="email")
        result = _run(self._provider().create_notification_channel(nc))
        assert result.id.startswith("nr_chan_")

    def test_test_notification_channel(self):
        assert _run(self._provider().test_notification_channel("c1")) is True

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True


# ===================================================================
# GRAFANA CLOUD PROVIDER
# ===================================================================


class TestGrafanaCloudProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="gc-test",
            provider_type=ProviderType.MONITORING,
            settings={"default_datasource": "gc", "retention_days": 60},
            credentials={"api_key": "gc-key"},
        )
        return GrafanaCloudProvider(cfg)

    def test_defaults(self):
        p = self._provider()
        assert p.config.settings["api_base_url"] == "https://grafana.com/api"
        assert p.config.settings["stack_slug"] == ""

    def test_write_metrics(self):
        assert _run(self._provider().write_metrics([Metric(name="m", value=1)])) is True

    def test_query_metrics(self):
        result = _run(self._provider().query_metrics("up"))
        assert result.success is True
        assert result.data[0]["metric"] == "up"
        assert result.execution_time_ms == 20.0

    def test_create_alert_rule(self):
        rule = AlertRule(name="gc_rule", expr="up == 0")
        result = _run(self._provider().create_alert_rule(rule))
        assert result.id.startswith("gc_rule_")

    def test_get_alert_rule(self):
        assert _run(self._provider().get_alert_rule("x")) is None

    def test_delete_alert_rule(self):
        assert _run(self._provider().delete_alert_rule("x")) is True

    def test_list_alert_rules(self):
        assert _run(self._provider().list_alert_rules()) == []

    def test_get_active_alerts(self):
        assert _run(self._provider().get_active_alerts()) == []

    def test_create_dashboard(self):
        d = Dashboard(id="", title="GCDash")
        result = _run(self._provider().create_dashboard(d))
        assert result.id.startswith("gc_dash_")

    def test_get_dashboard(self):
        assert _run(self._provider().get_dashboard("x")) is None

    def test_delete_dashboard(self):
        assert _run(self._provider().delete_dashboard("x")) is True

    def test_list_dashboards(self):
        assert _run(self._provider().list_dashboards()) == []

    def test_create_notification_channel(self):
        nc = NotificationChannel(id="", name="gc_webhook", type="webhook")
        result = _run(self._provider().create_notification_channel(nc))
        assert result.id.startswith("gc_chan_")

    def test_test_notification_channel(self):
        assert _run(self._provider().test_notification_channel("c1")) is True

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True


# ===================================================================
# CUSTOM MONITORING PROVIDER
# ===================================================================


class TestCustomMonitoringProvider:
    def _provider(self):
        cfg = ProviderConfig(
            name="custom-mon",
            provider_type=ProviderType.MONITORING,
            settings={"default_datasource": "custom", "retention_days": 14},
            credentials={"api_key": "ck"},
        )
        return CustomMonitoringProvider(cfg)

    def test_write_metrics(self):
        assert _run(self._provider().write_metrics([Metric(name="m", value=1)])) is True

    def test_query_metrics(self):
        result = _run(self._provider().query_metrics("my_query"))
        assert result.success is True
        assert result.data[0]["custom"] is True
        assert result.data[0]["query"] == "my_query"
        assert result.execution_time_ms == 10.0

    def test_create_alert_rule(self):
        rule = AlertRule(name="cm_rule", expr="expr1")
        result = _run(self._provider().create_alert_rule(rule))
        assert result.id.startswith("custom_rule_")

    def test_get_alert_rule(self):
        assert _run(self._provider().get_alert_rule("x")) is None

    def test_delete_alert_rule(self):
        assert _run(self._provider().delete_alert_rule("x")) is True

    def test_list_alert_rules(self):
        assert _run(self._provider().list_alert_rules()) == []

    def test_get_active_alerts(self):
        assert _run(self._provider().get_active_alerts()) == []

    def test_create_dashboard(self):
        d = Dashboard(id="", title="CMDash")
        result = _run(self._provider().create_dashboard(d))
        assert result.id.startswith("custom_dash_")

    def test_get_dashboard(self):
        assert _run(self._provider().get_dashboard("x")) is None

    def test_delete_dashboard(self):
        assert _run(self._provider().delete_dashboard("x")) is True

    def test_list_dashboards(self):
        assert _run(self._provider().list_dashboards()) == []

    def test_create_notification_channel(self):
        nc = NotificationChannel(id="", name="cm_slack", type="slack")
        result = _run(self._provider().create_notification_channel(nc))
        assert result.id.startswith("custom_chan_")

    def test_test_notification_channel(self):
        assert _run(self._provider().test_notification_channel("c1")) is True

    def test_initialize(self):
        assert _run(self._provider().initialize()) is True

    def test_health_check(self):
        assert _run(self._provider().health_check())["healthy"] is True
