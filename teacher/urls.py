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
    path('', views.teacher_dashboard, name='teacher_dashboard'),
    path('profile/', views.teacher_profile, name='teacher_profile'),
    path('courses/', views.course_details, name='course_details'),
    path('attendance/', views.mark_attendance, name='mark_attendance'),
    path('students/', views.teacher_student_list, name='teacher_student_list'),
    path('students/<int:student_id>/edit/', views.student_edit, name='student_edit'),
    path('mark_entry/', views.mark_entry, name='mark_entry'),
    path('attendance_report/', views.attendance_report, name='attendance_report'),
    path('student_performance/', views.student_performance, name='student_performance'),
    path('upload_notes/', views.upload_notes, name='upload_notes'),
    path('manage-notes/', views.manage_notes, name='manage_notes'),
    path('delete-notes/<int:note_id>/', views.delete_notes, name='delete_notes'),
   path(
    'manage-assignments/',
    views.manage_assignments,
    name='manage_assignments'
),

path(
    'delete-assignment/<int:assignment_id>/',
    views.delete_assignment,
    name='delete_assignment'
),
    path('logout/', views.logout_view, name='logout'),
     
]
    