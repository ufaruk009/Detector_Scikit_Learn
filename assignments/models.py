from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('lecturer', 'Lecturer'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"


class Assignment(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    lecturer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='assignments',
    )
    deadline = models.DateTimeField()
    allow_late_submission = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def is_past_deadline(self):
        from django.utils import timezone
        return timezone.now() > self.deadline


class Submission(models.Model):
    STATUS_CHOICES = [
        ('submitted', 'Submitted'),
        ('checked', 'Checked'),
        ('reviewed', 'Reviewed'),
    ]

    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='submissions',
    )
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='submissions',
    )
    file = models.FileField(upload_to='submissions/')
    file_hash = models.CharField(max_length=64, blank=True, null=True)
    extracted_text = models.TextField(blank=True)
    similarity_score = models.FloatField(default=0.0)
    matched_submission = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='similar_to',
    )
    is_late = models.BooleanField(default=False)
    is_duplicate = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='submitted',
    )
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['assignment', 'student']
        ordering = ['-submitted_at']

    def __str__(self):
        return f"{self.student.username} - {self.assignment.title}"


class Feedback(models.Model):
    submission = models.OneToOneField(
        Submission,
        on_delete=models.CASCADE,
        related_name='feedback',
    )
    grade = models.DecimalField(max_digits=5, decimal_places=2)
    comment = models.TextField(blank=True)
    graded_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='graded_submissions',
    )
    graded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback for {self.submission}"
