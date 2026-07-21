import csv
import os
import re
import sys
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from collections import defaultdict
from django.conf import settings
from django.db import transaction
from django.db.utils import OperationalError, ProgrammingError
from django.utils.text import slugify

from .models import Department, Semester, Subject, Student, Marks, Result, Ranking

DEFAULT_CSV_PATH = os.path.join(settings.BASE_DIR, 'data.csv')
DEFAULT_DOB = date(2000, 1, 1)
DEFAULT_PROGRAM = 'UG'
PROGRAM_CHOICES = {'UG', 'PG'}

# Logical to common header variants
COLUMN_MAP = {
    'reg_no': ['reg_no', 'register_no', 'register no', 'register number', 'registernumber', 'regno', 'reg no', 'registernumber', 'registerno'],
    'full_name': ['full_name', 'student_name', 'student name', 'name', 'full name'],
    'department': ['department'],
    'subject_code': ['subject_code', 'subject code', 'code', 'subjectcode'],
    'subject_name': ['subject_name', 'subject name', 'subject', 'subjectname'],
    'gender': ['gender', 'sex'],
    'email': ['email'],
    'semester': ['semester', 'semester_number', 'semester no', 'semester_no'],
    'internal': ['internal_mark', 'internal mark', 'internal', 'internalmark'],
    'external': ['external_mark', 'external mark', 'external', 'externalmark'],
    'total': ['total_mark', 'total mark', 'total', 'totalmark'],
    'subject_result': ['subject_result', 'subject result', 'subjectresult'],
    'semester_gpa': ['semester_gpa', 'semester gpa', 'semestergpa'],
    'cgpa': ['cgpa', 'c gpa', 'cumulative gpa'],
    'grade': ['grade'],
    'department_rank': ['department_rank', 'department rank', 'departmentrank'],
    'overall_result': ['overall_result', 'overall result', 'overallresult'],
    'program_type': ['program_type', 'program type', 'program', 'course_type', 'course type'],
    'dob': ['dob', 'date_of_birth', 'date of birth', 'birth date', 'dateofbirth'],
}


def _normalize(s):
    if s is None:
        return ''
    s = str(s).strip().lower()
    s = re.sub(r'[\s\-_]+', ' ', s)
    s = re.sub(r'[^a-z0-9 ]', '', s)
    return s


def parse_decimal(value):
    if value is None:
        return Decimal('0.00')
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError):
        return Decimal('0.00')


def parse_date(value):
    value = (value or '').strip()
    if not value:
        return DEFAULT_DOB
    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%m/%d/%Y', '%d.%m.%Y'):
        try:
            return datetime.strptime(value, fmt).date()
        except Exception:
            continue
    # try to parse numbers only
    digits = re.sub(r'[^0-9]', '', value)
    if len(digits) == 8:
        try:
            return datetime.strptime(digits, '%d%m%Y').date()
        except Exception:
            pass
    return DEFAULT_DOB


def compute_rankings_for_semester(semester):
    published_results = Result.objects.filter(semester=semester, published=True).order_by('-gpa', '-cgpa')
    department_counts = {}
    for index, result in enumerate(published_results, start=1):
        result.rank = index
        department_counts[result.student.department_id] = department_counts.get(result.student.department_id, 0) + 1
        result.department_rank = department_counts[result.student.department_id]
        result.college_rank = index
        result.save()
        Ranking.objects.update_or_create(
            student=result.student,
            semester=semester,
            rank_type='semester',
            defaults={'rank_value': result.rank},
        )


