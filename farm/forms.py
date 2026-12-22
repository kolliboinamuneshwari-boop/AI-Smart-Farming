from django import forms
from django.contrib.auth.models import User

from .models import (
    CROP_CHOICES,
    CropRecommendation,
    DiseaseDetection,
    FarmProfile,
    FertilizerRecommendation,
    GROWTH_STAGE_CHOICES,
    IrrigationRecommendation,
    ProfitEstimate,
    RobotTask,
    SOIL_TYPE_CHOICES,
    SoilAnalysis,
)


class BootstrapFormMixin:
    def _apply_bootstrap(self):
        for field in self.fields.values():
            widget = field.widget
            existing = widget.attrs.get("class", "")
            if isinstance(widget, forms.Select):
                widget.attrs["class"] = f"{existing} form-select".strip()
            elif isinstance(widget, forms.CheckboxInput):
                widget.attrs["class"] = f"{existing} form-check-input".strip()
            else:
                widget.attrs["class"] = f"{existing} form-control".strip()


class RegisterForm(BootstrapFormMixin, forms.Form):
    first_name = forms.CharField(max_length=50, label="Full Name")
    username = forms.CharField(max_length=40, label="Username")
    email = forms.EmailField(label="Email Address")
    farm_name = forms.CharField(max_length=120, required=False, initial="My Smart Farm", label="Farm Name")
    location = forms.CharField(max_length=120, required=False, initial="Hyderabad, Telangana", label="Farm Location")
    password1 = forms.CharField(widget=forms.PasswordInput, label="Password", min_length=6)
    password2 = forms.CharField(widget=forms.PasswordInput, label="Confirm Password")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
        self.fields["first_name"].widget.attrs["placeholder"] = "e.g., Ramesh Reddy"
        self.fields["username"].widget.attrs["placeholder"] = "e.g., ramesh_farm"
        self.fields["email"].widget.attrs["placeholder"] = "farmer@example.com"
        self.fields["farm_name"].widget.attrs["placeholder"] = "e.g., Sunrise Organic Farm"
        self.fields["location"].widget.attrs["placeholder"] = "City, State"
        self.fields["password1"].widget.attrs["placeholder"] = "Min 6 characters"
        self.fields["password2"].widget.attrs["placeholder"] = "Re-enter password"

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("This username is already taken.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password1")
        p2 = cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Passwords do not match.")
        return cleaned


class LoginForm(BootstrapFormMixin, forms.Form):
    identifier = forms.CharField(label="Username or Email")
    password = forms.CharField(widget=forms.PasswordInput, label="Password")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
        self.fields["identifier"].widget.attrs["placeholder"] = "Username or email"
        self.fields["password"].widget.attrs["placeholder"] = "Enter password"


