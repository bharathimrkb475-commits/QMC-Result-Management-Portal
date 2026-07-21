import io
import logging
import os
from datetime import datetime
from decimal import Decimal
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

logger = logging.getLogger(__name__)
from .forms import (
    StudentLoginForm,
    ForgotPasswordForm,
    AdminLoginForm,
    StudentForm,
    MarksForm,
    DailyUpdateForm,
    NotificationForm,
    StudentIssueReportForm,
)
from .csv_import import import_csv_data, DEFAULT_CSV_PATH
from .models import (
    Department,
    Semester,
    Student,
    Subject,
    Marks,
    Result,
    Notification,
    DailyUpdate,
    Ranking,
    Report,
    GPARecord,
    CGPARecord,
    StudentIssueReport,
)
from django.db import models

STUDENT_SESSION_KEY_REG = 'student_reg_no'
STUDENT_SESSION_KEY_ID = 'student_id'
STUDENT_SESSION_KEY_DEPT = 'student_department'

DEPARTMENTS_LIST = [
    'Tamil', 'English', 'Hindi', 'Telugu', 'Sanskrit', 'Urdu', 'French',
    'Physics', 'Mathematics', 'Chemistry', 'Botany', 'Zoology', 'Geography', 'Home Science', 'Biochemistry',
    'Historical Studies', 'Sociology', 'Economics', 'Music',
    'Commerce', 'Corporate Secretaryship',
    'Computer Science', 'Computer Applications',
    'Physical Education', 'Physical Education, Health Education & Sports',
]

def import_students_from_csv_if_needed():
    if Student.objects.exists():
        return
    try:
        if DEFAULT_CSV_PATH and os.path.exists(DEFAULT_CSV_PATH):
            import_csv_data(DEFAULT_CSV_PATH)
    except Exception:
        pass


def get_logged_student(request):
    # Prefer numeric student id in session for robust lookup
    student_id = request.session.get(STUDENT_SESSION_KEY_ID)
    reg_no = request.session.get(STUDENT_SESSION_KEY_REG)
    if student_id:
        student = Student.objects.filter(id=student_id, is_active=True).first()
        if student:
            # ensure reg_no in session matches current record
            if reg_no != student.reg_no:
                request.session[STUDENT_SESSION_KEY_REG] = student.reg_no
                request.session[STUDENT_SESSION_KEY_DEPT] = student.department.slug if student.department else ''
            return student
        # invalid id, clear session keys
        request.session.pop(STUDENT_SESSION_KEY_ID, None)
        request.session.pop(STUDENT_SESSION_KEY_REG, None)
        request.session.pop(STUDENT_SESSION_KEY_DEPT, None)
        return None
    if not reg_no:
        return None
    student = Student.objects.filter(reg_no=reg_no, is_active=True).first()
    if not student:
        request.session.pop(STUDENT_SESSION_KEY_REG, None)
        request.session.pop(STUDENT_SESSION_KEY_DEPT, None)
        return None
    # populate id and department for future lookups
    request.session[STUDENT_SESSION_KEY_ID] = student.id
    request.session[STUDENT_SESSION_KEY_DEPT] = student.department.slug if student.department else ''
    return student


def home(request):
    """Landing page with hero section and login form."""
    import_students_from_csv_if_needed()
    if request.method == 'POST':
        form = StudentLoginForm(request.POST)
        if form.is_valid():
            reg_no = form.cleaned_data['reg_no']
            dob = form.cleaned_data['dob']
            student = Student.objects.filter(reg_no=reg_no, dob=dob, is_active=True).first()
            if student:
                request.session[STUDENT_SESSION_KEY_ID] = student.id
                request.session[STUDENT_SESSION_KEY_REG] = student.reg_no
                request.session[STUDENT_SESSION_KEY_DEPT] = student.department.slug if student.department else ''
                return redirect('student_details')
            messages.error(request, 'Invalid registration number or date of birth.')
    else:
        form = StudentLoginForm()
    return render(request, 'home.html', {'form': form})


def features(request):
    """Simple features page describing portal features."""
    return render(request, 'features.html')


def about(request):
    """About page for the college / portal."""
    return render(request, 'about.html')



