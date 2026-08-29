from django.conf import settings


def application_info(request):
    return {
        "app_name": settings.APP_NAME,
        "app_version": settings.APP_VERSION,
        "app_copyright_holder": settings.APP_COPYRIGHT_HOLDER,
    }
