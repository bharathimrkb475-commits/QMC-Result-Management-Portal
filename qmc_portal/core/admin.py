from django.contrib import admin
from .models import (
    Department,
    Semester,
    Subject,
    Student,
    Marks,
    Result,
    Notification,
    DailyUpdate,
    Ranking,
    GPARecord,
    CGPARecord,
    ResultClassification,
    AdminProfile,
    Report,
)

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'faculty_count')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ('number', 'name')

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'department', 'semester', 'credits')
    list_filter = ('department', 'semester')

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'reg_no', 'department', 'semester', 'program_type', 'is_active')
    search_fields = ('full_name', 'reg_no')
    list_filter = ('department', 'semester', 'program_type')

@admin.register(Marks)
class MarksAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'internal_marks', 'external_marks', 'total', 'letter_grade', 'status')
    list_filter = ('status', 'subject__department')

@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ('student', 'semester', 'gpa', 'cgpa', 'classification', 'published')
    list_filter = ('semester', 'published')

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'department', 'created_at', 'show_to_students')
    list_filter = ('department', 'show_to_students')

@admin.register(DailyUpdate)
class DailyUpdateAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'department', 'published_at')
    list_filter = ('category', 'department')

@admin.register(Ranking)
class RankingAdmin(admin.ModelAdmin):
    list_display = ('student', 'semester', 'rank_type', 'rank_value', 'computed_at')

@admin.register(GPARecord)
class GPARecordAdmin(admin.ModelAdmin):
    list_display = ('student', 'semester', 'gpa', 'created_at')

@admin.register(CGPARecord)
class CGPARecordAdmin(admin.ModelAdmin):
    list_display = ('student', 'student', 'cgpa', 'created_at')

@admin.register(ResultClassification)
class ResultClassificationAdmin(admin.ModelAdmin):
    list_display = ('name', 'min_value', 'max_value')

@admin.register(AdminProfile)
class AdminProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'department')

@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('title', 'report_type', 'generated_at')