def student_login(request):
    import_students_from_csv_if_needed()
    if request.method == 'POST':
        form = StudentLoginForm(request.POST)
        if form.is_valid():
            reg_no = form.cleaned_data['reg_no']
            dob = form.cleaned_data['dob']
            student = Student.objects.filter(reg_no=reg_no, dob=dob, is_active=True).first()
            if student:
                request.session[STUDENT_SESSION_KEY_ID] = student.id
                request.session[STUDENT_SESSION_KEY_REG] = student.reg_no
                request.session[STUDENT_SESSION_KEY_DEPT] = student.department.slug if student.department else ''
                return redirect('student_details')
            messages.error(request, 'No student account found with those credentials.')
    else:
        form = StudentLoginForm()
    return render(request, 'Student/login.html', {'form': form})

def student_logout(request):
    # Clear student session keys and flush
    request.session.pop(STUDENT_SESSION_KEY_ID, None)
    request.session.pop(STUDENT_SESSION_KEY_REG, None)
    request.session.pop(STUDENT_SESSION_KEY_DEPT, None)
    request.session.flush()
    return redirect('home')

def departments(request):
    student = get_logged_student(request)
    if not student:
        return redirect('student_login')
    # Only allow student to view their own department — redirect to it
    if student.department:
        return redirect('department_detail', department_slug=student.department.slug)
    # If no department assigned, fall back to showing list (edge case)
    departments = Department.objects.all()
    return render(request, 'Student/departments.html', {'student': student, 'departments': departments})


def student_details(request):
    """Show student dashboard with profile and recent result summaries."""
    student = get_logged_student(request)
    if not student:
        return redirect('student_login')

    semesters = Semester.objects.all().order_by('number')
    results = Result.objects.filter(student=student).select_related('semester').order_by('-semester__number')
    latest_result = results.first()

    # Credits (earned credits = credits from passed subjects only)
    total_credits = 0
    earned_credits = 0
    for result in results:
        for mark in result.marks:
            credits = int(mark.subject.credits)
            total_credits += credits
            if mark.status == 'Pass':
                earned_credits += credits

    pass_percentage = None


    recent_results = []
    for result in results[:4]:
        recent_results.append({
            'semester_name': result.semester.name,
            'semester_number': result.semester.number,
            'gpa': result.gpa,
            'status': result.pass_status,
            'semester_id': result.semester.id,
        })

    updates = DailyUpdate.objects.order_by('-published_at')[:4]

    context = {
        'student': student,
        'semesters': semesters,
        'updates': updates,
        'overview': {
            'total_semesters': semesters.count(),
            'latest_gpa': latest_result.gpa if latest_result else '--',
            'total_credits': total_credits,
            'earned_credits': earned_credits,
            'latest_status': latest_result.pass_status if latest_result else 'No results yet',
        },
        'recent_results': recent_results,
    }


    return render(request, 'Student/student_details.html', context)

def department_detail(request, department_slug):
    student = get_logged_student(request)
    if not student:
        return redirect('student_login')
    if not student.department:
        return redirect('departments')
    if department_slug != student.department.slug:
        return redirect('department_detail', department_slug=student.department.slug)
    department = student.department
    subjects = Subject.objects.filter(department=department)
    return render(request, 'Student/department_detail.html', {
        'student': student,
        'department': department,
        'subjects': subjects,
    })

def semester_select(request):
    student = get_logged_student(request)
    if not student:
        return redirect('student_login')
    semesters = Semester.objects.all().order_by('number')
    return render(request, 'Student/semester_select.html', {'student': student, 'semesters': semesters})

def compute_rankings(semester):
    published_results = Result.objects.filter(semester=semester, published=True).order_by('-gpa', '-cgpa')
    department_map = {}
    for index, result in enumerate(published_results, start=1):
        result.rank = index
        result.department_rank = department_map.setdefault(result.student.department_id, 0) + 1
        department_map[result.student.department_id] = result.department_rank
        result.college_rank = index
        result.save()

def find_top_leaders(semester):
    results = Result.objects.filter(semester=semester, published=True).order_by('-gpa', '-cgpa')[:10]
    return results

