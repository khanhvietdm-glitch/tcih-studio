from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "tcih-demo-dev-only-not-for-production"
DEBUG = True
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "core",
    "web",
]

MIDDLEWARE = [
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "tcih_demo.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
            ],
        },
    },
]

WSGI_APPLICATION = "tcih_demo.wsgi.application"

DATABASES = {}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Ho_Chi_Minh"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Path to the extracted DATA TOAN tree (instructor_v2 root containing data_1..data_4)
TCIH_DATA_ROOT = Path(
    os.environ.get(
        "TCIH_DATA_ROOT",
        r"C:\Users\pc\OneDrive\Documents\_data_toan_tmp\instructor_v2",
    )
)

# Cap the number of problems we expose per file (browse only, full files can be huge).
TCIH_MAX_PROBLEMS_PER_FILE = int(os.environ.get("TCIH_MAX_PROBLEMS_PER_FILE", "200"))