class FarmProfileForm(BootstrapFormMixin, forms.ModelForm):
    first_name = forms.CharField(max_length=50, required=False, label="Full Name")
    email = forms.EmailField(required=False, label="Email Address")

    class Meta:
        model = FarmProfile
        fields = ["farm_name", "location", "farm_size_acres", "phone", "language"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class CropRecommendationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CropRecommendation
        fields = [
            "nitrogen",
            "phosphorus",
            "potassium",
            "temperature",
            "humidity",
            "ph",
            "rainfall",
            "soil_type",
            "season",
        ]
        labels = {
            "nitrogen": "Nitrogen (N) mg/kg",
            "phosphorus": "Phosphorus (P) mg/kg",
            "potassium": "Potassium (K) mg/kg",
            "temperature": "Temperature (°C)",
            "humidity": "Humidity (%)",
            "ph": "Soil pH (3.5 - 9.5)",
            "rainfall": "Annual/Seasonal Rainfall (mm)",
            "soil_type": "Soil Type",
            "season": "Cropping Season",
        }
        widgets = {
            "nitrogen": forms.NumberInput(attrs={"step": "0.1", "min": "0", "max": "300", "placeholder": "e.g., 90"}),
            "phosphorus": forms.NumberInput(attrs={"step": "0.1", "min": "0", "max": "200", "placeholder": "e.g., 42"}),
            "potassium": forms.NumberInput(attrs={"step": "0.1", "min": "0", "max": "300", "placeholder": "e.g., 43"}),
            "temperature": forms.NumberInput(attrs={"step": "0.1", "min": "0", "max": "55", "placeholder": "e.g., 26.5"}),
            "humidity": forms.NumberInput(attrs={"step": "0.1", "min": "0", "max": "100", "placeholder": "e.g., 78"}),
            "ph": forms.NumberInput(attrs={"step": "0.1", "min": "3.0", "max": "10.0", "placeholder": "e.g., 6.5"}),
            "rainfall": forms.NumberInput(attrs={"step": "1", "min": "0", "max": "4000", "placeholder": "e.g., 190"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class FertilizerRecommendationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = FertilizerRecommendation
        fields = [
            "crop",
            "growth_stage",
            "soil_type",
            "nitrogen",
            "phosphorus",
            "potassium",
            "ph",
            "area_acres",
            "preference",
        ]
        labels = {
            "nitrogen": "Current Nitrogen (N) mg/kg",
            "phosphorus": "Current Phosphorus (P) mg/kg",
            "potassium": "Current Potassium (K) mg/kg",
            "ph": "Soil pH",
            "area_acres": "Field Area (acres)",
        }
        widgets = {
            "nitrogen": forms.NumberInput(attrs={"step": "1", "min": "0", "max": "300"}),
            "phosphorus": forms.NumberInput(attrs={"step": "1", "min": "0", "max": "200"}),
            "potassium": forms.NumberInput(attrs={"step": "1", "min": "0", "max": "300"}),
            "ph": forms.NumberInput(attrs={"step": "0.1", "min": "3.0", "max": "10.0"}),
            "area_acres": forms.NumberInput(attrs={"step": "0.1", "min": "0.1", "max": "1000"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class DiseaseDetectionForm(BootstrapFormMixin, forms.ModelForm):
    crop_name = forms.ChoiceField(choices=CROP_CHOICES, label="Crop Name")
    use_sample = forms.BooleanField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = DiseaseDetection
        fields = ["crop_name", "image", "symptoms_note"]
        labels = {
            "image": "Upload Leaf Photo (JPG/PNG)",
            "symptoms_note": "Observed Symptoms (Optional)",
        }
        widgets = {
            "image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "symptoms_note": forms.TextInput(attrs={"placeholder": "e.g., yellow halo, brown spots, curling edges"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["image"].required = False
        self._apply_bootstrap()


class SoilAnalysisForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = SoilAnalysis
        fields = [
            "plot_name",
            "soil_type",
            "ph",
            "nitrogen",
            "phosphorus",
            "potassium",
            "organic_carbon",
            "moisture",
            "ec_salinity",
        ]
        labels = {
            "plot_name": "Field / Plot Name",
            "ph": "Soil pH",
            "nitrogen": "Nitrogen (N) mg/kg",
            "phosphorus": "Phosphorus (P) mg/kg",
            "potassium": "Potassium (K) mg/kg",
            "organic_carbon": "Organic Carbon (%)",
            "moisture": "Soil Moisture (%)",
            "ec_salinity": "EC / Salinity (dS/m)",
        }
        widgets = {
            "plot_name": forms.TextInput(attrs={"placeholder": "e.g., East Paddy Plot"}),
            "ph": forms.NumberInput(attrs={"step": "0.1", "min": "3.0", "max": "10.0"}),
            "nitrogen": forms.NumberInput(attrs={"step": "1", "min": "0", "max": "400"}),
            "phosphorus": forms.NumberInput(attrs={"step": "1", "min": "0", "max": "250"}),
            "potassium": forms.NumberInput(attrs={"step": "1", "min": "0", "max": "400"}),
            "organic_carbon": forms.NumberInput(attrs={"step": "0.05", "min": "0", "max": "10"}),
            "moisture": forms.NumberInput(attrs={"step": "1", "min": "0", "max": "100"}),
            "ec_salinity": forms.NumberInput(attrs={"step": "0.1", "min": "0", "max": "20"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class IrrigationRecommendationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = IrrigationRecommendation
        fields = [
            "crop",
            "growth_stage",
            "soil_type",
            "current_moisture",
            "temperature",
            "humidity",
            "expected_rain",
            "area_acres",
            "method",
        ]
        labels = {
            "current_moisture": "Current Soil Moisture (%)",
            "temperature": "Air Temperature (°C)",
            "humidity": "Relative Humidity (%)",
            "expected_rain": "Expected Rain (Next 48h, mm)",
            "area_acres": "Field Area (acres)",
            "method": "Irrigation Method",
        }
        widgets = {
            "current_moisture": forms.NumberInput(attrs={"step": "1", "min": "0", "max": "100"}),
            "temperature": forms.NumberInput(attrs={"step": "0.5", "min": "0", "max": "55"}),
            "humidity": forms.NumberInput(attrs={"step": "1", "min": "0", "max": "100"}),
            "expected_rain": forms.NumberInput(attrs={"step": "0.5", "min": "0", "max": "300"}),
            "area_acres": forms.NumberInput(attrs={"step": "0.1", "min": "0.1", "max": "1000"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class RobotTaskForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = RobotTask
        fields = ["robot", "title", "task_type", "field_zone", "scheduled_time", "notes"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g., Morning Leaf Scan - Block B"}),
            "field_zone": forms.TextInput(attrs={"placeholder": "e.g., Zone B - Tomato Rows"}),
            "scheduled_time": forms.TextInput(attrs={"placeholder": "e.g., Tomorrow, 06:00 AM"}),
            "notes": forms.TextInput(attrs={"placeholder": "Optional mission instructions"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["robot"].queryset = user.robots.all()
        self._apply_bootstrap()


class ProfitEstimateForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ProfitEstimate
        fields = ["crop", "area_acres", "yield_per_acre_qtl", "market_price_per_qtl", "input_cost"]
        labels = {
            "area_acres": "Field Area (acres)",
            "yield_per_acre_qtl": "Expected Yield (quintals/acre)",
            "market_price_per_qtl": "Market Price (₹/quintal)",
            "input_cost": "Total Input Cost (₹)",
        }
        widgets = {
            "area_acres": forms.NumberInput(attrs={"step": "0.1", "min": "0.1"}),
            "yield_per_acre_qtl": forms.NumberInput(attrs={"step": "0.5", "min": "0.5"}),
            "market_price_per_qtl": forms.NumberInput(attrs={"step": "50", "min": "100"}),
            "input_cost": forms.NumberInput(attrs={"step": "500", "min": "0"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
