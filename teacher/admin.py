from django.contrib import admin
from .models import Course, Subject
# Register your models here.
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'academic_year')
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'course', 'semester', 'teacher')
admin.site.register(Course, CourseAdmin)
admin.site.register(Subject, SubjectAdmin)