def import_csv_data(csv_file_path=None, debug=False):
    csv_file_path = csv_file_path or DEFAULT_CSV_PATH
    if not os.path.exists(csv_file_path):
        raise FileNotFoundError(f'Data file not found: {csv_file_path}')

    summary = {
        'total_rows': 0,
        'imported_rows': 0,
        'updated_rows': 0,
        'invalid_rows': [],
        'missing_columns': set(),
        'created': defaultdict(int),
        'updated': defaultdict(int),
    }

    with open(csv_file_path, newline='', encoding='utf-8-sig') as csvfile:
        reader = csv.DictReader(csvfile)
        headers = reader.fieldnames or []
        header_map = { _normalize(h): h for h in headers }

        # build lookup aliases normalized
        alias_map = {}
        for logical, variants in COLUMN_MAP.items():
            alias_map[logical] = set(_normalize(v) for v in variants)

        semester_ids = set()
        with transaction.atomic():
            for row_index, row in enumerate(reader, start=1):
                summary['total_rows'] += 1

                def get_cell(logical_key):
                    # try direct header names first
                    for h in headers:
                        if _normalize(h) in alias_map.get(logical_key, set()):
                            return (row.get(h) or '').strip()
                    # try normalized keys in row
                    for norm_h, orig_h in header_map.items():
                        if norm_h in alias_map.get(logical_key, set()):
                            return (row.get(orig_h) or '').strip()
                    # try common fallback: exact logical key
                    for orig_h in headers:
                        if _normalize(orig_h) == _normalize(logical_key):
                            return (row.get(orig_h) or '').strip()
                    return ''

                reg_no = get_cell('reg_no')
                full_name = get_cell('full_name')
                department_name = get_cell('department')
                subject_code = get_cell('subject_code') or get_cell('subject')
                subject_name = get_cell('subject_name')
                email = get_cell('email')
                semester_text = get_cell('semester')
                dob_text = get_cell('dob')
                internal_marks = parse_decimal(get_cell('internal'))
                external_marks = parse_decimal(get_cell('external'))
                total_marks = parse_decimal(get_cell('total'))
                program_type = (get_cell('program_type') or DEFAULT_PROGRAM).upper()
                if program_type not in PROGRAM_CHOICES:
                    program_type = DEFAULT_PROGRAM

                # Validate required fields
                if not (reg_no and full_name and department_name and subject_code and semester_text):
                    summary['invalid_rows'].append({'row': row_index, 'reason': 'missing required fields'})
                    # collect which logical columns are missing from headers
                    for logical in ('reg_no','full_name','department','subject_code','semester'):
                        val = get_cell(logical)
                        if not val:
                            summary['missing_columns'].add(logical)
                    continue

                # parse semester number
                try:
                    semester_number = int(re.sub(r'[^0-9]', '', semester_text))
                except Exception:
                    summary['invalid_rows'].append({'row': row_index, 'reason': 'invalid semester'})
                    continue

                # create/update department
                department_slug = slugify(department_name)
                department, dept_created = Department.objects.get_or_create(
                    slug=department_slug,
                    defaults={'name': department_name},
                )
                if dept_created:
                    summary['created']['departments'] += 1
                elif department.name != department_name:
                    department.name = department_name
                    department.save(update_fields=['name'])

                # semester
                semester, sem_created = Semester.objects.get_or_create(
                    number=semester_number,
                    defaults={'name': f'Semester {semester_number}'},
                )
                if sem_created:
                    summary['created']['semesters'] += 1

                semester_ids.add(semester.id)

                # subject
                subject, subj_created = Subject.objects.update_or_create(
                    code=subject_code,
                    defaults={
                        'name': subject_name or subject_code,
                        'department': department,
                        'semester': semester,
                        'credits': 3,
                    },
                )
                if subj_created:
                    summary['created']['subjects'] += 1
                else:
                    summary['updated']['subjects'] += 1

                # student
                student_defaults = {
                    'full_name': full_name,
                    'dob': parse_date(dob_text),
                    'email': email,
                    'department': department,
                    'semester': semester,
                    'program_type': program_type,
                    'is_active': True,
                }
                student, student_created = Student.objects.update_or_create(
                    reg_no=reg_no,
                    defaults=student_defaults,
                )
                if student_created:
                    summary['created']['students'] += 1
                    summary['imported_rows'] += 1
                else:
                    summary['updated']['students'] += 1
                    summary['updated_rows'] += 1

                # marks
                mark, mark_created = Marks.objects.update_or_create(
                    student=student,
                    subject=subject,
                    defaults={
                        'internal_marks': internal_marks,
                        'external_marks': external_marks,
                        'total': total_marks,
                    },
                )
                if mark_created:
                    summary['created']['marks'] += 1
                else:
                    summary['updated']['marks'] += 1

                # result
                result, result_created = Result.objects.get_or_create(
                    student=student,
                    semester=semester,
                    defaults={'published': True},
                )
                if result_created:
                    summary['created']['results'] += 1
                else:
                    summary['updated']['results'] += 1

                result.published = True
                result.calculate_statistics()
                result.save()

            # compute rankings after all rows processed
            for semester_id in semester_ids:
                compute_rankings_for_semester(Semester.objects.get(id=semester_id))

    # turn missing_columns set into list
    summary['missing_columns'] = sorted(list(summary['missing_columns']))
    if debug:
        print('Import summary:')
        print(f" Total rows: {summary['total_rows']}")
        print(f" Imported rows (new students): {summary['imported_rows']}")
        print(f" Updated rows: {summary['updated_rows']}")
        print(f" Created: {dict(summary['created'])}")
        print(f" Updated: {dict(summary['updated'])}")
        print(f" Missing columns: {summary['missing_columns']}")
        print(f" Invalid rows: {summary['invalid_rows']}")

    return summary


def should_auto_import():
    command_name = ' '.join(sys.argv).lower()
    forbidden = (
        'makemigrations',
        'migrate',
        'collectstatic',
        'test',
        'shell',
        'createsuperuser',
        'import_students',
    )
    return not any(token in command_name for token in forbidden)


def auto_import_if_needed():
    if not should_auto_import():
        return
    try:
        if os.path.exists(DEFAULT_CSV_PATH):
            import_csv_data(DEFAULT_CSV_PATH)
    except (OperationalError, ProgrammingError):
        return
