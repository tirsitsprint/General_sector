import csv

from django.http import HttpResponse
from rest_framework import filters, mixins, status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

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
from .permissions import SectorAccess
from .serializers import (
    BlockSerializer,
    BusinessInspectionSerializer,
    BusinessSerializer,
    DefectSerializer,
    DefectUpdateSerializer,
    DormitorySerializer,
    FacilityInspectionSerializer,
    PersonalNoteSerializer,
)
from .services.analyzer import analyze_description


class SearchableModelViewSet(viewsets.ModelViewSet):
    permission_classes = [SectorAccess]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    ordering_fields = ["created_at", "updated_at"]
    ordering = ["-created_at"]


class BlockViewSet(SearchableModelViewSet):
    queryset = Block.objects.prefetch_related("dormitories").all()
    serializer_class = BlockSerializer
    search_fields = ["name", "description"]


class DormitoryViewSet(SearchableModelViewSet):
    queryset = Dormitory.objects.select_related("block").all()
    serializer_class = DormitorySerializer
    search_fields = ["name", "block__name"]
    filterset_fields = ["block", "dormitory_type"]

    def get_queryset(self):
        queryset = super().get_queryset()
        block = self.request.query_params.get("block")
        dormitory_type = self.request.query_params.get("type")
        if block:
            queryset = queryset.filter(block_id=block)
        if dormitory_type:
            queryset = queryset.filter(dormitory_type=dormitory_type)
        return queryset


class FacilityInspectionViewSet(SearchableModelViewSet):
    queryset = FacilityInspection.objects.select_related("block", "inspector").all()
    serializer_class = FacilityInspectionSerializer
    search_fields = ["block__name", "facility_type", "location", "observations"]
    ordering_fields = ["inspected_at", "created_at"]

    def get_queryset(self):
        queryset = super().get_queryset()
        block = self.request.query_params.get("block")
        floor = self.request.query_params.get("floor")
        if block:
            queryset = queryset.filter(block_id=block)
        if floor:
            queryset = queryset.filter(floor=floor)
        return queryset


class BusinessViewSet(SearchableModelViewSet):
    queryset = Business.objects.all()
    serializer_class = BusinessSerializer
    search_fields = ["name", "category", "location", "services", "products"]

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get("active") == "true":
            queryset = queryset.filter(is_active=True)
        elif self.request.query_params.get("active") == "false":
            queryset = queryset.filter(is_active=False)
        return queryset


class BusinessInspectionViewSet(SearchableModelViewSet):
    queryset = BusinessInspection.objects.select_related("business", "inspector").all()
    serializer_class = BusinessInspectionSerializer
    search_fields = ["business__name", "observations", "identified_problems"]
    ordering_fields = ["inspected_at", "created_at"]

    def get_queryset(self):
        queryset = super().get_queryset()
        business = self.request.query_params.get("business")
        category = self.request.query_params.get("category")
        if business:
            queryset = queryset.filter(business_id=business)
        if category:
            queryset = queryset.filter(category=category)
        return queryset


class DefectViewSet(SearchableModelViewSet):
    http_method_names = ["get", "post", "put", "patch", "head", "options"]
    queryset = (
        Defect.objects.select_related("block", "business", "reporter")
        .prefetch_related("updates")
        .all()
    )
    serializer_class = DefectSerializer
    search_fields = [
        "title",
        "description",
        "category",
        "location",
        "block__name",
        "business__name",
    ]
    ordering_fields = ["reported_at", "priority", "status", "updated_at"]

    def get_queryset(self):
        queryset = super().get_queryset()
        for field in ("status", "category", "priority", "block", "business"):
            value = self.request.query_params.get(field)
            if value:
                queryset = queryset.filter(
                    **{
                        f"{field}_id"
                        if field in ("block", "business")
                        else field: value
                    }
                )
        start = self.request.query_params.get("reported_after")
        end = self.request.query_params.get("reported_before")
        if start:
            queryset = queryset.filter(reported_at__date__gte=start)
        if end:
            queryset = queryset.filter(reported_at__date__lte=end)
        return queryset

    def perform_update(self, serializer):
        serializer.save()


class DefectUpdateViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    permission_classes = [SectorAccess]
    queryset = DefectUpdate.objects.select_related("updated_by", "defect").all()
    serializer_class = DefectUpdateSerializer
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["created_at"]

    def get_queryset(self):
        queryset = super().get_queryset()
        defect = self.request.query_params.get("defect")
        return queryset.filter(defect_id=defect) if defect else queryset


class PersonalNoteViewSet(SearchableModelViewSet):
    serializer_class = PersonalNoteSerializer
    search_fields = ["title", "body", "category"]

    def get_queryset(self):
        return PersonalNote.objects.filter(owner=self.request.user)


class HealthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"status": "ok", "service": "general-service-api"})


class AnalyzeDefectView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        description = request.data.get("description")
        if not isinstance(description, str) or len(description) > 4000:
            return Response(
                {"description": ["Provide a description of at most 4000 characters."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            result = analyze_description(description)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(result)


class DefectReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        defects = Defect.objects.select_related("block", "business").all()
        for field in ("status", "category", "priority", "block", "business"):
            value = request.query_params.get(field)
            if value:
                defects = defects.filter(
                    **{
                        f"{field}_id"
                        if field in ("block", "business")
                        else field: value
                    }
                )
        start = request.query_params.get("reported_after")
        end = request.query_params.get("reported_before")
        if start:
            defects = defects.filter(reported_at__date__gte=start)
        if end:
            defects = defects.filter(reported_at__date__lte=end)
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="defect-report.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "ID",
                "Title",
                "Description",
                "Category",
                "Priority",
                "Status",
                "Block",
                "Business",
                "Location",
                "Reported at",
            ]
        )
        for defect in defects:
            writer.writerow(
                [
                    defect.pk,
                    defect.title,
                    defect.description,
                    defect.get_category_display(),
                    defect.get_priority_display(),
                    defect.get_status_display(),
                    defect.block.name if defect.block_id else "",
                    defect.business.name if defect.business_id else "",
                    defect.location,
                    defect.reported_at.isoformat(),
                ]
            )
        return response


@api_view(["POST"])
@permission_classes([AllowAny])
def ussd_callback(request):
    phone_number = request.data.get("phoneNumber", "")
    text = request.data.get("text", "").strip()
    if (
        not isinstance(phone_number, str)
        or len(phone_number) > 32
        or not isinstance(text, str)
        or len(text) > 600
    ):
        return Response(
            {"detail": "Invalid callback parameters."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if not text:
        message = "CON General Service Monitor\n1. Open defects\n2. Report a defect"
    elif text == "1":
        open_defects = Defect.objects.exclude(
            status__in=[Defect.Status.RESOLVED, Defect.Status.CLOSED]
        ).order_by("-reported_at")[:5]
        lines = [f"{d.title[:45]} ({d.get_status_display()})" for d in open_defects]
        message = "END " + (
            "Open defects:\n" + "\n".join(lines)
            if lines
            else "There are no open defects."
        )
    elif text == "2":
        message = "CON Enter location, then * and a short description.\nExample: Block 04*Broken corridor light"
    elif text.startswith("2*"):
        parts = text.split("*", 2)
        if len(parts) != 3 or not all(part.strip() for part in parts[1:]):
            message = "END Report not saved. Include both a location and a description."
        else:
            location, description = (part.strip() for part in parts[1:])
            if len(location) > 180 or len(description) > 4000:
                message = (
                    "END Report not saved. The location or description is too long."
                )
            else:
                defect = Defect.objects.create(
                    title=description[:180],
                    description=description,
                    category=Defect.Category.OTHER,
                    location=location,
                    priority=Defect.Priority.MEDIUM,
                    status=Defect.Status.UNDER_REVIEW,
                )
                message = (
                    f"END Thank you. Defect {defect.pk} has been reported for review."
                )
    else:
        message = "END Invalid option. Dial again to start over."
    return HttpResponse(message, content_type="text/plain; charset=utf-8")
