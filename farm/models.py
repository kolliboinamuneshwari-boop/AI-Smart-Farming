from django.contrib.auth.models import User
from django.db import models


LANGUAGE_CHOICES = [
    ("en", "English"),
    ("te", "తెలుగు (Telugu)"),
    ("hi", "हिन्दी (Hindi)"),
]

SOIL_TYPE_CHOICES = [
    ("Loamy", "Loamy"),
    ("Clay", "Clay"),
    ("Sandy", "Sandy"),
    ("Silt", "Silt"),
    ("Black", "Black (Regur)"),
    ("Red", "Red Soil"),
]

SEASON_CHOICES = [
    ("All", "All Seasons"),
    ("Kharif", "Kharif (Monsoon)"),
    ("Rabi", "Rabi (Winter)"),
    ("Zaid", "Zaid (Summer)"),
]

CROP_CHOICES = [
    ("Rice", "Rice / Paddy"),
    ("Wheat", "Wheat"),
    ("Maize", "Maize / Corn"),
    ("Cotton", "Cotton"),
    ("Sugarcane", "Sugarcane"),
    ("Tomato", "Tomato"),
    ("Potato", "Potato"),
    ("Chilli", "Chilli"),
    ("Groundnut", "Groundnut"),
    ("Soybean", "Soybean"),
    ("Chickpea", "Chickpea"),
    ("Banana", "Banana"),
    ("Mango", "Mango"),
    ("Onion", "Onion"),
    ("Millets", "Millets / Ragi"),
]

GROWTH_STAGE_CHOICES = [
    ("Basal", "Basal / Sowing"),
    ("Vegetative", "Vegetative Growth"),
    ("Flowering", "Flowering"),
    ("Fruiting", "Fruiting / Grain Fill"),
]


class FarmProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    farm_name = models.CharField(max_length=120, default="Green Horizon Farm")
    location = models.CharField(max_length=120, default="Hyderabad, Telangana")
    farm_size_acres = models.FloatField(default=5.0)
    phone = models.CharField(max_length=25, blank=True, default="")
    language = models.CharField(max_length=5, choices=LANGUAGE_CHOICES, default="en")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.farm_name}"


class CropRecommendation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="crop_recommendations")
    nitrogen = models.FloatField()
    phosphorus = models.FloatField()
    potassium = models.FloatField()
    temperature = models.FloatField()
    humidity = models.FloatField()
    ph = models.FloatField()
    rainfall = models.FloatField()
    soil_type = models.CharField(max_length=40, choices=SOIL_TYPE_CHOICES, default="Loamy")
    season = models.CharField(max_length=20, choices=SEASON_CHOICES, default="All")
    recommended_crop = models.CharField(max_length=60)
    confidence = models.FloatField(default=0.0)
    top_matches = models.JSONField(default=list)
    advisory = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.recommended_crop} ({self.confidence:.1f}%) - {self.user.username}"


class FertilizerRecommendation(models.Model):
    PREFERENCE_CHOICES = [
        ("Balanced", "Balanced (Integrated)"),
        ("Organic", "Organic Focused"),
        ("Chemical", "Fast-Release Chemical"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="fertilizer_recommendations")
    crop = models.CharField(max_length=60, choices=CROP_CHOICES)
    growth_stage = models.CharField(max_length=30, choices=GROWTH_STAGE_CHOICES, default="Vegetative")
    soil_type = models.CharField(max_length=40, choices=SOIL_TYPE_CHOICES, default="Loamy")
    nitrogen = models.FloatField()
    phosphorus = models.FloatField()
    potassium = models.FloatField()
    ph = models.FloatField(default=6.5)
    area_acres = models.FloatField(default=1.0)
    preference = models.CharField(max_length=20, choices=PREFERENCE_CHOICES, default="Balanced")
    primary_fertilizer = models.CharField(max_length=120)
    dosage_summary = models.TextField()
    deficits = models.JSONField(default=dict)
    plan_items = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.crop} ({self.growth_stage}) - {self.primary_fertilizer}"


class DiseaseDetection(models.Model):
    SEVERITY_CHOICES = [
        ("None", "Healthy"),
        ("Low", "Low"),
        ("Moderate", "Moderate"),
        ("High", "High"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="disease_detections")
    crop_name = models.CharField(max_length=60, blank=True, default="Tomato")
    image = models.ImageField(upload_to="diseases/")
    symptoms_note = models.CharField(max_length=255, blank=True, default="")
    predicted_disease = models.CharField(max_length=120)
    confidence = models.FloatField(default=0.0)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default="Low")
    health_score = models.FloatField(default=80.0)
    affected_area_pct = models.FloatField(default=0.0)
    analysis_metrics = models.JSONField(default=dict)
    treatment = models.TextField()
    organic_remedy = models.TextField(blank=True, default="")
    prevention = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.crop_name}: {self.predicted_disease} ({self.confidence:.1f}%)"


