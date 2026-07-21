import os
import sys
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'qmc_portal.settings')

try:
    import django
    django.setup()
    print('[OK] Django setup')
    from qmc_portal.core.models import Student, Semester, Result
    from qmc_portal.core.views import generate_pdf

    student = Student.objects.first()
    print(f'[INFO] student count: {Student.objects.count()}, first: {student and student.reg_no}')
    semester = Semester.objects.first()
    print(f'[INFO] semester count: {Semester.objects.count()}, first: {semester and (semester.id, semester.name)}')
    
    if not student or not semester:
        print('[WARN] No student or semester available')
        sys.exit(0)
    
    result = Result.objects.filter(student=student, semester=semester).first()
    print(f'[INFO] result exists: {bool(result)}')
    if not result:
        print('[WARN] No result for this student+semester')
        sys.exit(0)
    
    marks_count = result.marks.count()
    print(f'[INFO] marks count: {marks_count}')
    if not result.marks.exists():
        print('[WARN] No marks for this result')
        sys.exit(0)
    
    ctx = {
        'student': student,
        'result': result,
        'marks': result.marks,
        'total_marks': sum(mark.total for mark in result.marks),
    }
    print(f'[INFO] context prepared, total_marks: {ctx["total_marks"]}')
    
    pdf_bytes = generate_pdf('Student/result_pdf.html', ctx)
    print(f'[OK] pdf_bytes type: {type(pdf_bytes)}, len: {len(pdf_bytes) if pdf_bytes else None}')

except Exception as exc:
    print(f'[ERROR] {type(exc).__name__}: {exc}')
    import traceback
    traceback.print_exc()
