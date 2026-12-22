from django.urls import path

from . import views

urlpatterns = [
    path("", views.home_view, name="home"),
    path("set-language/<str:lang_code>/", views.set_language_view, name="set_language"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("crops/", views.crop_recommendation_view, name="crop_recommendation"),
    path("fertilizer/", views.fertilizer_recommendation_view, name="fertilizer_recommendation"),
    path("disease/", views.disease_detection_view, name="disease_detection"),
    path("weather/", views.weather_view, name="weather"),
    path("soil/", views.soil_analysis_view, name="soil_analysis"),
    path("irrigation/", views.irrigation_recommendation_view, name="irrigation_recommendation"),
    path("robot/", views.robot_control_view, name="robot_control"),
    path("robot/<int:robot_id>/command/", views.robot_command_view, name="robot_command"),
    path("robot/task/<int:task_id>/<str:action>/", views.robot_task_action_view, name="robot_task_action"),
    path("estimator/", views.profit_estimator_view, name="profit_estimator"),
    path("history/", views.history_view, name="history"),
    path("export/<str:module>/", views.export_csv_view, name="export_csv"),
    path("delete/<str:module>/<int:pk>/", views.delete_record_view, name="delete_record"),
    path("profile/", views.profile_view, name="profile"),
]