def result_view(request):
    student = get_logged_student(request)
    if not student:
        return redirect('student_login')
    semester_id = request.GET.get('semester')
    if not semester_id:
        semesters = Semester.objects.all().order_by('number')
        semester_cards = []
        for semester in semesters:
            result = Result.objects.filter(student=student, semester=semester).first()
            if result:
                result.calculate_statistics()
                summary = {
                    'semester_name': semester.name,
                    'semester_number': semester.number,
                    'gpa': result.gpa,
                    'status': result.pass_status,
                    'has_result': True,
                    'semester_id': semester.id,
                }
            else:
                summary = {
                    'semester_name': semester.name,
                    'semester_number': semester.number,
                    'gpa': '--',
                    'status': 'Pending',
                    'has_result': False,
                    'semester_id': semester.id,
                }
            semester_cards.append(summary)
        return render(request, 'Student/result_overview.html', {
            'student': student,
            'semester_cards': semester_cards,
        })

    semester = get_object_or_404(Semester, id=semester_id)
    # Ensure student may only view their own results
    result, created = Result.objects.get_or_create(student=student, semester=semester)
    result.published = result.published or False
    result.calculate_statistics()
    result.save()
    compute_rankings(semester)
    # attach semester name for template compatibility
    student.semester_name = semester.name
    context = {
        'student': student,
        'result': result,
        'marks': result.marks,
        'top_leaders': find_top_leaders(semester),
        'notifications': Notification.objects.filter(show_to_students=True).order_by('-created_at')[:5],
    }
    return render(request, 'Student/result.html', context)

def print_result(request):
    student = get_logged_student(request)
    if not student:
        return redirect('student_login')
    semester_id = request.GET.get('semester')
    if not semester_id:
        return redirect('student_details')
    semester = get_object_or_404(Semester, id=semester_id)
    result = get_object_or_404(Result, student=student, semester=semester)
    # ensure template uses selected semester
    student.semester = semester
    return render(request, 'Student/print_result.html', {'student': student, 'result': result, 'marks': result.marks})

