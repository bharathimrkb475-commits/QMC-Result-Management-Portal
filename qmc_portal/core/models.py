from decimal import Decimal

from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from django.urls import reverse

PROGRAM_CHOICES = [
    ('UG', 'Undergraduate'),
    ('PG', 'Postgraduate'),
]

UPDATE_CATEGORIES = [
    ('announcement', 'Announcement'),
    ('notice', 'Notice'),
    ('exam', 'Exam Update'),
    ('publication', 'Result Publish'),
    ('event', 'Event'),
    ('maintenance', 'Maintenance'),
]

RANK_TYPES = [
    ('department', 'Department Rank'),
    ('semester', 'Semester Rank'),
    ('college', 'College Rank'),
    ('subject', 'Subject Topper'),
]

CLASSIFICATIONS = [
    ('First Class Exemplary', 9.0, 10.0),
    ('First Class with Distinction', 8.5, 8.99),
    ('Distinction', 7.5, 8.49),
    ('First Class', 6.0, 7.49),
    ('Second Class', 5.0, 5.99),
    ('Third Class', 4.0, 4.99),
    ('Re-appear', 0.0, 3.99),
]

GRADE_RULES = [
    (80, 100, 9.0, 10.0, 'D+', 'Outstanding / Excellent'),
    (75, 79, 8.0, 8.9, 'D', 'Distinction'),
    (70, 74, 7.0, 7.9, 'A+', 'Very Good'),
    (60, 69, 6.0, 6.9, 'A', 'Good'),
    (50, 59, 5.0, 5.9, 'B', 'Average'),
    (40, 49, 4.0, 4.9, 'C', 'Satisfactory'),
    (0, 39, 0.0, 3.9, 'U', 'Re-appear'),
]

class Department(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True)
    faculty_count = models.PositiveIntegerField(default=0)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('department_detail', args=[self.slug])

class Semester(models.Model):
    number = models.PositiveSmallIntegerField()
    name = models.CharField(max_length=80)

    def __str__(self):
        return f'Semester {self.number} - {self.name}'

class Subject(models.Model):
    code = models.CharField(max_length=20)
    name = models.CharField(max_length=160)
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE)
    credits = models.PositiveSmallIntegerField(default=3)

    def __str__(self):
        return f'{self.code} - {self.name}'

class Student(models.Model):
    reg_no = models.CharField(max_length=24, unique=True)
    full_name = models.CharField(max_length=180)
    dob = models.DateField()
    email = models.EmailField(blank=True)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True)
    semester = models.ForeignKey(Semester, on_delete=models.SET_NULL, null=True)
    program_type = models.CharField(max_length=3, choices=PROGRAM_CHOICES, default='UG')
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.full_name} ({self.reg_no})'

    @property
    def current_semester(self):
        return self.semester.number if self.semester else None

    @property
    def cgpa(self):
        results = self.result_set.filter(published=True)
        if not results.exists():
            return 0.0
        total_points = sum(result.total_credit_points for result in results)
        total_credits = sum(result.total_credits for result in results)
        return round(total_points / total_credits, 2) if total_credits else 0.0

class Marks(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    internal_marks = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    external_marks = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    grade_point = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    letter_grade = models.CharField(max_length=4, blank=True)
    description = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=20, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('student', 'subject')

    def calculate_grade(self):
        self.total = self.internal_marks + self.external_marks
        is_pg = self.student.program_type == 'PG'
        if self.total == 0:
            self.grade_point = 0.0
            self.letter_grade = 'AAA'
            self.description = 'Absent'
            self.status = 'Absent'
            return
        if is_pg:
            if self.total >= 50:
                self.grade_point = Decimal('5.00')
                self.letter_grade = 'P'
                self.description = 'Pass'
                self.status = 'Pass'
            else:
                self.grade_point = Decimal('0.00')
                self.letter_grade = 'U'
                self.description = 'Fail'
                self.status = 'Fail'
            return
        for min_score, max_score, gp_min, gp_max, letter, desc in GRADE_RULES:
            if min_score <= self.total <= max_score:
                self.letter_grade = letter
                self.description = desc
                score_range = Decimal(max_score - min_score) if max_score != min_score else Decimal('1.00')
                self.grade_point = (
                    Decimal(str(gp_min))
                    + (
                        (self.total - Decimal(min_score))
                        * (Decimal(str(gp_max)) - Decimal(str(gp_min)))
                        / score_range
                    )
                ).quantize(Decimal('0.01'))
                self.status = 'Pass' if self.total >= Decimal('40') else 'Fail'
                return
        self.grade_point = Decimal('0.00')
        self.letter_grade = 'U'
        self.description = 'Re-appear'
        self.status = 'Fail'

    def save(self, *args, **kwargs):
        self.calculate_grade()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.student} - {self.subject.code} ({self.total})'

