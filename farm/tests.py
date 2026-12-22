from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import RobotTask, RobotUnit


class SmartFarmingTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="tester", email="tester@farm.local", password="Password123", first_name="Test Farmer"
        )

    def test_public_pages_load(self):
        for name in ("home", "login", "register"):
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 200)

    def test_language_switch(self):
        resp = self.client.get(reverse("set_language", args=["te"]), follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self.client.session["farm_lang"], "te")

    def test_authenticated_pages_and_flows(self):
        self.client.force_login(self.user)
        for name in (
            "dashboard",
            "crop_recommendation",
            "fertilizer_recommendation",
            "disease_detection",
            "weather",
            "soil_analysis",
            "irrigation_recommendation",
            "robot_control",
            "profit_estimator",
            "history",
            "profile",
        ):
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 200, f"Page {name} failed")

        # Crop recommendation POST
        resp = self.client.post(
            reverse("crop_recommendation"),
            {
                "nitrogen": 90,
                "phosphorus": 45,
                "potassium": 42,
                "temperature": 27,
                "humidity": 82,
                "ph": 6.4,
                "rainfall": 220,
                "soil_type": "Clay",
                "season": "Kharif",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(self.user.crop_recommendations.exists())

        # Fertilizer POST
        resp = self.client.post(
            reverse("fertilizer_recommendation"),
            {
                "crop": "Rice",
                "growth_stage": "Vegetative",
                "soil_type": "Loamy",
                "nitrogen": 45,
                "phosphorus": 28,
                "potassium": 35,
                "ph": 6.4,
                "area_acres": 2.0,
                "preference": "Balanced",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(self.user.fertilizer_recommendations.exists())

        # Soil POST
        resp = self.client.post(
            reverse("soil_analysis"),
            {
                "plot_name": "South Plot",
                "soil_type": "Loamy",
                "ph": 6.7,
                "nitrogen": 80,
                "phosphorus": 45,
                "potassium": 70,
                "organic_carbon": 1.1,
                "moisture": 50,
                "ec_salinity": 0.6,
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(self.user.soil_analyses.exists())

        # Irrigation POST
        resp = self.client.post(
            reverse("irrigation_recommendation"),
            {
                "crop": "Tomato",
                "growth_stage": "Flowering",
                "soil_type": "Loamy",
                "current_moisture": 28,
                "temperature": 31,
                "humidity": 50,
                "expected_rain": 0,
                "area_acres": 1.5,
                "method": "Drip",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(self.user.irrigation_recommendations.exists())

        # Robot JSON command endpoint
        bot = RobotUnit.objects.filter(user=self.user).first()
        self.assertIsNotNone(bot)
        resp = self.client.post(reverse("robot_command", args=[bot.id]), {"action": "start"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["robot"]["status"], "Active")

        # Robot task creation
        resp = self.client.post(
            reverse("robot_control"),
            {
                "robot": bot.id,
                "title": "Test Scout",
                "task_type": "Scouting",
                "field_zone": "Zone A",
                "scheduled_time": "Today 07:00 AM",
                "notes": "Verify",
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(RobotTask.objects.filter(user=self.user).exists())

        # Disease detection with built-in sample image
        resp = self.client.post(
            reverse("disease_detection"),
            {"crop_name": "Tomato", "use_sample": "true", "symptoms_note": "brown blight spots"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(self.user.disease_detections.exists())

        # CSV export
        resp = self.client.get(reverse("export_csv", args=["crops"]))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/csv", resp["Content-Type"])
