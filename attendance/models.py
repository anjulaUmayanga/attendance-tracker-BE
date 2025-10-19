from django.db import models
from django.conf import settings
from datetime import datetime, timedelta


class Subject(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return f"{self.name} ({self.code})"


class Session(models.Model):
    SESSION_TYPE_CHOICES = (
        ('lecture', 'Lecture'),
        ('tutorial', 'Tutorial'),
        ('lab', 'Lab'),
    )

    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    session_type = models.CharField(max_length=10, choices=SESSION_TYPE_CHOICES)
    date = models.DateField()
    start_time = models.TimeField()
    duration_minutes = models.IntegerField(default=60)  # session time in minutes
    location = models.CharField(max_length=100)
    lecturer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'admin'},
        related_name='taught_sessions'
    )
    # Many-to-many relationship with students
    students = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        limit_choices_to={'role': 'student'},
        related_name='enrolled_sessions',
        blank=True
    )

    @property
    def end_time(self):
        dt = datetime.combine(self.date, self.start_time)
        return (dt + timedelta(minutes=self.duration_minutes)).time()

    def __str__(self):
        return f"{self.subject.name} {self.session_type} on {self.date}"


class Attendance(models.Model):
    STATUS_CHOICES = (
        ('present', 'Present'),
        ('late', 'Late'),
        ('absent', 'Absent'),
    )
    CAPTURE_METHOD_CHOICES = (
        ('ml', 'ML Model'),
        ('manual', 'Manual'),
    )

    session = models.ForeignKey(
        Session,
        on_delete=models.CASCADE,
        related_name='attendances'
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'student'},
        related_name='attendance_records'
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    confidence_score = models.FloatField(null=True, blank=True)
    capture_method = models.CharField(max_length=10, choices=CAPTURE_METHOD_CHOICES, default='ml')
    marked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='marked_attendances', null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    
    # Optional: Store face detection coordinates
    face_coordinates = models.JSONField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('session', 'student')

    def __str__(self):
        return f"{self.student.username} - {self.session.subject.name} on {self.session.date}: {self.status}"