import logging
import re


AUTH_CAPABILITY_PATH = re.compile(
    r"(?P<prefix>/(?:activate|password-reset-confirm|invitation/set-password)/)"
    r"[^/\s?#]+/[^/\s?#]+(?P<slash>/?)",
    re.IGNORECASE,
)


class AuthCapabilityPathFilter(logging.Filter):
    """Remove signed auth-link segments from Django request and CSRF logs."""

    def filter(self, record):
        message = record.getMessage()
        safe_message = AUTH_CAPABILITY_PATH.sub(
            r"\g<prefix>[REDACTED]/[REDACTED]\g<slash>",
            message,
        )
        if safe_message != message:
            record.msg = safe_message
            record.args = ()
            if hasattr(record, "request"):
                record.request = None
        return True
