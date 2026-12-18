from django.db import models

# Create your models here.
class Attendance(models.Model):
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
    ]
    student = models.ForeignKey('accounts.Profile', on_delete=models.CASCADE,limit_choices_to={'role':'student'} ,related_name='attendances_records')
    subject = models.ForeignKey('teacher.Subject', on_delete=models.CASCADE, related_name='attendances_records')
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['student', 'subject', 'date'], name='unique_attendance_record')

        ]
    def __str__(self):
        return f"{self.student.name} - {self.subject.name} - {self.date}"

class Exam(models.Model):
    EXAM_TYPE_CHOICES = [
        ('internal', 'Internal Examination'),
        ('model_exam', 'Model Examination'),
        ('semester_exam', 'Semester Examination'),
    ]
    name = models.CharField(max_length=100)
    exam_type = models.CharField(max_length=20, choices=EXAM_TYPE_CHOICES)
    subject=models.ForeignKey('teacher.Subject',on_delete=models.CASCADE,related_name='exams')
    date=models.DateField()
    max_marks=models.PositiveIntegerField(default=100)
    passing_marks=models.PositiveIntegerField(default=40)
    def __str__(self):
        return f"{self.name} - {self.subject.name} - {self.exam_type}"

class Mark(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='marks')
    student=models.ForeignKey('accounts.Profile', on_delete=models.CASCADE, limit_choices_to={'role': 'student'}, related_name='marks')
    theory_marks=models.PositiveIntegerField(default=0)
    practical_marks=models.PositiveIntegerField(default=0)
    internal_marks=models.PositiveIntegerField(default=0)
    total_marks=models.PositiveIntegerField(default=0)
    grade=models.CharField(max_length=2,blank=True,null=True)
    def __str__(self):
        return f"{self.student.name} - {self.exam.name} - {self.total_marks}"