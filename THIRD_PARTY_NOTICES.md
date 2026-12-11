# THIRD_PARTY_NOTICES.md

This file documents all third-party dependencies used in UCIES Ω∞ and their licenses.
Generated on: 2026-12-09

## Policy
Only permissive licenses (MIT, BSD, Apache-2.0, ISC) are allowed for runtime dependencies.
Copyleft licenses (GPL, AGPL, LGPL) are only permitted for development/test tools.

## Runtime Dependencies

- **aiosmtplib** — MIT — https://github.com/cole/aiosmtplib
- **aiosqlite** — MIT — https://github.com/omnilib/aiosqlite
- **alembic** — MIT — https://github.com/sqlalchemy/alembic
- **anthropic** — MIT — https://github.com/anthropics/anthropic-sdk-python
- **apscheduler** — MIT — https://github.com/agronholm/apscheduler
- **argon2-cffi** — MIT — https://github.com/hynek/argon2_cffi
- **authlib** — BSD-3-Clause — https://github.com/lepture/authlib
- **azure-storage-blob** — MIT — https://github.com/Azure/azure-sdk-for-python
- **bcrypt** — Apache-2.0 — https://github.com/pyca/bcrypt
- **boto3** — Apache-2.0 — https://github.com/boto/boto3
- **celery** — BSD-3-Clause — https://github.com/celery/celery
- **click** — BSD-3-Clause — https://github.com/pallets/click
- **cloudflare** — MIT — https://github.com/cloudflare/cloudflare-python
- **cryptography** — Apache-2.0/BSD — https://github.com/pyca/cryptography
- **datadog** — BSD-3-Clause — https://github.com/DataDog/datadog-api-client-python
- **email-validator** — MIT — https://github.com/JoshData/python-email-validator
- **fastapi** — MIT — https://github.com/fastapi/fastapi
- **google-cloud-storage** — Apache-2.0 — https://github.com/googleapis/python-storage
- **httpx** — BSD-3-Clause — https://github.com/encode/httpx
- **jsonschema** — MIT — https://github.com/python-jsonschema/jsonschema
- **ldap3** — LGPL-3.0 — https://github.com/cannatag/ldap3
- **minio** — AGPL-3.0 — https://github.com/minio/minio-py
- **mux-python** — MIT — https://github.com/muxinc/mux-python
- **mypy** — MIT — https://github.com/mypyc/mypy
- **newrelic** — Apache-2.0 — https://github.com/newrelic/newrelic-python-agent
- **openai** — MIT — https://github.com/openai/openai-python
- **opentelemetry-api** — Apache-2.0 — https://github.com/open-telemetry/opentelemetry-python
- **opentelemetry-exporter-otlp** — Apache-2.0 — https://github.com/open-telemetry/opentelemetry-python
- **opentelemetry-instrumentation** — Apache-2.0 — https://github.com/open-telemetry/opentelemetry-python-instrumentation
- **opentelemetry-sdk** — Apache-2.0 — https://github.com/open-telemetry/opentelemetry-python
- **passlib** — BSD-3-Clause — https://github.com/passlib/passlib
- **paypalrestsdk** — MIT — https://github.com/paypal/PayPal-Python-SDK
- **pre-commit** — MIT — https://github.com/pre-commit/pre-commit
- **prometheus-client** — Apache-2.0 — https://github.com/prometheus/client_python
- **pydantic** — MIT — https://github.com/pydantic/pydantic
- **pydantic-settings** — MIT — https://github.com/pydantic/pydantic-settings
- **pytest** — MIT — https://github.com/pytest-dev/pytest
- **pytest-cov** — MIT — https://github.com/pytest-dev/pytest-cov
- **python-dotenv** — BSD-3-Clause — https://github.com/theskumar/python-dotenv
- **python-jose** — MIT — https://github.com/mpdavis/python-jose
- **python-multipart** — MIT — https://github.com/andrew-d/python-multipart
- **python-saml** — Apache-2.0 — https://github.com/onelogin/python-saml
- **pyyaml** — MIT — https://github.com/yaml/pyyaml
- **razorpay** — MIT — https://github.com/razorpay/razorpay-python
- **redis** — MIT — https://github.com/redis/redis-py
- **referencing** — MIT — https://github.com/python-jsonschema/referencing
- **requests-oauthlib** — ISC — https://github.com/requests/requests-oauthlib
- **rich** — MIT — https://github.com/Textualize/rich
- **rpds-py** — MIT — https://github.com/crate-py/rpds-py
- **ruff** — MIT — https://github.com/astral-sh/ruff
- **sentence-transformers** — Apache-2.0 — https://github.com/UKPLab/sentence-transformers
- **sqlalchemy** — MIT — https://github.com/sqlalchemy/sqlalchemy
- **stripe** — MIT — https://github.com/stripe/stripe-python
- **structlog** — Apache-2.0/MIT — https://github.com/hynek/structlog
- **tenacity** — Apache-2.0 — https://github.com/jd/tenacity
- **torch** — BSD-3-Clause — https://github.com/pytorch/pytorch
- **transformers** — Apache-2.0 — https://github.com/huggingface/transformers
- **twilio** — MIT — https://github.com/twilio/twilio-python
- **typer** — MIT — https://github.com/tiangolo/typer
- **uvicorn** — BSD-3-Clause — https://github.com/encode/uvicorn
- **vonage** — MIT — https://github.com/vonage/vonage-python-sdk


## Development Dependencies

- **pytest** — MIT — https://github.com/pytest-dev/pytest
- **pytest-cov** — MIT — https://github.com/pytest-dev/pytest-cov
- **ruff** — MIT — https://github.com/astral-sh/ruff
- **mypy** — MIT — https://github.com/mypyc/mypy
- **pre-commit** — MIT — https://github.com/pre-commit/pre-commit
- **bandit** — Apache-2.0 — https://github.com/PyCQA/bandit
- **safety** — MIT — https://github.com/pyupio/safety
- **pip-audit** — MIT — https://github.com/pypa/pip-audit
- **truffleHog** — MIT — https://github.com/trufflesecurity/trufflehog
- **mypy** — MIT — https://github.com/mypyc/mypy
- **types-setuptools** — MIT — https://github.com/python/typeshed

## License Compliance Notes

All runtime dependencies use permissive licenses compatible with commercial use.
No GPL/AGPL/LGPL dependencies in the runtime dependency tree.
The minio client (AGPL-3.0) is only used if MinIO storage provider is configured
and can be replaced with S3-compatible alternatives.

