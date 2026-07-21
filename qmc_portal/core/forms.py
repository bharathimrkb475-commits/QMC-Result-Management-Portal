from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import Student, Marks, DailyUpdate, Notification, Department, Subject, StudentIssueReport

class StudentLoginForm(forms.Form):
    reg_no = forms.CharField(label='Register Number', max_length=24, widget=forms.TextInput(attrs={'placeholder': 'Enter Register Number'}))
    dob = forms.DateField(label='Date of Birth', widget=forms.DateInput(attrs={'type': 'date'}))

class ForgotPasswordForm(forms.Form):
    reg_no = forms.CharField(label='Register Number', max_length=24)
    dob = forms.DateField(label='Date of Birth', widget=forms.DateInput(attrs={'type': 'date'}))
    email = forms.EmailField(label='Email Address', required=False)

class AdminLoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'placeholder': 'Admin Username'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Password'}))

class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['reg_no', 'full_name', 'dob', 'email', 'department', 'semester', 'program_type', 'is_active']
        widgets = {
            'dob': forms.DateInput(attrs={'type': 'date'}),
            'program_type': forms.Select(),
        }

class MarksForm(forms.ModelForm):
    class Meta:
        model = Marks
        fields = ['student', 'subject', 'internal_marks', 'external_marks']
        widgets = {
            'internal_marks': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'max': '100'}),
            'external_marks': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'max': '100'}),
        }

class DailyUpdateForm(forms.ModelForm):
    published_at = forms.DateTimeField(widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}))

    class Meta:
        model = DailyUpdate
        fields = ['title', 'content', 'category', 'department', 'published_at']

class NotificationForm(forms.ModelForm):
    class Meta:
        model = Notification
        fields = ['title', 'message', 'department', 'show_to_students']

class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['name', 'description', 'faculty_count']

class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ['code', 'name', 'department', 'semester', 'credits']

class StudentIssueReportForm(forms.ModelForm):
    class Meta:
        model = StudentIssueReport
        fields = ['subject', 'message']
        widgets = {
            'subject': forms.TextInput(attrs={'placeholder': 'Brief subject of your issue', 'class': 'form-control'}),
            'message': forms.Textarea(attrs={'placeholder': 'Describe your issue in detail', 'rows': 6, 'class': 'form-control'}),
        }