class Result(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE)
    gpa = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    classification = models.CharField(max_length=60, blank=True)
    pass_status = models.CharField(max_length=20, default='Pending')
    rank = models.PositiveIntegerField(default=0)
    department_rank = models.PositiveIntegerField(default=0)
    college_rank = models.PositiveIntegerField(default=0)
    published = models.BooleanField(default=False)
    produced_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def marks(self):
        return Marks.objects.filter(student=self.student, subject__semester=self.semester)

    @property
    def total_credit_points(self):
        return sum((Decimal(mark.subject.credits) * mark.grade_point) for mark in self.marks)

    @property
    def total_credits(self):
        return sum(mark.subject.credits for mark in self.marks)

    def calculate_statistics(self):
        marks = self.marks
        total_quality_points = sum((Decimal(mark.subject.credits) * mark.grade_point) for mark in marks)
        total_credits = sum(mark.subject.credits for mark in marks)
        self.gpa = (total_quality_points / Decimal(total_credits)).quantize(Decimal('0.01')) if total_credits else Decimal('0.00')
        self.cgpa = (Decimal(str(self.student.cgpa)) + Decimal(str(self.gpa))) / Decimal('2.0') if self.student.cgpa else self.gpa
        self.cgpa = self.cgpa.quantize(Decimal('0.01'))
        self.classification = self.classify(float(self.gpa))
        self.pass_status = 'Pass' if all(mark.status == 'Pass' for mark in marks) else 'Fail'

    def classify(self, value):
        for classification, minimum, maximum in CLASSIFICATIONS:
            if minimum <= value <= maximum:
                return classification
        return 'Re-appear'

    def save(self, *args, **kwargs):
        self.calculate_statistics()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.student} - {self.semester}'

class Notification(models.Model):
    title = models.CharField(max_length=160)
    message = models.TextField()
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    show_to_students = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class DailyUpdate(models.Model):
    title = models.CharField(max_length=180)
    content = models.TextField()
    category = models.CharField(max_length=40, choices=UPDATE_CATEGORIES, default='announcement')
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    published_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

class Ranking(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE)
    rank_type = models.CharField(max_length=20, choices=RANK_TYPES)
    rank_value = models.PositiveIntegerField()
    computed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.rank_type} - {self.student} ({self.rank_value})'

class GPARecord(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE)
    gpa = models.DecimalField(max_digits=4, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'GPA {self.gpa} for {self.student}'

class CGPARecord(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    cgpa = models.DecimalField(max_digits=4, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'CGPA {self.cgpa} for {self.student}'

class ResultClassification(models.Model):
    name = models.CharField(max_length=80)
    min_value = models.DecimalField(max_digits=4, decimal_places=2)
    max_value = models.DecimalField(max_digits=4, decimal_places=2)
    details = models.TextField(blank=True)

    def __str__(self):
        return self.name

class AdminProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=60, default='Administrator')
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f'{self.user.username} - {self.role}'

class Report(models.Model):
    title = models.CharField(max_length=180)
    report_type = models.CharField(max_length=80)
    generated_at = models.DateTimeField(auto_now_add=True)
    summary = models.TextField(blank=True)

    def __str__(self):
        return self.title

class StudentIssueReport(models.Model):
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    subject = models.CharField(max_length=200)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    response = models.TextField(blank=True, null=True)
    responded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='issue_responses')
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.student.reg_no} - {self.subject}'
