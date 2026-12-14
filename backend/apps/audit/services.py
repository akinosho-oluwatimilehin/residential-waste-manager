from .models import AuditLog


def record_audit(
    *,
    action: str,
    entity_type: str,
    entity_id,
    actor=None,
    changes: dict | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    """Persist an immutable audit log entry for platform operations."""
    return AuditLog.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        changes_json=changes or {},
        ip_address=ip_address,
    )


def get_client_ip(request) -> str | None:
    """Extract client IP address from Django/DRF request headers."""
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")