def generate_pdf(template_name, context=None):
    """
    Generate a PDF result card using ReportLab directly.
    This bypasses xhtml2pdf which can be fragile with resource loading.
    """
    if context is None:
        context = {}
    
    student = context.get('student')
    result = context.get('result')
    marks = context.get('marks', [])
    
    try:
        # Create PDF
        pdf_buffer = io.BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
        story = []
        styles = getSampleStyleSheet()
        
        # Header
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=6,
            alignment=TA_CENTER,
        )
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Normal'],
            fontSize=12,
            textColor=colors.HexColor('#666666'),
            spaceAfter=12,
            alignment=TA_CENTER,
        )
        
        story.append(Paragraph("Queen Mary's College", title_style))
        if student and hasattr(student, 'semester') and student.semester:
            story.append(Paragraph(f"Official Result Card — {student.semester.name}", subtitle_style))
        else:
            story.append(Paragraph("Official Result Card", subtitle_style))
        story.append(Spacer(1, 0.2*inch))
        
        # Student Info Table
        student_info_data = [
            ['Student Name', student.full_name if student else 'N/A'],
            ['Registration Number', student.reg_no if student else 'N/A'],
            ['Department', student.department.name if student and student.department else 'Not assigned'],
            ['Semester', student.semester.name if student and hasattr(student, 'semester') and student.semester else 'N/A'],
        ]
        student_table = Table(student_info_data, colWidths=[2*inch, 4*inch])
        student_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f0f0f0')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ]))
        story.append(student_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Marks Table
        marks_data = [['Code', 'Subject', 'Internal', 'External', 'Total', 'Grade', 'Status']]
        for mark in marks:
            marks_data.append([
                str(mark.subject.code),
                str(mark.subject.name[:30]),  # Truncate long names
                str(mark.internal_marks),
                str(mark.external_marks),
                str(mark.total),
                str(mark.letter_grade),
                str(mark.status),
            ])
        
        if len(marks_data) == 1:
            marks_data.append(['', 'No marks available', '', '', '', '', ''])
        
        marks_table = Table(marks_data, colWidths=[0.7*inch, 2.2*inch, 0.8*inch, 0.8*inch, 0.8*inch, 0.7*inch, 0.7*inch])
        marks_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9f9f9')]),
        ]))
        story.append(marks_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Summary Stats
        summary_data = [
            ['GPA', 'CGPA', 'Classification', 'Overall Status'],
            [
                str(result.gpa) if result else '--',
                str(result.cgpa) if result else '--',
                str(result.classification) if result else '--',
                str(result.pass_status) if result else '--',
            ],
        ]
        summary_table = Table(summary_data, colWidths=[1.5*inch, 1.5*inch, 2*inch, 1.5*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#70AD47')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Footer
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            textColor=colors.HexColor('#999999'),
            alignment=TA_CENTER,
        )
        story.append(Paragraph(f"Generated on {datetime.now().strftime('%B %d, %Y')}", footer_style))
        
        # Build PDF
        doc.build(story)
        pdf_buffer.seek(0)
        return pdf_buffer.getvalue()
    
    except Exception as exc:
        logger.exception('PDF generation failed: %s', exc)
        return None



def download_pdf(request):
    student = get_logged_student(request)
    if not student:
        return redirect('student_login')

    semester_id = request.GET.get('semester')
    if not semester_id:
        return redirect('student_details')

    semester = get_object_or_404(Semester, id=semester_id)
    result, created = Result.objects.get_or_create(student=student, semester=semester)

    # If marks are missing, do not generate an empty PDF
    if not result.marks.exists():
        messages.error(request, 'No marks available for this semester yet.')
        return redirect('result')

    try:
        # Log incoming request for diagnostics
        logger.info('download_pdf requested by student=%s reg_no=%s semester=%s', getattr(student, 'id', 'unknown'), getattr(student, 'reg_no', 'unknown'), semester_id)
        # Keep template context consistent with print/result templates
        student.semester = semester

        total_marks = sum(mark.total for mark in result.marks)

        # Ensure stats are up-to-date for the selected semester
        result.calculate_statistics()
        result.save()

        pdf = generate_pdf(None, {
            'student': student,
            'result': result,
            'marks': result.marks,
            'total_marks': total_marks,
        })
        if not pdf:
            raise ValueError('PDF generation returned no data')

        # Build a safe filename and include headers that help browsers download the file
        filename = f"{student.reg_no}_result.pdf"
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response['Content-Length'] = str(len(pdf))
        return response

    except Exception:
        logger.exception(
            'Failed to generate or send PDF for student %s semester %s',
            student.reg_no,
            semester.id,
        )
        messages.error(request, 'Unable to download your result. Please try again later.')
        return redirect('result')


def share_result(request):
    student = get_logged_student(request)
    if not student:
        return redirect('student_login')
    messages.success(request, 'Result share link copied to clipboard. Share it with your peers!')
    return redirect('result')

def notifications(request):
    student = get_logged_student(request)
    if not student:
        return redirect('student_login')

    # Department specific notifications:
    # - show to everybody when department is null
    # - otherwise show only to the logged-in student's department
    updates = Notification.objects.filter(show_to_students=True).filter(
        (
            (models.Q(department__isnull=True)) |
            (models.Q(department=student.department) if student.department else models.Q(department__isnull=True))
        )
    ).order_by('-created_at')

    return render(request, 'Student/notifications.html', {'student': student, 'updates': updates})


def forgot_password(request):
    if request.method == 'POST':
        form = ForgotPasswordForm(request.POST)
        if form.is_valid():
            messages.success(request, 'If your account exists, a reset instruction has been sent to the registered email.')
            return redirect('student_login')
    else:
        form = ForgotPasswordForm()
    return render(request, 'Student/forgot_password.html', {'form': form})

def admin_login_view(request):
    if request.user.is_authenticated:
        return redirect('admin_dashboard')
    if request.method == 'POST':
        form = AdminLoginForm(request, data=request.POST)
        if form.is_valid():
            user = authenticate(username=form.cleaned_data['username'], password=form.cleaned_data['password'])
            if user is not None and user.is_staff:
                login(request, user)
                return redirect('admin_dashboard')
            messages.error(request, 'Invalid admin credentials.')
    else:
        form = AdminLoginForm()
    return render(request, 'Admin/admin_login.html', {'form': form})

@login_required(login_url='admin_login')
def admin_logout_view(request):
    logout(request)
    return redirect('admin_login')

@login_required(login_url='admin_login')
def admin_departments(request):
    departments = Department.objects.all()
    return render(request, 'Admin/admin_departments.html', {'departments': departments})

@login_required(login_url='admin_login')
def admin_dashboard(request):
    total_students = Student.objects.count()
    published_results = Result.objects.filter(published=True).count()
    pending_results = Result.objects.filter(published=False).count()
    daily_updates = DailyUpdate.objects.count()
    notifications_sent = Notification.objects.count()
    rank_holders = Ranking.objects.count()
    issue_reports = StudentIssueReport.objects.count()
    open_reports = StudentIssueReport.objects.filter(status='open').count()
    
    top_rankers = Result.objects.filter(published=True).order_by('-gpa', '-cgpa')[:5]
    semester_performance = []
    for semester in Semester.objects.all():
        results = Result.objects.filter(semester=semester, published=True)
        pass_count = sum(1 for result in results if result.pass_status == 'Pass')
        total_count = results.count() or 1
        semester_performance.append({'semester': semester.name, 'pass_pct': int(pass_count / total_count * 100)})
    return render(request, 'Admin/admin_dashboard.html', {
        'total_students': total_students,
        'published_results': published_results,
        'pending_results': pending_results,
        'daily_updates': daily_updates,
        'notifications_sent': notifications_sent,
        'rank_holders': rank_holders,
        'issue_reports': issue_reports,
        'open_reports': open_reports,
        'top_rankers': top_rankers,
        'semester_performance': semester_performance,
    })

@login_required(login_url='admin_login')
def admin_students(request):
    students = Student.objects.select_related('department', 'semester').all()
    return render(request, 'Admin/students.html', {'students': students})

@login_required(login_url='admin_login')
def marks_entry(request):
    if request.method == 'POST':
        form = MarksForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Marks saved successfully.')
            return redirect('marks_entry')
    else:
        form = MarksForm()
    marks = Marks.objects.select_related('student', 'subject').order_by('-updated_at')[:20]
    return render(request, 'Admin/marks_entry.html', {'form': form, 'marks': marks})

@login_required(login_url='admin_login')
def results(request):
    results = Result.objects.select_related('student', 'semester').order_by('-published', '-updated_at')
    return render(request, 'Admin/results.html', {'results': results})

@login_required(login_url='admin_login')
def publish_results(request):
    if request.method == 'POST':
        result_id = request.POST.get('result_id')
        result = get_object_or_404(Result, id=result_id)
        result.published = True
        result.save()
        messages.success(request, 'Result published successfully.')
        return redirect('publish_results')
    pending = Result.objects.filter(published=False)
    return render(request, 'Admin/publish_results.html', {'pending': pending})

@login_required(login_url='admin_login')
def reports(request):
    departments = Department.objects.all()
    semester_reports = []
    for semester in Semester.objects.all():
        published = Result.objects.filter(semester=semester, published=True)
        semester_reports.append({
            'semester': semester.name,
            'published': published.count(),
            'average_gpa': round(sum(result.gpa for result in published) / max(1, published.count()), 2),
        })
    return render(request, 'Admin/reports.html', {'departments': departments, 'semester_reports': semester_reports})

@login_required(login_url='admin_login')
def admin_notifications(request):
    notifications = Notification.objects.order_by('-created_at')
    if request.method == 'POST':
        form = NotificationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Notification saved successfully.')
            return redirect('admin_notifications')
    else:
        form = NotificationForm()
    return render(request, 'Admin/notifications.html', {'notifications': notifications, 'form': form})

@login_required(login_url='admin_login')
def updates(request):
    updates = DailyUpdate.objects.order_by('-published_at')
    return render(request, 'Admin/updates.html', {'updates': updates})

@login_required(login_url='admin_login')
def create_update(request):
    if request.method == 'POST':
        form = DailyUpdateForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Daily update created successfully.')
            return redirect('updates')
    else:
        form = DailyUpdateForm()
    return render(request, 'Admin/create_update.html', {'form': form})

@login_required(login_url='admin_login')
def update_detail(request, update_id):
    update = get_object_or_404(DailyUpdate, id=update_id)
    return render(request, 'Admin/update_detail.html', {'update': update})

@login_required(login_url='admin_login')
def users(request):
    users = User.objects.filter(is_staff=True)
    return render(request, 'Admin/users.html', {'users': users})

@login_required(login_url='admin_login')
def settings_view(request):
    return render(request, 'Admin/settings.html')

def report_issue(request):
    """Student submit an issue/problem report."""
    student = get_logged_student(request)
    if not student:
        return redirect('student_login')
    
    if request.method == 'POST':
        form = StudentIssueReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.student = student
            report.save()
            messages.success(request, 'Your issue has been submitted successfully. Our staff will review it soon.')
            return redirect('student_details')
    else:
        form = StudentIssueReportForm()
    
    return render(request, 'Student/report_issue.html', {'student': student, 'form': form})

@login_required(login_url='admin_login')
def admin_reports(request):
    """Admin view all student issue reports."""
    reports = StudentIssueReport.objects.all().order_by('-created_at')
    return render(request, 'Admin/reports_list.html', {'reports': reports})

@login_required(login_url='admin_login')
def admin_report_detail(request, report_id):
    """Admin view and respond to a specific report."""
    report = get_object_or_404(StudentIssueReport, id=report_id)
    
    if request.method == 'POST':
        response_text = request.POST.get('response')
        status = request.POST.get('status', 'in_progress')
        if response_text:
            report.response = response_text
            report.status = status
            report.responded_by = request.user
            report.save()
            messages.success(request, 'Response sent to student.')
            return redirect('admin_reports')
    
    return render(request, 'Admin/report_detail.html', {'report': report})
