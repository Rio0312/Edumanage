from django.contrib import admin
from .models import Profile
# Register your models here.
from teacher.models import Course
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'role', 'course')
admin.site.register(Profile, ProfileAdmin)