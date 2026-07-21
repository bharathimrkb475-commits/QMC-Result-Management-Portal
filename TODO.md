# TODO - Student Result Portal Fixes

- [ ] Create edit plan (scan login buttons, routing/nav active state, download route/view/template, print template/CSS)
- [ ] Update student login home header: rename to “Student Login”, add “Admin Login” button redirecting to /admin
- [ ] Fix student routing: make `student_details.html` the “Dashboard” page; ensure after login students land on dashboard and nav “Dashboard” points there and is highlighted
- [ ] Fix download functionality: validate `download_pdf` view/template/URL/links; ensure browser download works (Content-Disposition, correct query params)
- [ ] Fix print functionality: ensure print mode hides navigation/controls and shows only result content; improve @media print styling and remove JS print button from printed output if needed
- [ ] General UI/UX polish: small responsiveness/alignment fixes without redesign
- [ ] Run Django checks/tests (at least `python manage.py check`) and confirm flows
- [ ] Provide final report: list of modified files + explanation + verification

