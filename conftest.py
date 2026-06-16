"""Global conftest — Smart Energy Africa Platform"""
import pytest, sys, os
services = ["sea-iam-service","sea-analytics-ai","sea-rule-engine","sea-telemetry-service",
            "sea-alert-service","sea-smartmarket","sea-device-service","sea-ota-service",
            "sea-audit-service","sea-config-service","sea-lorawan-bridge","sea-digital-twin",
            "sea-notification-service","sea-connector-hub"]
for svc in services:
    path = os.path.join(os.path.dirname(__file__), svc)
    if path not in sys.path: sys.path.insert(0, path)

@pytest.fixture(scope="session", autouse=True)
def env_setup():
    os.environ.setdefault("JWT_SECRET", "sea_test_secret_do_not_use_in_production")
    os.environ.setdefault("ANTHROPIC_API_KEY", "test_key_demo_mode")
    yield
