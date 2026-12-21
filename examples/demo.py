"""End-to-end demo. Run from the project root:

    python3 examples/demo.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from privacy_compliance import PrivacyPlatform  # noqa: E402
from privacy_compliance.classification import classify_record  # noqa: E402
from privacy_compliance.masking import redact_text  # noqa: E402


def main() -> int:
    platform = PrivacyPlatform(organization_name="Example Organization")

    policy = platform.create_policy("Privacy Policy", "2.0")
    platform.publish_policy(policy["id"])

    consent = platform.grant_consent("subject-1", "marketing")
    print("consented:", platform.is_consented("subject-1", "marketing"))
    platform.withdraw_consent(consent["id"])
    print("after withdrawal:",
          platform.is_consented("subject-1", "marketing"))

    dsr = platform.create_dsr("subject-1", "access", jurisdiction="GDPR")
    print("DSR due:", dsr["due_on"])

    platform.add_asset("Customer database", "Data team", "postgres",
                       categories=["contact", "identity"],
                       sensitivity="confidential")
    platform.add_vendor("Analytics Co", "analytics", "DE", dpa_signed=True)
    platform.add_retention_policy("contact", 730)
    platform.add_cookie("_analytics", "example.com", "analytics")

    record = {"email": "person@example.com", "salary": 5000,
              "diagnosis": "example"}
    print("classification:", classify_record(record))
    print("redacted:", redact_text("Contact person@example.com today"))

    status, body = platform.handle_request("GET", "/health")
    print("health:", status, body)
    print()
    print(platform.markdown_report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
