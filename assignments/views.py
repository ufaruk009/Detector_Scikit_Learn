from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count, Q
from django.utils import timezone

from .forms import AssignmentForm, FeedbackForm, RegisterForm, SubmissionForm
from .models import Assignment, Feedback, Submission, UserProfile
from .plagiarism import analyze_submission


def get_user_role(user):
    if user.is_superuser or user.is_staff:
        return 'admin'
    if hasattr(user, 'profile'):
        return user.profile.role
    return 'student'


def lecturer_required(view_func):
    @login_required
    def wrapper(request, *args, **kwargs):
        role = get_user_role(request.user)
        if role not in ('lecturer', 'admin'):
            messages.error(request, 'Access restricted to lecturers.')
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


def home(request):
    assignments = Assignment.objects.all()[:6]
    return render(request, 'home.html', {'assignments': assignments})


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful.')
            return redirect('dashboard')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form})


@login_required
def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.success(request, 'You have been logged out successfully.')
        return redirect('home')
    return redirect('home')


@login_required
def dashboard(request):
    role = get_user_role(request.user)
    context = {'role': role}

    if role == 'lecturer':
        assignments = Assignment.objects.filter(lecturer=request.user)
        submissions = Submission.objects.filter(assignment__lecturer=request.user)
        context.update({
            'assignments': assignments,
            'submissions': submissions,
            'total_assignments': assignments.count(),
            'total_submissions': submissions.count(),
            'pending_reviews': submissions.filter(status='submitted').count(),
            'high_similarity': submissions.filter(similarity_score__gte=50).count(),
        })
        return render(request, 'dashboard_lecturer.html', context)

    assignments = Assignment.objects.all()
    submissions = Submission.objects.filter(student=request.user)
    submitted_ids = submissions.values_list('assignment_id', flat=True)
    pending_count = assignments.exclude(id__in=submitted_ids).count()
    context.update({
        'assignments': assignments,
        'submissions': submissions,
        'submitted_ids': list(submitted_ids),
        'pending_count': pending_count,
    })
    return render(request, 'dashboard_student.html', context)


@lecturer_required
def assignment_create(request):
    if request.method == 'POST':
        form = AssignmentForm(request.POST)
        if form.is_valid():
            assignment = form.save(commit=False)
            assignment.lecturer = request.user
            assignment.save()
            messages.success(request, 'Assignment created successfully.')
            return redirect('dashboard')
    else:
        form = AssignmentForm()
    return render(request, 'assignment_form.html', {'form': form, 'title': 'Create Assignment'})


@lecturer_required
def assignment_edit(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk, lecturer=request.user)
    if request.method == 'POST':
        form = AssignmentForm(request.POST, instance=assignment)
        if form.is_valid():
            form.save()
            messages.success(request, 'Assignment updated successfully.')
            return redirect('assignment_detail', pk=assignment.pk)
    else:
        form = AssignmentForm(instance=assignment)
    return render(request, 'assignment_form.html', {'form': form, 'title': 'Edit Assignment'})


@lecturer_required
def assignment_delete(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk, lecturer=request.user)
    if request.method == 'POST':
        assignment.delete()
        messages.success(request, 'Assignment deleted successfully.')
        return redirect('dashboard')
    return render(request, 'assignment_confirm_delete.html', {'assignment': assignment})


@login_required
def assignment_detail(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk)
    role = get_user_role(request.user)
    submissions = Submission.objects.filter(assignment=assignment)

    user_submission = None
    if role == 'student':
        user_submission = submissions.filter(student=request.user).first()

    context = {
        'assignment': assignment,
        'role': role,
        'submissions': submissions if role in ('lecturer', 'admin') else None,
        'user_submission': user_submission,
    }
    return render(request, 'assignment_detail.html', context)


