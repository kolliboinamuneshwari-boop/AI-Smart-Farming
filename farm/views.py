import csv
import json
import os
import shutil
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.files import File
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import (
    CropRecommendationForm,
    DiseaseDetectionForm,
    FarmProfileForm,
    FertilizerRecommendationForm,
    IrrigationRecommendationForm,
    LoginForm,
    ProfitEstimateForm,
    RegisterForm,
    RobotTaskForm,
    SoilAnalysisForm,
)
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
from .services import (
    MARKET_REF,
    analyze_leaf_image,
    analyze_soil,
    compute_profit_estimate,
    get_weather_data,
    recommend_crops,
    recommend_fertilizer,
    recommend_irrigation,
)
from .translations import LANG_LABELS


def _ensure_user_setup(user: User):
    profile, _ = FarmProfile.objects.get_or_create(user=user)
    if not user.robots.exists():
        RobotUnit.objects.create(
            user=user,
            name="AgriBot-X1",
            model_code="AB-X1-PRO",
            role="Weeding, Spraying & Soil Scan",
            status="Idle",
            mode="Auto",
            battery_pct=91,
            tank_pct=82,
            speed_kmh=0.0,
            current_zone="Zone A - Docking Pad",
            pos_x=14.0,
            pos_y=18.0,
            area_covered_acres=3.6,
            last_command="Ready for mission dispatch",
        )
        RobotUnit.objects.create(
            user=user,
            name="DroneScout-A2",
            model_code="DS-A2-AI",
            role="Multispectral Disease Scouting",
            status="Charging",
            mode="Eco",
            battery_pct=68,
            tank_pct=100,
            speed_kmh=0.0,
            current_zone="Base Pad 2",
            pos_x=82.0,
            pos_y=20.0,
            area_covered_acres=5.2,
            last_command="Fast solar charging",
        )
    return profile


def home_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "farm/home.html")


