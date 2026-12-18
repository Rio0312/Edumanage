from django.db import models

# Create your models here.
class Course(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    academic_year = models.CharField(max_length=20)
    def __str__(self):
        return f"{self.name} ({self.code})"

class Subject(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='subjects')
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    semester = models.PositiveIntegerField(default=1)
    teacher= models.ForeignKey('accounts.Profile', on_delete=models.SET_NULL, null=True, blank=True, related_name='teaching_subjects', limit_choices_to={'role': 'teacher'})
    def __str__(self):
        return f"{self.name} ({self.code})"

class Notes(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)

    subject = models.ForeignKey(Subject,on_delete=models.CASCADE,related_name='notes')
    file = models.FileField(upload_to='notes/')
    uploaded_by = models.ForeignKey('accounts.Profile',on_delete=models.CASCADE,related_name='uploaded_notes' )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.subject.name}"


class Assignment(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='assignments'
    )
    attachment = models.FileField(
        upload_to='assignments/',
        blank=True,
        null=True
    )
    due_date = models.DateField()
    created_by = models.ForeignKey(
        'accounts.Profile',
        on_delete=models.CASCADE,
        related_name='created_assignments'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class AssignmentSubmission(models.Model):
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='submissions'
    )
    student = models.ForeignKey(
        'accounts.Profile',
        on_delete=models.CASCADE,
        related_name='assignment_submissions'
    )
    answer_file = models.FileField(upload_to='assignment_submissions/')
    submitted_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['assignment', 'student'],
                name='unique_assignment_student'
            )
        ]

    def __str__(self):
        return f"{self.student.name} - {self.assignment.title}"
