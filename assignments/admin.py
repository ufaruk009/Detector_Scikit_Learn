from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User

from .models import Assignment, Feedback, Submission, UserProfile


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False


class UserAdmin(BaseUserAdmin):
    inlines = [UserProfileInline]


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'lecturer', 'deadline', 'created_at')
    list_filter = ('deadline', 'lecturer')
    search_fields = ('title', 'description')


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = (
        'student',
        'assignment',
        'status',
        'similarity_score',
        'is_late',
        'is_duplicate',
        'submitted_at',
    )
    list_filter = ('status', 'is_late', 'is_duplicate', 'assignment')
    search_fields = ('student__username', 'assignment__title')


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('submission', 'grade', 'graded_by', 'graded_at')
