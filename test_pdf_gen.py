#!/usr/bin/env python
"""Quick test of the new ReportLab PDF generator."""
import os
import sys
import io

# Force stdout to be unbuffered and line-buffered
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', line_buffering=True)
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', line_buffering=True)

print('[START] PDF Generator Test', flush=True)

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'qmc_portal.settings')

try:
    import django
    print('[1] Django setup...', flush=True)
    django.setup()
    print('[OK] Django setup complete', flush=True)
    
    from qmc_portal.core.models import Student, Semester, Result
    from qmc_portal.core.views import generate_pdf
    print('[OK] Imports complete', flush=True)
    
    student_count = Student.objects.count()
    semester_count = Semester.objects.count()
    print(f'[INFO] Database: {student_count} students, {semester_count} semesters', flush=True)
    
    student = Student.objects.first()
    semester = Semester.objects.first()
    
    if not student:
        print('[SKIP] No students in database', flush=True)
        sys.exit(0)
    if not semester:
        print('[SKIP] No semesters in database', flush=True)
        sys.exit(0)
    
    result = Result.objects.filter(student=student, semester=semester).first()
    if not result:
        print('[SKIP] No result for this student+semester', flush=True)
        sys.exit(0)
    
    marks = list(result.marks.all())
    mark_count = len(marks)
    if not marks:
        print('[SKIP] No marks for this result', flush=True)
        sys.exit(0)
    
    print(f'[INFO] Testing PDF generation: student={student.reg_no}, semester={semester.id}, marks={mark_count}', flush=True)
    student.semester = semester
    print('[INFO] Calling generate_pdf...', flush=True)
    pdf_bytes = generate_pdf(None, {
        'student': student,
        'result': result,
        'marks': marks,
        'total_marks': sum(m.total for m in marks),
    })
    print('[INFO] generate_pdf returned', flush=True)
    
    if not pdf_bytes:
        print('[FAIL] PDF generation returned None', flush=True)
        sys.exit(1)
    
    pdf_len = len(pdf_bytes)
    print(f'[SUCCESS] PDF generated: {pdf_len} bytes', flush=True)
    
    # Save to disk for manual inspection
    with open('test_result.pdf', 'wb') as f:
        f.write(pdf_bytes)
    print('[INFO] Saved to test_result.pdf', flush=True)
    print('[DONE] All tests passed', flush=True)
    
except Exception as exc:
    print(f'[ERROR] {type(exc).__name__}: {exc}', flush=True)
    import traceback
    traceback.print_exc()
    sys.exit(1)
