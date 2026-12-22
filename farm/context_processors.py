from .models import FarmProfile
from .translations import LANG_LABELS, get_lang_dict


def farm_context(request):
    lang = request.session.get("farm_lang")
    profile = None
    if request.user.is_authenticated:
        profile, _ = FarmProfile.objects.get_or_create(user=request.user)
        if not lang:
            lang = profile.language or "en"
            request.session["farm_lang"] = lang
    if lang not in LANG_LABELS:
        lang = "en"

    return {
        "t": get_lang_dict(lang),
        "current_lang": lang,
        "current_lang_label": LANG_LABELS[lang],
        "lang_options": LANG_LABELS,
        "user_profile": profile,
    }
