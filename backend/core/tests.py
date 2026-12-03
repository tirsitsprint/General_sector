from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from .models import Defect, DefectUpdate, PersonalNote
from .services.analyzer import analyze_description, validate_analysis

User = get_user_model()


class AnalyzerTests(TestCase):
    def test_mock_analyzer_validates_and_flags_urgent_hazards(self):
        result = analyze_description("An exposed wire is next to the washroom.")
        self.assertEqual(result["severity"], "high")
        self.assertGreaterEqual(result["confidence"], 0)
        self.assertLessEqual(result["confidence"], 1)

    def test_analyzer_rejects_malformed_provider_output(self):
        with self.assertRaisesRegex(ValueError, "exactly"):
            validate_analysis({"summary": "Issue", "extra": True})

    def test_analyzer_rejects_out_of_range_confidence(self):
        with self.assertRaisesRegex(ValueError, "confidence"):
            validate_analysis(
                {
                    "summary": "Issue",
                    "severity": "low",
                    "recommended_action": "Inspect it.",
                    "confidence": 4,
                }
            )


class ServiceApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.inspector = User.objects.create_user(
            username="inspector", password="safe-test-password"
        )
        group, _ = Group.objects.get_or_create(name="General Service Inspector")
        self.inspector.groups.add(group)
        self.client.force_authenticate(self.inspector)

    def test_health_is_public(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], "ok")

    def test_defect_status_update_records_complete_history(self):
        defect = Defect.objects.create(
            title="Leaking tap",
            description="Water is leaking from the tap.",
            category=Defect.Category.WATER,
            location="Block 04 washroom",
            reporter=self.inspector,
        )
        response = self.client.patch(
            f"/api/defects/{defect.pk}/",
            {
                "status": Defect.Status.IN_PROGRESS,
                "status_comment": "Maintenance notified.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        update = DefectUpdate.objects.get(defect=defect)
        self.assertEqual(update.previous_status, Defect.Status.NOT_STARTED)
        self.assertEqual(update.new_status, Defect.Status.IN_PROGRESS)
        self.assertEqual(update.comment, "Maintenance notified.")
        self.assertEqual(update.updated_by, self.inspector)

    def test_supervisor_can_update_status_but_not_rewrite_a_report(self):
        supervisor = User.objects.create_user(username="supervisor")
        group, _ = Group.objects.get_or_create(name="Sector Supervisor")
        supervisor.groups.add(group)
        defect = Defect.objects.create(
            title="Broken window",
            description="The dormitory window latch is broken.",
            category=Defect.Category.STRUCTURAL,
            location="Block 07",
            reporter=self.inspector,
        )

        self.client.force_authenticate(supervisor)
        response = self.client.patch(
            f"/api/defects/{defect.pk}/",
            {"status": Defect.Status.IN_PROGRESS, "status_comment": "Repair assigned."},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        response = self.client.patch(
            f"/api/defects/{defect.pk}/",
            {"title": "Overwritten report"},
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)

    def test_defect_history_cannot_be_destroyed_with_its_report(self):
        defect = Defect.objects.create(
            title="Damaged shower",
            description="Shower is damaged.",
            category=Defect.Category.SANITATION,
            location="Block 04",
            reporter=self.inspector,
        )
        response = self.client.delete(f"/api/defects/{defect.pk}/")
        self.assertEqual(response.status_code, 405)
        self.assertTrue(Defect.objects.filter(pk=defect.pk).exists())

    def test_personal_notes_are_private_to_their_owner(self):
        other_user = User.objects.create_user(
            username="another", password="safe-test-password"
        )
        PersonalNote.objects.create(owner=other_user, title="Private reminder")
        response = self.client.get("/api/notes/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)

    def test_unauthenticated_cannot_list_defects(self):
        self.client.force_authenticate(user=None)
        response = self.client.get("/api/defects/")
        self.assertEqual(response.status_code, 401)

    def test_ussd_lists_open_defects(self):
        Defect.objects.create(
            title="Broken corridor light",
            description="The first-floor corridor light is broken.",
            category=Defect.Category.ELECTRICAL,
            location="Block 02 · Floor 1",
            reporter=self.inspector,
        )
        response = self.client.post(
            reverse("ussd-callback"), {"phoneNumber": "+251900000000", "text": "1"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Broken corridor light", response.content.decode())

    def test_ussd_can_submit_a_defect_report(self):
        response = self.client.post(
            reverse("ussd-callback"),
            {
                "phoneNumber": "+251900000000",
                "text": "2*Block 04*Broken corridor light",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("has been reported", response.content.decode())
        self.assertTrue(
            Defect.objects.filter(
                title="Broken corridor light", location="Block 04"
            ).exists()
        )
