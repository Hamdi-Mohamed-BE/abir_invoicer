from django.urls import path

from customers import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("api/clients/search/", views.client_search_api, name="client_search_api"),
    path("client/<int:pk>/", views.client_detail, name="client_detail"),
    path("notifications/<int:pk>/dismiss/", views.dismiss_notification, name="dismiss_notification"),
]
