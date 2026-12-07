from django.conf import settings


def centre(request):
    return {"CENTRE_NAME": settings.CENTRE_NAME}
