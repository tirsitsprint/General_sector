from core.views import (
    AnalyzeDefectView,
    BlockViewSet,
    BusinessInspectionViewSet,
    BusinessViewSet,
    DefectReportView,
    DefectUpdateViewSet,
    DefectViewSet,
    DormitoryViewSet,
    FacilityInspectionViewSet,
    HealthView,
    PersonalNoteViewSet,
    ussd_callback,
)
from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register("blocks", BlockViewSet, basename="blocks")
router.register("dormitories", DormitoryViewSet, basename="dormitories")
router.register(
    "facility-inspections", FacilityInspectionViewSet, basename="facility-inspections"
)
router.register("businesses", BusinessViewSet, basename="businesses")
router.register(
    "business-inspections", BusinessInspectionViewSet, basename="business-inspections"
)
router.register("defects", DefectViewSet, basename="defects")
router.register("defect-updates", DefectUpdateViewSet, basename="defect-updates")
router.register("notes", PersonalNoteViewSet, basename="notes")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", HealthView.as_view(), name="health"),
    path("api/analyze/", AnalyzeDefectView.as_view(), name="analyze-defect"),
    path("api/reports/defects.csv", DefectReportView.as_view(), name="defect-report"),
    path("api/ussd/", ussd_callback, name="ussd-callback"),
    path("api/", include(router.urls)),
]