@login_required
def submit_assignment(request, assignment_id):
    assignment = get_object_or_404(Assignment, pk=assignment_id)
    role = get_user_role(request.user)

    if role != 'student':
        messages.error(request, 'Only students can submit assignments.')
        return redirect('assignment_detail', pk=assignment.pk)

    if Submission.objects.filter(assignment=assignment, student=request.user).exists():
        messages.warning(request, 'You have already submitted this assignment.')
        existing = Submission.objects.get(assignment=assignment, student=request.user)
        return redirect('submission_detail', pk=existing.pk)

    if assignment.is_past_deadline and not assignment.allow_late_submission:
        messages.error(request, 'The submission deadline has passed.')
        return redirect('assignment_detail', pk=assignment.pk)

    if request.method == 'POST':
        form = SubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.assignment = assignment
            submission.student = request.user
            submission.is_late = assignment.is_past_deadline
            submission.save()

            previous = Submission.objects.filter(
                assignment=assignment,
            ).exclude(pk=submission.pk)

            analyze_submission(submission, previous)
            submission.save()

            messages.success(request, 'Assignment submitted successfully.')
            return redirect('submission_detail', pk=submission.pk)
    else:
        form = SubmissionForm()

    return render(
        request,
        'submission_form.html',
        {'form': form, 'assignment': assignment},
    )


@login_required
def submission_detail(request, pk):
    submission = get_object_or_404(Submission, pk=pk)
    role = get_user_role(request.user)

    if role == 'student' and submission.student != request.user:
        messages.error(request, 'You cannot view this submission.')
        return redirect('dashboard')

    if role == 'lecturer' and submission.assignment.lecturer != request.user:
        messages.error(request, 'You cannot view this submission.')
        return redirect('dashboard')

    return render(
        request,
        'submission_detail.html',
        {'submission': submission, 'role': role},
    )


@lecturer_required
def grade_submission(request, pk):
    submission = get_object_or_404(
        Submission,
        pk=pk,
        assignment__lecturer=request.user,
    )

    feedback = getattr(submission, 'feedback', None)

    if request.method == 'POST':
        form = FeedbackForm(request.POST, instance=feedback)
        if form.is_valid():
            feedback_obj = form.save(commit=False)
            feedback_obj.submission = submission
            feedback_obj.graded_by = request.user
            feedback_obj.save()
            submission.status = 'reviewed'
            submission.save(update_fields=['status'])
            messages.success(request, 'Grade and feedback saved successfully.')
            return redirect('submission_detail', pk=submission.pk)
    else:
        form = FeedbackForm(instance=feedback)

    return render(
        request,
        'grade_submission.html',
        {'form': form, 'submission': submission},
    )


@login_required
def reports(request):
    role = get_user_role(request.user)
    if role not in ('lecturer', 'admin'):
        messages.error(request, 'Access restricted to lecturers and administrators.')
        return redirect('dashboard')

    if role == 'lecturer':
        submissions = Submission.objects.filter(assignment__lecturer=request.user)
        assignments = Assignment.objects.filter(lecturer=request.user)
    else:
        submissions = Submission.objects.all()
        assignments = Assignment.objects.all()

    stats = {
        'total_assignments': assignments.count(),
        'total_submissions': submissions.count(),
        'late_submissions': submissions.filter(is_late=True).count(),
        'duplicate_submissions': submissions.filter(is_duplicate=True).count(),
        'high_similarity': submissions.filter(similarity_score__gte=50).count(),
        'average_grade': Feedback.objects.filter(
            submission__in=submissions,
        ).aggregate(avg=Avg('grade'))['avg'] or 0,
    }

    assignment_stats = assignments.annotate(
        submission_count=Count('submissions'),
        late_count=Count('submissions', filter=Q(submissions__is_late=True)),
        plagiarism_count=Count('submissions', filter=Q(submissions__similarity_score__gte=50)),
    )

    return render(
        request,
        'reports.html',
        {
            'stats': stats,
            'assignment_stats': assignment_stats,
            'recent_submissions': submissions.select_related('student', 'assignment')[:20],
        },
    )
