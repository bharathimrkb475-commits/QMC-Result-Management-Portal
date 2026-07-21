from pathlib import Path
content = '''# Student Result Portal

This project uses `data.csv` as the primary source for student records. The backend imports those records into the Django database and uses secure student session login.

## Run Locally

1. Create and activate a Python virtual environment

```bash
python -m venv env
env\\Scripts\\activate
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Run database migrations

```bash
python manage.py migrate
```

4. Import student records from `data.csv`

```bash
python manage.py import_students --csv-file data.csv
```

5. Start the development server

```bash
python manage.py runserver
```

6. Open your browser at:

- `http://localhost:8000/` for student login
- `http://localhost:8000/login/` for student login form
- `http://localhost:8000/admin-login/` for admin login
- `http://localhost:8000/admin/` for Django admin panel

## Student Login

Students login with:
- Register Number
- Date of Birth

The system matches those credentials against imported data from `data.csv`.

## Notes

- Do not change the frontend templates, CSS, or layout.
- Only backend data loading and session authorization are required.
- Logout clears the Django session and prevents access to student pages.
- Each student can only view their own result records.
'''
Path('README.md').write_text(content, encoding='utf-8')
