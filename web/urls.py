from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("cases/", views.case_list, name="case_list"),
    path("cases/<slug:slug>/", views.case_detail, name="case_detail"),
    path("data/", views.data_index, name="data_index"),
    path("data/<str:batch>/<str:category>/", views.data_list, name="data_list"),
    path(
        "data/<str:batch>/<str:category>/<int:idx>/",
        views.data_detail,
        name="data_detail",
    ),
]
