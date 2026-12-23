from django.urls import path
from django.contrib.auth import views as auth_views

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path(
        'login/',
        auth_views.LoginView.as_view(template_name='registration/login.html'),
        name='login',
    ),
    path('register/', views.register, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('reports/', views.reports, name='reports'),
    path('assignment/create/', views.assignment_create, name='assignment_create'),
    path('assignment/<int:pk>/', views.assignment_detail, name='assignment_detail'),
    path('assignment/<int:pk>/edit/', views.assignment_edit, name='assignment_edit'),
    path('assignment/<int:pk>/delete/', views.assignment_delete, name='assignment_delete'),
    path(
        'assignment/<int:assignment_id>/submit/',
        views.submit_assignment,
        name='submit_assignment',
    ),
    path('submission/<int:pk>/', views.submission_detail, name='submission_detail'),
    path('submission/<int:pk>/grade/', views.grade_submission, name='grade_submission'),
]
