from django.db import transaction
from rest_framework import serializers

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


class DormitorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Dormitory
        fields = "__all__"
        read_only_fields = ("created_at", "updated_at")


class BlockSerializer(serializers.ModelSerializer):
    dormitories = DormitorySerializer(many=True, read_only=True)

    class Meta:
        model = Block
        fields = "__all__"
        read_only_fields = ("created_at", "updated_at")


class FacilityInspectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = FacilityInspection
        fields = "__all__"
        read_only_fields = ("inspector", "created_at", "updated_at")

    def validate(self, attrs):
        block = attrs.get("block", getattr(self.instance, "block", None))
        floor = attrs.get("floor", getattr(self.instance, "floor", None))
        counts = [
            attrs.get("functional", getattr(self.instance, "functional", 0)),
            attrs.get("damaged", getattr(self.instance, "damaged", 0)),
            attrs.get("needs_review", getattr(self.instance, "needs_review", 0)),
        ]
        total = attrs.get("total", getattr(self.instance, "total", 0))
        if sum(counts) > total:
            raise serializers.ValidationError(
                "Functional, damaged, and review counts cannot exceed total facilities."
            )
        if block and floor and floor > block.floors:
            raise serializers.ValidationError(
                {"floor": "This floor exceeds the block's floor count."}
            )
        return attrs

    def create(self, validated_data):
        validated_data["inspector"] = self.context["request"].user
        return super().create(validated_data)


class BusinessSerializer(serializers.ModelSerializer):
    class Meta:
        model = Business
        fields = "__all__"
        read_only_fields = ("created_at", "updated_at")


class BusinessInspectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessInspection
        fields = "__all__"
        read_only_fields = ("inspector", "created_at", "updated_at")

    def create(self, validated_data):
        validated_data["inspector"] = self.context["request"].user
        return super().create(validated_data)


class DefectUpdateSerializer(serializers.ModelSerializer):
    updated_by_name = serializers.CharField(
        source="updated_by.get_full_name", read_only=True, default=""
    )

    class Meta:
        model = DefectUpdate
        fields = (
            "id",
            "previous_status",
            "new_status",
            "comment",
            "updated_by",
            "updated_by_name",
            "created_at",
        )
        read_only_fields = fields


class DefectSerializer(serializers.ModelSerializer):
    updates = DefectUpdateSerializer(many=True, read_only=True)
    status_comment = serializers.CharField(
        write_only=True, required=False, allow_blank=True, max_length=2000
    )
    reporter_name = serializers.CharField(
        source="reporter.get_full_name", read_only=True, default=""
    )

    class Meta:
        model = Defect
        fields = "__all__"
        read_only_fields = (
            "reporter",
            "reported_at",
            "created_at",
            "updated_at",
            "updates",
        )

    def validate(self, attrs):
        user = self.context["request"].user
        if (
            self.instance
            and user.groups.filter(name="Sector Supervisor").exists()
            and not user.groups.filter(name="General Service Administrator").exists()
            and set(self.initial_data) - {"status", "status_comment"}
        ):
            raise serializers.ValidationError(
                "Sector supervisors may update only a defect's status and status comment."
            )
        block = attrs.get("block", getattr(self.instance, "block", None))
        business = attrs.get("business", getattr(self.instance, "business", None))
        location = attrs.get("location", getattr(self.instance, "location", ""))
        floor = attrs.get("floor", getattr(self.instance, "floor", None))
        if not block and not business and not location:
            raise serializers.ValidationError(
                "Provide a block, a business, or a location."
            )
        if floor and block and floor > block.floors:
            raise serializers.ValidationError(
                {"floor": "This floor exceeds the block's floor count."}
            )
        return attrs

    def create(self, validated_data):
        validated_data["reporter"] = self.context["request"].user
        validated_data.pop("status_comment", None)
        return super().create(validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        previous_status = instance.status
        comment = validated_data.pop("status_comment", "")
        defect = super().update(instance, validated_data)
        if defect.status != previous_status:
            DefectUpdate.objects.create(
                defect=defect,
                previous_status=previous_status,
                new_status=defect.status,
                comment=comment,
                updated_by=self.context["request"].user,
            )
        return defect


class PersonalNoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = PersonalNote
        fields = "__all__"
        read_only_fields = ("owner", "created_at", "updated_at")

    def create(self, validated_data):
        validated_data["owner"] = self.context["request"].user
        return super().create(validated_data)
