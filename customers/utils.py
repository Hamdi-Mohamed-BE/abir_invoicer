"""Small helpers wired from Django settings (e.g., Unfold)."""

from django.conf import settings


def environment_callback(request):
    badge = getattr(settings, "INVOICER_ENV_BADGE", None)
    if badge:
        label, color = badge
        return [label, color]

    env = "Debug" if settings.DEBUG else "Prod"

    return [env, "#0d9488"]
