from rest_framework.permissions import BasePermission, IsAuthenticated


class SectorAccess(BasePermission):
    """Grant write access to records according to the user's sector group."""

    inspector_write_actions = {
        "defects",
        "defect-updates",
        "facility-inspections",
        "business-inspections",
        "notes",
    }

    def has_permission(self, request, view):
        if not IsAuthenticated().has_permission(request, view):
            return False
        if request.user.is_superuser or request.method in ("GET", "HEAD", "OPTIONS"):
            return True

        groups = set(request.user.groups.values_list("name", flat=True))
        if "General Service Administrator" in groups:
            return True
        if "Sector Supervisor" in groups:
            return getattr(view, "basename", "") == "defects" and request.method in (
                "PUT",
                "PATCH",
            )
        return (
            "General Service Inspector" in groups
            and getattr(view, "basename", "") in self.inspector_write_actions
        )

    def has_object_permission(self, request, view, obj):
        if hasattr(obj, "owner_id"):
            return obj.owner_id == request.user.id
        return True
