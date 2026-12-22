from django.contrib import admin

from .models import (
    CropRecommendation,
    DiseaseDetection,
    FarmProfile,
    FertilizerRecommendation,
    IrrigationRecommendation,
    ProfitEstimate,
    RobotTask,
    RobotUnit,
    SoilAnalysis,
    WeatherQuery,
)


@admin.register(FarmProfile)
class FarmProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "farm_name", "location", "farm_size_acres", "language", "updated_at")
    list_filter = ("language",)
    search_fields = ("user__username", "farm_name", "location")


@admin.register(CropRecommendation)
class CropRecommendationAdmin(admin.ModelAdmin):
    list_display = ("user", "recommended_crop", "confidence", "soil_type", "season", "created_at")
    list_filter = ("recommended_crop", "soil_type", "season")
    search_fields = ("user__username", "recommended_crop")


@admin.register(FertilizerRecommendation)
class FertilizerRecommendationAdmin(admin.ModelAdmin):
    list_display = ("user", "crop", "growth_stage", "primary_fertilizer", "area_acres", "preference", "created_at")
    list_filter = ("crop", "growth_stage", "preference")


@admin.register(DiseaseDetection)
class DiseaseDetectionAdmin(admin.ModelAdmin):
    list_display = ("user", "crop_name", "predicted_disease", "confidence", "severity", "health_score", "created_at")
    list_filter = ("severity", "crop_name")


@admin.register(SoilAnalysis)
class SoilAnalysisAdmin(admin.ModelAdmin):
    list_display = ("user", "plot_name", "soil_type", "ph", "health_score", "health_grade", "created_at")
    list_filter = ("soil_type", "health_grade")


@admin.register(IrrigationRecommendation)
class IrrigationRecommendationAdmin(admin.ModelAdmin):
    list_display = ("user", "crop", "method", "should_irrigate", "water_depth_mm", "duration_minutes", "created_at")
    list_filter = ("crop", "method", "should_irrigate")


@admin.register(WeatherQuery)
class WeatherQueryAdmin(admin.ModelAdmin):
    list_display = ("user", "city", "temperature", "humidity", "condition", "source", "created_at")
    list_filter = ("source",)


@admin.register(RobotUnit)
class RobotUnitAdmin(admin.ModelAdmin):
    list_display = ("name", "model_code", "user", "status", "mode", "battery_pct", "tank_pct", "current_zone")
    list_filter = ("status", "mode")


@admin.register(RobotTask)
class RobotTaskAdmin(admin.ModelAdmin):
    list_display = ("title", "robot", "task_type", "field_zone", "scheduled_time", "status", "created_at")
    list_filter = ("task_type", "status")


@admin.register(ProfitEstimate)
class ProfitEstimateAdmin(admin.ModelAdmin):
    list_display = ("user", "crop", "area_acres", "gross_revenue", "net_profit", "roi_pct", "created_at")
    list_filter = ("crop",)