def set_language_view(request, lang_code):
    if lang_code in LANG_LABELS:
        request.session["farm_lang"] = lang_code
        if request.user.is_authenticated:
            profile, _ = FarmProfile.objects.get_or_create(user=request.user)
            profile.language = lang_code
            profile.save(update_fields=["language"])
        messages.success(request, f"Language switched to {LANG_LABELS[lang_code]}.")
    next_url = request.META.get("HTTP_REFERER") or "home"
    return redirect(next_url)


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data["username"],
                email=form.cleaned_data["email"],
                password=form.cleaned_data["password1"],
                first_name=form.cleaned_data["first_name"],
            )
            profile = _ensure_user_setup(user)
            profile.farm_name = form.cleaned_data.get("farm_name") or "My Smart Farm"
            profile.location = form.cleaned_data.get("location") or "Hyderabad, Telangana"
            profile.language = request.session.get("farm_lang", "en")
            profile.save()
            login(request, user)
            messages.success(request, f"Welcome to AgriSmart AI, {user.first_name or user.username}!")
            return redirect("dashboard")
    else:
        form = RegisterForm()

    return render(request, "registration/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            identifier = form.cleaned_data["identifier"].strip()
            password = form.cleaned_data["password"]
            username = identifier
            if "@" in identifier:
                matched = User.objects.filter(email__iexact=identifier).first()
                if matched:
                    username = matched.username
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                profile = _ensure_user_setup(user)
                request.session["farm_lang"] = profile.language or "en"
                messages.success(request, f"Logged in successfully as {user.first_name or user.username}.")
                next_url = request.GET.get("next") or "dashboard"
                return redirect(next_url)
            messages.error(request, "Invalid username/email or password.")
    else:
        form = LoginForm()

    return render(request, "registration/login.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out safely.")
    return redirect("login")


@login_required
def dashboard_view(request):
    profile = _ensure_user_setup(request.user)
    crop_recs = request.user.crop_recommendations.all()
    fert_recs = request.user.fertilizer_recommendations.all()
    disease_scans = request.user.disease_detections.all()
    soil_records = request.user.soil_analyses.all()
    irrigations = request.user.irrigation_recommendations.all()
    robots = request.user.robots.all()
    active_robots = robots.filter(status="Active").count()

    latest_soil = soil_records.first()
    latest_crop = crop_recs.first()
    latest_disease = disease_scans.first()
    primary_robot = robots.first()

    # Weather widget uses user's farm location city part
    city_name = (profile.location or "Hyderabad").split(",")[0].strip() or "Hyderabad"
    weather = get_weather_data(city_name)

    # Chart.js data
    soil_labels = ["pH", "N", "P", "K", "Org. C", "Moisture", "Salinity"]
    if latest_soil and latest_soil.status_breakdown:
        bd = latest_soil.status_breakdown
        soil_scores = [
            bd.get("pH", {}).get("score", 70),
            bd.get("Nitrogen", {}).get("score", 70),
            bd.get("Phosphorus", {}).get("score", 70),
            bd.get("Potassium", {}).get("score", 70),
            bd.get("Organic Carbon", {}).get("score", 70),
            bd.get("Moisture", {}).get("score", 70),
            bd.get("Salinity (EC)", {}).get("score", 85),
        ]
    else:
        soil_scores = [78, 72, 66, 75, 68, 70, 90]

    forecast_days = [d["day"] for d in weather["daily"]]
    forecast_max = [d["max"] for d in weather["daily"]]
    forecast_min = [d["min"] for d in weather["daily"]]

    # Unified recent activity list
    activities = []
    for item in crop_recs[:3]:
        activities.append({
            "icon": "bi-flower1",
            "color": "success",
            "title": f"Crop Recommendation: {item.recommended_crop} ({item.confidence:.0f}%)",
            "meta": f"{item.soil_type} soil • {item.season}",
            "time": item.created_at,
            "url": "crop_recommendation",
        })
    for item in disease_scans[:3]:
        activities.append({
            "icon": "bi-bug",
            "color": "danger" if item.severity in ("High", "Moderate") else "success",
            "title": f"Disease Scan: {item.predicted_disease}",
            "meta": f"{item.crop_name} • Severity: {item.severity}",
            "time": item.created_at,
            "url": "disease_detection",
        })
    for item in soil_records[:2]:
        activities.append({
            "icon": "bi-layers",
            "color": "primary",
            "title": f"Soil Test: {item.plot_name} ({item.health_score:.0f}/100)",
            "meta": f"Grade: {item.health_grade} • pH {item.ph}",
            "time": item.created_at,
            "url": "soil_analysis",
        })
    for item in fert_recs[:2]:
        activities.append({
            "icon": "bi-droplet-half",
            "color": "warning",
            "title": f"Fertilizer Plan: {item.crop}",
            "meta": f"{item.primary_fertilizer}",
            "time": item.created_at,
            "url": "fertilizer_recommendation",
        })
    for item in irrigations[:2]:
        activities.append({
            "icon": "bi-moisture",
            "color": "info",
            "title": f"Irrigation: {item.crop} ({item.method})",
            "meta": f"{'Irrigate ' + str(item.water_depth_mm) + ' mm' if item.should_irrigate else 'Hold watering'}",
            "time": item.created_at,
            "url": "irrigation_recommendation",
        })
    activities.sort(key=lambda x: x["time"], reverse=True)

    context = {
        "crop_count": crop_recs.count(),
        "fert_count": fert_recs.count(),
        "disease_count": disease_scans.count(),
        "soil_count": soil_records.count(),
        "latest_soil": latest_soil,
        "latest_crop": latest_crop,
        "latest_disease": latest_disease,
        "primary_robot": primary_robot,
        "robots": robots,
        "active_robots": active_robots,
        "weather": weather,
        "activities": activities[:8],
        "soil_labels_json": json.dumps(soil_labels),
        "soil_scores_json": json.dumps(soil_scores),
        "forecast_days_json": json.dumps(forecast_days),
        "forecast_max_json": json.dumps(forecast_max),
        "forecast_min_json": json.dumps(forecast_min),
        "now": datetime.now(),
    }
    return render(request, "farm/dashboard.html", context)


@login_required
def crop_recommendation_view(request):
    result = None
    if request.method == "POST":
        form = CropRecommendationForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            rec = recommend_crops(
                nitrogen=cd["nitrogen"],
                phosphorus=cd["phosphorus"],
                potassium=cd["potassium"],
                temperature=cd["temperature"],
                humidity=cd["humidity"],
                ph=cd["ph"],
                rainfall=cd["rainfall"],
                soil_type=cd["soil_type"],
                season=cd["season"],
            )
            obj = form.save(commit=False)
            obj.user = request.user
            obj.recommended_crop = rec["recommended_crop"]
            obj.confidence = rec["confidence"]
            obj.top_matches = rec["top_matches"]
            obj.advisory = rec["advisory"]
            obj.save()
            result = obj
            messages.success(request, f"Top recommended crop: {obj.recommended_crop} ({obj.confidence:.1f}% match).")
    else:
        form = CropRecommendationForm(
            initial={
                "nitrogen": 85,
                "phosphorus": 45,
                "potassium": 42,
                "temperature": 26.5,
                "humidity": 76,
                "ph": 6.5,
                "rainfall": 195,
                "soil_type": "Loamy",
                "season": "Kharif",
            }
        )

    history = request.user.crop_recommendations.all()[:10]
    return render(request, "farm/crop_recommendation.html", {"form": form, "result": result, "history": history})


@login_required
def fertilizer_recommendation_view(request):
    result = None
    chart_data_json = None
    if request.method == "POST":
        form = FertilizerRecommendationForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            rec = recommend_fertilizer(
                crop=cd["crop"],
                growth_stage=cd["growth_stage"],
                soil_type=cd["soil_type"],
                nitrogen=cd["nitrogen"],
                phosphorus=cd["phosphorus"],
                potassium=cd["potassium"],
                ph=cd["ph"],
                area_acres=cd["area_acres"],
                preference=cd["preference"],
            )
            obj = form.save(commit=False)
            obj.user = request.user
            obj.primary_fertilizer = rec["primary_fertilizer"]
            obj.dosage_summary = rec["dosage_summary"]
            obj.deficits = rec["deficits"]
            obj.plan_items = rec["plan_items"]
            obj.save()
            result = obj
            messages.success(request, f"Fertilizer plan generated for {obj.crop} ({obj.growth_stage}).")
    else:
        form = FertilizerRecommendationForm(
            initial={
                "crop": "Rice",
                "growth_stage": "Vegetative",
                "soil_type": "Loamy",
                "nitrogen": 52,
                "phosphorus": 28,
                "potassium": 36,
                "ph": 6.4,
                "area_acres": 2.0,
                "preference": "Balanced",
            }
        )

    if result and result.deficits:
        chart_data_json = json.dumps(
            {
                "current": [
                    result.deficits["current"]["N"],
                    result.deficits["current"]["P"],
                    result.deficits["current"]["K"],
                ],
                "target": [
                    result.deficits["target"]["N"],
                    result.deficits["target"]["P"],
                    result.deficits["target"]["K"],
                ],
            }
        )

    history = request.user.fertilizer_recommendations.all()[:10]
    return render(
        request,
        "farm/fertilizer.html",
        {"form": form, "result": result, "history": history, "chart_data_json": chart_data_json},
    )


@login_required
def disease_detection_view(request):
    result = None
    if request.method == "POST":
        form = DiseaseDetectionForm(request.POST, request.FILES)
        use_sample = request.POST.get("use_sample") == "true"
        if form.is_valid():
            uploaded = form.cleaned_data.get("image")
            if not uploaded and not use_sample:
                messages.error(request, "Please upload a leaf photo or click 'Use Sample Tomato Blight Photo'.")
            else:
                obj = form.save(commit=False)
                obj.user = request.user
                if use_sample and not uploaded:
                    sample_src = Path(settings.BASE_DIR) / "static" / "images" / "tomato-blight.jpg"
                    if sample_src.exists():
                        with open(sample_src, "rb") as sf:
                            obj.image.save("sample_tomato_blight.jpg", File(sf), save=False)
                        obj.crop_name = obj.crop_name or "Tomato"
                        if not obj.symptoms_note:
                            obj.symptoms_note = "Dark brown necrotic spots and yellow edges on leaf"
                    else:
                        messages.error(request, "Sample image not found.")
                        return redirect("disease_detection")
                # Set placeholders before saving file to disk
                obj.predicted_disease = "Analyzing..."
                obj.treatment = ""
                obj.prevention = ""
                obj.save()

                analysis = analyze_leaf_image(obj.image.path, obj.crop_name, obj.symptoms_note)
                obj.predicted_disease = analysis["predicted_disease"]
                obj.confidence = analysis["confidence"]
                obj.severity = analysis["severity"]
                obj.health_score = analysis["health_score"]
                obj.affected_area_pct = analysis["affected_area_pct"]
                obj.analysis_metrics = analysis["analysis_metrics"]
                obj.treatment = analysis["treatment"]
                obj.organic_remedy = analysis["organic_remedy"]
                obj.prevention = analysis["prevention"]
                obj.save()
                result = obj
                messages.success(request, f"Scan complete: {obj.predicted_disease} ({obj.confidence:.1f}% confidence).")
    else:
        form = DiseaseDetectionForm(initial={"crop_name": "Tomato"})

    history = request.user.disease_detections.all()[:8]
    return render(request, "farm/disease_detection.html", {"form": form, "result": result, "history": history})


@login_required
def weather_view(request):
    profile = _ensure_user_setup(request.user)
    default_city = (profile.location or "Hyderabad").split(",")[0].strip() or "Hyderabad"
    city = request.GET.get("city", "").strip() or default_city
    weather = get_weather_data(city)

    if request.GET.get("city"):
        WeatherQuery.objects.create(
            user=request.user,
            city=weather["city"],
            temperature=weather["temperature"],
            humidity=weather["humidity"],
            wind_speed=weather["wind_speed"],
            condition=weather["condition"],
            source=weather["source"],
        )

    recent_cities = []
    seen = set()
    for q in request.user.weather_queries.all()[:15]:
        key = q.city.lower()
        if key not in seen:
            seen.add(key)
            recent_cities.append(q.city)
        if len(recent_cities) >= 6:
            break

    context = {
        "weather": weather,
        "city_query": city,
        "recent_cities": recent_cities,
        "quick_cities": ["Hyderabad", "Vijayawada", "Guntur", "Warangal", "Bengaluru", "Pune", "Delhi"],
        "days_json": json.dumps([d["day"] for d in weather["daily"]]),
        "max_json": json.dumps([d["max"] for d in weather["daily"]]),
        "min_json": json.dumps([d["min"] for d in weather["daily"]]),
        "rain_prob_json": json.dumps([d["rain_prob"] for d in weather["daily"]]),
    }
    return render(request, "farm/weather.html", context)


@login_required
def soil_analysis_view(request):
    result = None
    chart_json = None
    if request.method == "POST":
        form = SoilAnalysisForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            res = analyze_soil(**cd)
            obj = form.save(commit=False)
            obj.user = request.user
            obj.health_score = res["health_score"]
            obj.health_grade = res["health_grade"]
            obj.status_breakdown = res["status_breakdown"]
            obj.recommendations = res["recommendations"]
            obj.save()
            result = obj
            messages.success(request, f"Soil health score for {obj.plot_name}: {obj.health_score:.0f}/100 ({obj.health_grade}).")
    else:
        form = SoilAnalysisForm(
            initial={
                "plot_name": "North Paddy Field",
                "soil_type": "Loamy",
                "ph": 6.6,
                "nitrogen": 74,
                "phosphorus": 42,
                "potassium": 62,
                "organic_carbon": 0.95,
                "moisture": 48,
                "ec_salinity": 0.6,
            }
        )

    if result and result.status_breakdown:
        labels = list(result.status_breakdown.keys())
        scores = [result.status_breakdown[k]["score"] for k in labels]
        chart_json = json.dumps({"labels": labels, "scores": scores})

    history = request.user.soil_analyses.all()[:10]
    return render(request, "farm/soil_analysis.html", {"form": form, "result": result, "history": history, "chart_json": chart_json})


@login_required
def irrigation_recommendation_view(request):
    result = None
    if request.method == "POST":
        form = IrrigationRecommendationForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            rec = recommend_irrigation(**cd)
            obj = form.save(commit=False)
            obj.user = request.user
            obj.should_irrigate = rec["should_irrigate"]
            obj.water_depth_mm = rec["water_depth_mm"]
            obj.water_liters = rec["water_liters"]
            obj.duration_minutes = rec["duration_minutes"]
            obj.next_interval_days = rec["next_interval_days"]
            obj.optimal_window = rec["optimal_window"]
            obj.water_saving_pct = rec["water_saving_pct"]
            obj.advice = rec["advice"]
            obj.save()
            result = obj
            messages.success(request, f"Irrigation schedule ready for {obj.crop} ({obj.method}).")
    else:
        form = IrrigationRecommendationForm(
            initial={
                "crop": "Tomato",
                "growth_stage": "Flowering",
                "soil_type": "Loamy",
                "current_moisture": 32,
                "temperature": 31.0,
                "humidity": 54,
                "expected_rain": 0,
                "area_acres": 2.0,
                "method": "Drip",
            }
        )

    history = request.user.irrigation_recommendations.all()[:10]
    return render(request, "farm/irrigation.html", {"form": form, "result": result, "history": history})


@login_required
def robot_control_view(request):
    _ensure_user_setup(request.user)
    if request.method == "POST":
        form = RobotTaskForm(request.POST, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.user
            task.status = "Queued"
            task.save()
            messages.success(request, f"Mission '{task.title}' assigned to {task.robot.name}.")
            return redirect("robot_control")
    else:
        form = RobotTaskForm(user=request.user)

    robots = list(request.user.robots.all())
    tasks = request.user.robot_tasks.select_related("robot").all()[:15]
    robots_json = json.dumps(
        [
            {
                "id": r.id,
                "name": r.name,
                "model_code": r.model_code,
                "status": r.status,
                "mode": r.mode,
                "battery_pct": r.battery_pct,
                "tank_pct": r.tank_pct,
                "speed_kmh": r.speed_kmh,
                "pos_x": r.pos_x,
                "pos_y": r.pos_y,
                "current_zone": r.current_zone,
            }
            for r in robots
        ]
    )
    return render(
        request,
        "farm/robot.html",
        {"robots": robots, "tasks": tasks, "form": form, "robots_json": robots_json},
    )


@login_required
@require_POST
def robot_command_view(request, robot_id):
    robot = get_object_or_404(RobotUnit, id=robot_id, user=request.user)
    action = request.POST.get("action", "")
    mode = request.POST.get("mode")

    if action == "start":
        if robot.battery_pct < 12:
            return JsonResponse({"ok": False, "error": "Battery too low! Charge the robot first."}, status=400)
        robot.status = "Active"
        robot.speed_kmh = 4.2 if robot.mode == "Auto" else (2.8 if robot.mode == "Eco" else 3.5)
        robot.current_zone = "Zone B - Active Crop Rows"
        robot.battery_pct = max(8, robot.battery_pct - 2)
        robot.pos_x = min(86.0, max(16.0, (robot.pos_x + 17) % 78 + 12))
        robot.pos_y = min(84.0, max(18.0, (robot.pos_y + 13) % 68 + 14))
        robot.area_covered_acres = round(robot.area_covered_acres + 0.2, 1)
        robot.last_command = f"Mission started ({robot.mode} mode)"
    elif action == "pause":
        robot.status = "Paused"
        robot.speed_kmh = 0.0
        robot.last_command = "Paused by operator"
    elif action == "dock":
        robot.status = "Returning"
        robot.speed_kmh = 3.0
        robot.pos_x = 14.0
        robot.pos_y = 18.0
        robot.current_zone = "Returning to Docking Pad"
        robot.last_command = "Auto-return to charging dock"
    elif action == "charge":
        robot.status = "Charging"
        robot.speed_kmh = 0.0
        robot.battery_pct = min(100, robot.battery_pct + 20)
        robot.pos_x = 14.0
        robot.pos_y = 18.0
        robot.current_zone = "Docking Station"
        robot.last_command = "Solar charging boosted (+20%)"
    elif action == "refill":
        robot.tank_pct = 100
        robot.last_command = "Spray/water tank refilled to 100%"
    elif action == "stop":
        robot.status = "Emergency Stop"
        robot.speed_kmh = 0.0
        robot.last_command = "EMERGENCY STOP TRIGGERED"
    elif action == "reset":
        robot.status = "Idle"
        robot.speed_kmh = 0.0
        robot.last_command = "Safety reset complete — Ready"
    elif action == "mode" and mode in ("Auto", "Eco", "Manual"):
        robot.mode = mode
        if robot.status == "Active":
            robot.speed_kmh = 4.2 if mode == "Auto" else (2.8 if mode == "Eco" else 3.5)
        robot.last_command = f"Mode switched to {mode}"
    else:
        return JsonResponse({"ok": False, "error": "Unknown command."}, status=400)

    robot.save()
    return JsonResponse(
        {
            "ok": True,
            "robot": {
                "id": robot.id,
                "name": robot.name,
                "status": robot.status,
                "mode": robot.mode,
                "battery_pct": robot.battery_pct,
                "tank_pct": robot.tank_pct,
                "speed_kmh": robot.speed_kmh,
                "current_zone": robot.current_zone,
                "pos_x": robot.pos_x,
                "pos_y": robot.pos_y,
                "area_covered_acres": robot.area_covered_acres,
                "last_command": robot.last_command,
            },
        }
    )


@login_required
@require_POST
def robot_task_action_view(request, task_id, action):
    task = get_object_or_404(RobotTask, id=task_id, user=request.user)
    if action == "start":
        task.status = "In Progress"
        task.robot.status = "Active"
        task.robot.current_zone = task.field_zone
        task.robot.speed_kmh = 4.0
        task.robot.last_command = f"Executing: {task.title}"
        task.robot.save()
        task.save()
        messages.success(request, f"Task '{task.title}' is now In Progress.")
    elif action == "complete":
        task.status = "Completed"
        task.save()
        messages.success(request, f"Task '{task.title}' marked Completed.")
    elif action == "delete":
        title = task.title
        task.delete()
        messages.info(request, f"Task '{title}' deleted.")
    return redirect("robot_control")


@login_required
def profit_estimator_view(request):
    result = None
    if request.method == "POST":
        form = ProfitEstimateForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            calc = compute_profit_estimate(
                area_acres=cd["area_acres"],
                yield_per_acre_qtl=cd["yield_per_acre_qtl"],
                market_price_per_qtl=cd["market_price_per_qtl"],
                input_cost=cd["input_cost"],
            )
            obj = form.save(commit=False)
            obj.user = request.user
            obj.total_yield_qtl = calc["total_yield_qtl"]
            obj.gross_revenue = calc["gross_revenue"]
            obj.net_profit = calc["net_profit"]
            obj.roi_pct = calc["roi_pct"]
            obj.save()
            result = obj
            messages.success(request, f"Profit estimate saved for {obj.crop}.")
    else:
        form = ProfitEstimateForm(
            initial={
                "crop": "Rice",
                "area_acres": 3.0,
                "yield_per_acre_qtl": 26,
                "market_price_per_qtl": 2320,
                "input_cost": 66000,
            }
        )

    history = request.user.profit_estimates.all()[:10]
    ref_json = json.dumps(
        {crop: {"yield": y, "price": p, "cost_per_acre": c} for crop, (y, p, c) in MARKET_REF.items()}
    )
    return render(
        request,
        "farm/estimator.html",
        {"form": form, "result": result, "history": history, "market_ref_json": ref_json},
    )


@login_required
def history_view(request):
    context = {
        "crop_history": request.user.crop_recommendations.all()[:20],
        "fert_history": request.user.fertilizer_recommendations.all()[:20],
        "disease_history": request.user.disease_detections.all()[:20],
        "soil_history": request.user.soil_analyses.all()[:20],
        "irrigation_history": request.user.irrigation_recommendations.all()[:20],
        "profit_history": request.user.profit_estimates.all()[:20],
    }
    return render(request, "farm/history.html", context)


@login_required
def export_csv_view(request, module):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="agrismart_{module}_report.csv"'
    writer = csv.writer(response)

    if module == "crops":
        writer.writerow(["Date", "Crop", "Confidence %", "Soil", "Season", "N", "P", "K", "Temp C", "Humidity %", "pH", "Rainfall mm"])
        for r in request.user.crop_recommendations.all():
            writer.writerow([r.created_at.strftime("%Y-%m-%d %H:%M"), r.recommended_crop, r.confidence, r.soil_type, r.season, r.nitrogen, r.phosphorus, r.potassium, r.temperature, r.humidity, r.ph, r.rainfall])
    elif module == "fertilizer":
        writer.writerow(["Date", "Crop", "Stage", "Area Acres", "Preference", "Primary Recommendation", "N", "P", "K", "pH"])
        for r in request.user.fertilizer_recommendations.all():
            writer.writerow([r.created_at.strftime("%Y-%m-%d %H:%M"), r.crop, r.growth_stage, r.area_acres, r.preference, r.primary_fertilizer, r.nitrogen, r.phosphorus, r.potassium, r.ph])
    elif module == "soil":
        writer.writerow(["Date", "Plot", "Soil Type", "Score", "Grade", "pH", "N", "P", "K", "Organic C %", "Moisture %", "EC"])
        for r in request.user.soil_analyses.all():
            writer.writerow([r.created_at.strftime("%Y-%m-%d %H:%M"), r.plot_name, r.soil_type, r.health_score, r.health_grade, r.ph, r.nitrogen, r.phosphorus, r.potassium, r.organic_carbon, r.moisture, r.ec_salinity])
    elif module == "disease":
        writer.writerow(["Date", "Crop", "Diagnosis", "Confidence %", "Severity", "Health Score", "Affected Area %"])
        for r in request.user.disease_detections.all():
            writer.writerow([r.created_at.strftime("%Y-%m-%d %H:%M"), r.crop_name, r.predicted_disease, r.confidence, r.severity, r.health_score, r.affected_area_pct])
    elif module == "irrigation":
        writer.writerow(["Date", "Crop", "Method", "Irrigate?", "Depth mm", "Liters", "Duration min", "Interval days"])
        for r in request.user.irrigation_recommendations.all():
            writer.writerow([r.created_at.strftime("%Y-%m-%d %H:%M"), r.crop, r.method, "Yes" if r.should_irrigate else "No", r.water_depth_mm, r.water_liters, r.duration_minutes, r.next_interval_days])
    else:
        return HttpResponse("Unknown export module", status=404)

    return response


@login_required
@require_POST
def delete_record_view(request, module, pk):
    model_map = {
        "crop": (CropRecommendation, "crop_recommendation"),
        "fertilizer": (FertilizerRecommendation, "fertilizer_recommendation"),
        "disease": (DiseaseDetection, "disease_detection"),
        "soil": (SoilAnalysis, "soil_analysis"),
        "irrigation": (IrrigationRecommendation, "irrigation_recommendation"),
        "profit": (ProfitEstimate, "profit_estimator"),
    }
    if module not in model_map:
        return redirect("history")
    model_cls, fallback_url = model_map[module]
    obj = get_object_or_404(model_cls, pk=pk, user=request.user)
    obj.delete()
    messages.info(request, "Record removed successfully.")
    return redirect(request.META.get("HTTP_REFERER") or fallback_url)


@login_required
def profile_view(request):
    profile = _ensure_user_setup(request.user)
    if request.method == "POST":
        form = FarmProfileForm(request.POST, instance=profile)
        if form.is_valid():
            prof = form.save()
            request.user.first_name = form.cleaned_data.get("first_name", request.user.first_name)
            email = form.cleaned_data.get("email")
            if email:
                request.user.email = email
            request.user.save()
            request.session["farm_lang"] = prof.language
            messages.success(request, "Farm profile updated successfully.")
            return redirect("profile")
    else:
        form = FarmProfileForm(
            instance=profile,
            initial={"first_name": request.user.first_name, "email": request.user.email},
        )
    return render(request, "farm/profile.html", {"form": form})
