from django.urls import path

from . import views

app_name = "avisos"

urlpatterns = [
    path("", views.lista, name="lista"),
    path("<int:pk>/", views.abrir, name="abrir"),
    path("leer-todos/", views.leer_todos, name="leer_todos"),
]
