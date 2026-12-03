from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Timestamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Block(Timestamped):
    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    floors = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1)]
    )
    additional_information = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Dormitory(Timestamped):
    class Type(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"
        OTHER = "other", "Other"

    block = models.ForeignKey(
        Block, on_delete=models.CASCADE, related_name="dormitories"
    )
    name = models.CharField(max_length=120)
    dormitory_type = models.CharField(
        max_length=10, choices=Type.choices, default=Type.OTHER
    )
    floor = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1)]
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["block", "name"], name="unique_dormitory_name_per_block"
            )
        ]

    def __str__(self):
        return f"{self.block} · {self.name}"


class FacilityInspection(Timestamped):
    class Condition(models.TextChoices):
        SATISFACTORY = "satisfactory", "Satisfactory"
        NEEDS_IMPROVEMENT = "needs_improvement", "Needs improvement"
        UNSATISFACTORY = "unsatisfactory", "Unsatisfactory"

    block = models.ForeignKey(
        Block, on_delete=models.PROTECT, related_name="inspections"
    )
    floor = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    location = models.CharField(max_length=160, blank=True)
    facility_type = models.CharField(max_length=120)
    total = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    functional = models.PositiveIntegerField(default=0)
    damaged = models.PositiveIntegerField(default=0)
    needs_review = models.PositiveIntegerField(default=0)
    condition = models.CharField(max_length=24, choices=Condition.choices)
    observations = models.TextField(blank=True)
    evidence = models.FileField(upload_to="inspection-evidence/", blank=True)
    inspected_at = models.DateTimeField()
    inspector = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="facility_inspections",
    )

    class Meta:
        ordering = ["-inspected_at"]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.functional + self.damaged + self.needs_review > self.total:
            raise ValidationError(
                "Functional, damaged, and review counts cannot exceed total facilities."
            )
        if self.floor > self.block.floors:
            raise ValidationError(
                {
                    "floor": "The selected floor exceeds the number of floors in this block."
                }
            )

    def __str__(self):
        return f"{self.block} · {self.facility_type} · floor {self.floor}"


class Business(Timestamped):
    class Ownership(models.TextChoices):
        SHEMACHOCH = "shemachoch", "Shemachoch-operated"
        PRIVATE = "private", "Private"
        UNIVERSITY = "university", "University-authorized"

    name = models.CharField(max_length=160, unique=True)
    category = models.CharField(max_length=100)
    ownership = models.CharField(max_length=20, choices=Ownership.choices)
    location = models.CharField(max_length=180)
    services = models.TextField(blank=True)
    products = models.TextField(blank=True)
    registration_information = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class BusinessInspection(Timestamped):
    class Category(models.TextChoices):
        SANITATION = "sanitation", "Sanitation and cleanliness"
        PRICING = "pricing", "Pricing and affordability"
        FOOD_QUALITY = "food_quality", "Food quality and freshness"
        PRODUCT_SAFETY = "product_safety", "Expiration and product safety"
        OPERATIONS = "operations", "Service and operations"

    class Result(models.TextChoices):
        SATISFACTORY = "satisfactory", "Satisfactory"
        NEEDS_IMPROVEMENT = "needs_improvement", "Needs improvement"
        UNSATISFACTORY = "unsatisfactory", "Unsatisfactory"

    business = models.ForeignKey(
        Business, on_delete=models.PROTECT, related_name="inspections"
    )
    category = models.CharField(max_length=24, choices=Category.choices)
    result = models.CharField(max_length=24, choices=Result.choices)
    observations = models.TextField(blank=True)
    identified_problems = models.TextField(blank=True)
    recommended_action = models.TextField(blank=True)
    evidence = models.FileField(upload_to="inspection-evidence/", blank=True)
    inspected_at = models.DateTimeField()
    inspector = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="business_inspections",
    )

    class Meta:
        ordering = ["-inspected_at"]

    def __str__(self):
        return f"{self.business} · {self.get_category_display()}"


class Defect(Timestamped):
    class Category(models.TextChoices):
        ELECTRICAL = "electrical", "Electrical"
        WATER = "water", "Water"
        SANITATION = "sanitation", "Sanitation"
        STRUCTURAL = "structural", "Structural"
        FOOD_QUALITY = "food_quality", "Food quality"
        PRICING = "pricing", "Pricing"
        EXPIRATION = "expiration", "Expiration and product safety"
        OTHER = "other", "Other"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not started"
        UNDER_REVIEW = "under_review", "Under review"
        IN_PROGRESS = "in_progress", "In progress"
        REVISION_COMPLETED = "revision_completed", "Revision completed"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    title = models.CharField(max_length=180)
    description = models.TextField()
    category = models.CharField(max_length=24, choices=Category.choices)
    block = models.ForeignKey(
        Block, null=True, blank=True, on_delete=models.PROTECT, related_name="defects"
    )
    business = models.ForeignKey(
        Business,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="defects",
    )
    floor = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1)]
    )
    location = models.CharField(max_length=180, blank=True)
    priority = models.CharField(
        max_length=10, choices=Priority.choices, default=Priority.MEDIUM
    )
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.NOT_STARTED
    )
    recommended_action = models.TextField(blank=True)
    evidence = models.FileField(upload_to="defect-evidence/", blank=True)
    reported_at = models.DateTimeField(auto_now_add=True)
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="reported_defects",
    )

    class Meta:
        ordering = ["-reported_at"]

    def clean(self):
        from django.core.exceptions import ValidationError

        if not self.block_id and not self.business_id and not self.location:
            raise ValidationError(
                "A defect must identify a block, a business, or a location."
            )
        if self.floor and self.block_id and self.floor > self.block.floors:
            raise ValidationError(
                {
                    "floor": "The selected floor exceeds the number of floors in this block."
                }
            )

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"


class DefectUpdate(models.Model):
    defect = models.ForeignKey(Defect, on_delete=models.CASCADE, related_name="updates")
    previous_status = models.CharField(max_length=24, choices=Defect.Status.choices)
    new_status = models.CharField(max_length=24, choices=Defect.Status.choices)
    comment = models.TextField(blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="defect_updates",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.defect_id}: {self.previous_status} → {self.new_status}"


class PersonalNote(Timestamped):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="personal_notes",
    )
    title = models.CharField(max_length=180)
    body = models.TextField(blank=True)
    category = models.CharField(max_length=80, blank=True)
    pinned = models.BooleanField(default=False)
    completed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-pinned", "-updated_at"]

    def __str__(self):
        return self.title
