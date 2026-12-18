"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path,include
from . import views
urlpatterns = [ 
    path('dashboard/', views.dashboard, name='student_dashboard'),
    path('my_subjects/', views.my_subjects, name='my_subjects'),
    path('grades/', views.student_grades, name='student_grades'),
    path('attendance/',views.student_attendance,name='student_attendance'),
    path('profile/',views.my_profile,name='my_profile'),
    path('my-analysis/',views.analysis,name='analysis'),
    path('report/',views.report_card,name='report_card'),
    path('notes/', views.student_notes, name='student_notes'),
    path('assignments/', views.student_assignments, name='student_assignments'),
    path('logout/', views.logout_view, name='logout'),
]
    