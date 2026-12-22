from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files import File
from django.core.management.base import BaseCommand

from farm.models import (
    CropRecommendation,
    DiseaseDetection,
    FarmProfile,
    FertilizerRecommendation,
    IrrigationRecommendation,
    ProfitEstimate,
    RobotTask,
    RobotUnit,
    SoilAnalysis,
)
from farm.services import (
    analyze_leaf_image,
    analyze_soil,
    compute_profit_estimate,
    recommend_crops,
    recommend_fertilizer,
    recommend_irrigation,
)


class Command(BaseCommand):
    help = "Seed demo farmer account, admin account, and realistic smart farming records."

    def handle(self, *args, **options):
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@agrismart.local", "Admin@123")
            self.stdout.write(self.style.SUCCESS("Created admin user: admin / Admin@123"))

        user, created = User.objects.get_or_create(
            username="demo",
            defaults={
                "email": "demo@agrismart.local",
                "first_name": "Kiran Reddy",
            },
        )
        if created:
            user.set_password("SmartFarm@123")
            user.save()
            self.stdout.write(self.style.SUCCESS("Created demo farmer: demo / SmartFarm@123"))

        profile, _ = FarmProfile.objects.get_or_create(user=user)
        profile.farm_name = "Green Valley Smart Farm"
        profile.location = "Hyderabad, Telangana"
        profile.farm_size_acres = 12.5
        profile.phone = "+91 98765 43210"
        profile.save()

        if not user.crop_recommendations.exists():
            c1 = recommend_crops(88, 44, 42, 27.0, 80, 6.4, 210, "Clay", "Kharif")
            CropRecommendation.objects.create(
                user=user, nitrogen=88, phosphorus=44, potassium=42, temperature=27.0,
                humidity=80, ph=6.4, rainfall=210, soil_type="Clay", season="Kharif", **c1,
            )
            c2 = recommend_crops(105, 48, 48, 28.0, 62, 6.9, 85, "Black", "Kharif")
            CropRecommendation.objects.create(
                user=user, nitrogen=105, phosphorus=48, potassium=48, temperature=28.0,
                humidity=62, ph=6.9, rainfall=85, soil_type="Black", season="Kharif", **c2,
            )

        if not user.soil_analyses.exists():
            s_data = analyze_soil("North Paddy Plot", "Loamy", 6.5, 76, 44, 68, 0.92, 49, 0.55)
            SoilAnalysis.objects.create(
                user=user, plot_name="North Paddy Plot", soil_type="Loamy",
                ph=6.5, nitrogen=76, phosphorus=44, potassium=68,
                organic_carbon=0.92, moisture=49, ec_salinity=0.55, **s_data,
            )

        if not user.fertilizer_recommendations.exists():
            f_data = recommend_fertilizer("Rice", "Vegetative", "Loamy", 52, 30, 38, 6.4, 3.0, "Balanced")
            FertilizerRecommendation.objects.create(
                user=user, crop="Rice", growth_stage="Vegetative", soil_type="Loamy",
                nitrogen=52, phosphorus=30, potassium=38, ph=6.4, area_acres=3.0, preference="Balanced", **f_data,
            )

        if not user.irrigation_recommendations.exists():
            i_data = recommend_irrigation("Tomato", "Flowering", "Loamy", 31, 31.5, 52, 0.0, 2.5, "Drip")
            IrrigationRecommendation.objects.create(
                user=user, crop="Tomato", growth_stage="Flowering", soil_type="Loamy",
                current_moisture=31, temperature=31.5, humidity=52, expected_rain=0.0,
                area_acres=2.5, method="Drip", **i_data,
            )

        if not user.disease_detections.exists():
            sample_src = Path(settings.BASE_DIR) / "static" / "images" / "tomato-blight.jpg"
            if sample_src.exists():
                det = DiseaseDetection(
                    user=user,
                    crop_name="Tomato",
                    symptoms_note="Dark brown spots with yellow rings on lower leaves",
                    predicted_disease="Analyzing...",
                    treatment="",
                    prevention="",
                )
                with open(sample_src, "rb") as sf:
                    det.image.save("demo_tomato_blight.jpg", File(sf), save=False)
                det.save()
                res = analyze_leaf_image(det.image.path, det.crop_name, det.symptoms_note)
                for k, v in res.items():
                    setattr(det, k, v)
                det.save()

        if not user.robots.exists():
            bot1 = RobotUnit.objects.create(
                user=user, name="AgriBot-X1", model_code="AB-X1-PRO",
                role="Weeding, Spraying & Soil Scan", status="Active", mode="Auto",
                battery_pct=84, tank_pct=76, speed_kmh=4.2,
                current_zone="Zone B - Tomato Rows", pos_x=48.0, pos_y=52.0,
                area_covered_acres=4.8, last_command="Precision weeding underway",
            )
            bot2 = RobotUnit.objects.create(
                user=user, name="DroneScout-A2", model_code="DS-A2-AI",
                role="Multispectral Disease Scouting", status="Idle", mode="Eco",
                battery_pct=96, tank_pct=100, speed_kmh=0.0,
                current_zone="Base Pad 2", pos_x=82.0, pos_y=20.0,
                area_covered_acres=7.3, last_command="Aerial map synced successfully",
            )
            RobotTask.objects.create(
                user=user, robot=bot1, title="Morning Precision Weeding",
                task_type="Weeding", field_zone="Zone B - Tomato Rows",
                scheduled_time="Today, 06:30 AM", status="In Progress",
                notes="Maintain 12 cm clearance around drip emitters",
            )
            RobotTask.objects.create(
                user=user, robot=bot2, title="Early Blight Leaf Scan",
                task_type="Scouting", field_zone="Zone A - North Paddy",
                scheduled_time="Today, 09:00 AM", status="Queued",
                notes="Capture RGB and yellowing alerts",
            )
            RobotTask.objects.create(
                user=user, robot=bot1, title="Soil EC & Moisture Grid",
                task_type="Soil Scan", field_zone="Zone C - Cotton Plot",
                scheduled_time="Yesterday, 05:00 PM", status="Completed",
                notes="18 sensor points logged",
            )

        if not user.profit_estimates.exists():
            calc = compute_profit_estimate(4.0, 26.0, 2320.0, 88000.0)
            ProfitEstimate.objects.create(
                user=user, crop="Rice", area_acres=4.0,
                yield_per_acre_qtl=26.0, market_price_per_qtl=2320.0, input_cost=88000.0, **calc,
            )

        self.stdout.write(self.style.SUCCESS("Demo data seeding complete!"))
