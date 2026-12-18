from django.contrib import admin
from .models import Attendance, Mark, Exam
# Register your models here.

admin.site.register(Attendance)
admin.site.register(Exam)
admin.site.register(Mark)