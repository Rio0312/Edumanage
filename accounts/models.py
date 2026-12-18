from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('teacher', 'Teacher'),
    ]
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    course = models.ForeignKey('teacher.Course', on_delete=models.SET_NULL, null=True, blank=True, related_name='students')
    name = models.CharField(max_length=100)
    phone=models.CharField(max_length=15)
    address = models.TextField(blank=True, null=True)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES,default='male')
    photo = models.ImageField(upload_to='profile_photos/', blank=True, null=True)
    role=models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')
    def __str__(self):
        return f"{self.user.username} - {self.role}"