class SoilAnalysis(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="soil_analyses")
    plot_name = models.CharField(max_length=100, default="North Field")
    soil_type = models.CharField(max_length=40, choices=SOIL_TYPE_CHOICES, default="Loamy")
    ph = models.FloatField()
    nitrogen = models.FloatField()
    phosphorus = models.FloatField()
    potassium = models.FloatField()
    organic_carbon = models.FloatField(default=0.8)
    moisture = models.FloatField(default=45.0)
    ec_salinity = models.FloatField(default=0.5)
    health_score = models.FloatField(default=0.0)
    health_grade = models.CharField(max_length=30, default="Good")
    status_breakdown = models.JSONField(default=dict)
    recommendations = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.plot_name} ({self.health_score:.0f}/100)"


class IrrigationRecommendation(models.Model):
    METHOD_CHOICES = [
        ("Drip", "Drip Irrigation"),
        ("Sprinkler", "Sprinkler System"),
        ("Furrow", "Furrow Irrigation"),
        ("Flood", "Flood / Surface"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="irrigation_recommendations")
    crop = models.CharField(max_length=60, choices=CROP_CHOICES)
    growth_stage = models.CharField(max_length=30, choices=GROWTH_STAGE_CHOICES, default="Vegetative")
    soil_type = models.CharField(max_length=40, choices=SOIL_TYPE_CHOICES, default="Loamy")
    current_moisture = models.FloatField()
    temperature = models.FloatField()
    humidity = models.FloatField(default=55.0)
    expected_rain = models.FloatField(default=0.0)
    area_acres = models.FloatField(default=1.0)
    method = models.CharField(max_length=30, choices=METHOD_CHOICES, default="Drip")
    should_irrigate = models.BooleanField(default=True)
    water_depth_mm = models.FloatField(default=0.0)
    water_liters = models.FloatField(default=0.0)
    duration_minutes = models.IntegerField(default=0)
    next_interval_days = models.IntegerField(default=2)
    optimal_window = models.CharField(max_length=80, default="06:00 AM - 08:30 AM")
    water_saving_pct = models.IntegerField(default=0)
    advice = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.crop} - {self.water_depth_mm:.1f}mm ({self.method})"


class WeatherQuery(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="weather_queries")
    city = models.CharField(max_length=100)
    temperature = models.FloatField()
    humidity = models.FloatField()
    wind_speed = models.FloatField(default=0.0)
    condition = models.CharField(max_length=80, default="Partly Cloudy")
    source = models.CharField(max_length=40, default="Estimated")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.city} - {self.temperature}°C"


class RobotUnit(models.Model):
    STATUS_CHOICES = [
        ("Idle", "Idle"),
        ("Active", "Active"),
        ("Charging", "Charging"),
        ("Returning", "Returning to Dock"),
        ("Paused", "Paused"),
        ("Emergency Stop", "Emergency Stop"),
    ]
    MODE_CHOICES = [
        ("Auto", "Autonomous AI"),
        ("Eco", "Eco Solar Mode"),
        ("Manual", "Guided Manual"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="robots")
    name = models.CharField(max_length=80)
    model_code = models.CharField(max_length=40, default="AgriBot-X1")
    role = models.CharField(max_length=80, default="Multi-Task Field Robot")
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="Idle")
    mode = models.CharField(max_length=20, choices=MODE_CHOICES, default="Auto")
    battery_pct = models.IntegerField(default=88)
    tank_pct = models.IntegerField(default=74)
    speed_kmh = models.FloatField(default=0.0)
    current_zone = models.CharField(max_length=60, default="Docking Station")
    pos_x = models.FloatField(default=12.0)  # 0-100 grid coordinate
    pos_y = models.FloatField(default=15.0)
    area_covered_acres = models.FloatField(default=3.4)
    last_command = models.CharField(max_length=120, default="System Ready")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.status})"


class RobotTask(models.Model):
    TASK_TYPE_CHOICES = [
        ("Weeding", "Precision Weeding"),
        ("Spraying", "Targeted Spraying"),
        ("Seeding", "Auto Seeding"),
        ("Scouting", "Disease Scouting"),
        ("Soil Scan", "Soil Sensor Scan"),
        ("Irrigation", "Spot Irrigation"),
    ]
    TASK_STATUS_CHOICES = [
        ("Queued", "Queued"),
        ("In Progress", "In Progress"),
        ("Completed", "Completed"),
        ("Cancelled", "Cancelled"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="robot_tasks")
    robot = models.ForeignKey(RobotUnit, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=120)
    task_type = models.CharField(max_length=30, choices=TASK_TYPE_CHOICES, default="Scouting")
    field_zone = models.CharField(max_length=60, default="Zone A - North Plot")
    scheduled_time = models.CharField(max_length=50, default="Today, 06:30 AM")
    status = models.CharField(max_length=20, choices=TASK_STATUS_CHOICES, default="Queued")
    notes = models.CharField(max_length=200, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} [{self.status}]"


class ProfitEstimate(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="profit_estimates")
    crop = models.CharField(max_length=60, choices=CROP_CHOICES)
    area_acres = models.FloatField(default=1.0)
    yield_per_acre_qtl = models.FloatField(default=20.0)
    market_price_per_qtl = models.FloatField(default=2200.0)
    input_cost = models.FloatField(default=18000.0)
    total_yield_qtl = models.FloatField(default=0.0)
    gross_revenue = models.FloatField(default=0.0)
    net_profit = models.FloatField(default=0.0)
    roi_pct = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.crop} Profit Estimate: ₹{self.net_profit:,.0f}"
