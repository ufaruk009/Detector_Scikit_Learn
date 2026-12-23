from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Assignment, Feedback, Submission, UserProfile


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    role = forms.ChoiceField(
        choices=UserProfile.ROLE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2', 'role')

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            UserProfile.objects.update_or_create(
                user=user,
                defaults={'role': self.cleaned_data['role']},
            )
        return user


class AssignmentForm(forms.ModelForm):
    deadline = forms.DateTimeField(
        widget=forms.DateTimeInput(
            attrs={'type': 'datetime-local', 'class': 'form-control'},
        ),
    )

    class Meta:
        model = Assignment
        fields = ['title', 'description', 'deadline', 'allow_late_submission']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
            'allow_late_submission': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class SubmissionForm(forms.ModelForm):
    ALLOWED_EXTENSIONS = ('.pdf', '.docx', '.zip')

    class Meta:
        model = Submission
        fields = ['file']
        widgets = {
            'file': forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,.docx,.zip'}),
        }

    def clean_file(self):
        uploaded = self.cleaned_data['file']
        extension = uploaded.name.lower().split('.')[-1]
        if f'.{extension}' not in self.ALLOWED_EXTENSIONS:
            raise forms.ValidationError(
                'Only PDF, DOCX, and ZIP files are supported.',
            )
        return uploaded


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['grade', 'comment']
        widgets = {
            'grade': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100, 'step': 0.01}),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }
