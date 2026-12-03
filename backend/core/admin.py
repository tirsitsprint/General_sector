from django.contrib import admin

from .models import (
    Block,
    Business,
    BusinessInspection,
    Defect,
    DefectUpdate,
    Dormitory,
    FacilityInspection,
    PersonalNote,
)


class DormitoryInline(admin.TabularInline):
    model = Dormitory
    extra = 0


@admin.register(Block)
class BlockAdmin(admin.ModelAdmin):
    list_display = ("name", "floors", "created_at")
    search_fields = ("name", "description")
    inlines = [DormitoryInline]


@admin.register(Defect)
class DefectAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "priority", "status", "reported_at")
    list_filter = ("status", "category", "priority", "reported_at")
    search_fields = ("title", "description", "location")
    readonly_fields = ("reported_at", "created_at", "updated_at")

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "ownership", "location", "is_active")
    list_filter = ("category", "ownership", "is_active")
    search_fields = ("name", "location", "products")


@admin.register(FacilityInspection)
class FacilityInspectionAdmin(admin.ModelAdmin):
    list_display = (
        "block",
        "floor",
        "facility_type",
        "condition",
        "inspected_at",
        "inspector",
    )
    list_filter = ("condition", "facility_type", "inspected_at")
    search_fields = ("block__name", "facility_type", "location")


@admin.register(BusinessInspection)
class BusinessInspectionAdmin(admin.ModelAdmin):
    list_display = ("business", "category", "result", "inspected_at", "inspector")
    list_filter = ("category", "result", "inspected_at")
    search_fields = ("business__name", "identified_problems")


@admin.register(DefectUpdate)
class DefectUpdateAdmin(admin.ModelAdmin):
    list_display = (
        "defect",
        "previous_status",
        "new_status",
        "updated_by",
        "created_at",
    )
    list_filter = ("previous_status", "new_status", "created_at")
    readonly_fields = (
        "defect",
        "previous_status",
        "new_status",
        "comment",
        "updated_by",
        "created_at",
    )


@admin.register(PersonalNote)
class PersonalNoteAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "category", "pinned", "completed", "updated_at")
    list_filter = ("pinned", "completed", "category")
    search_fields = ("title", "body", "owner__username")
