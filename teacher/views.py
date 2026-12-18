from datetime import timedelta
from datetime import date, datetime
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from accounts.models import Profile
from student.models import Attendance, Exam , Mark
from .models import Course, Subject, Notes, Assignment, AssignmentSubmission
from django.db.models import Q,Count
from django.db import transaction
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from django.urls import reverse

@login_required
def teacher_dashboard(request):
    profile = Profile.objects.filter(user=request.user,role='teacher').first()
    subjects=Subject.objects.filter(teacher=profile).select_related('course')
    students=Profile.objects.filter(role='student')
    context = {
        'profile': profile,
        'subjects': subjects,
        'students': students,
    }
    if profile is None:
        return redirect('login')
    return render(request,'teacher/teacher_dashboard.html', context)
@login_required
def course_details(request):
    profile = Profile.objects.filter(user=request.user, role='teacher').first()
    subjects = Subject.objects.filter(teacher=profile).select_related('course')
    semester_count=Subject.objects.values('semester').distinct().count()
    courses = Course.objects.filter(subjects__teacher=profile).distinct()
    context = {
        'profile': profile,
        'subjects': subjects,
        'subject_count': Subject.objects.filter(teacher=profile).count(),
        'semester_count': semester_count,
        'courses': courses,
    }
    return render(request, 'teacher/course_list.html', context)
@login_required
def mark_attendance(request):
    profile = Profile.objects.filter(user=request.user, role='teacher').first()
    if profile is None:
            return redirect('login')
    subjects = Subject.objects.filter(teacher=profile).select_related('course')
    source=request.POST if request.method=='POST' else request.GET
    course_id = source.get('course')
    date_str = source.get('date') or date.today().isoformat()
    try:
        selected_date=datetime.strptime(date_str, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        selected_date = timezone.now().date()
    selected_course = None
    if course_id:
        selected_course = subjects.filter(id=course_id).first()
    if request.method == 'POST':
        if selected_course is None:
            messages.error(request, "Invalid subject selection.")
            return redirect('mark_attendance')
        students_for_save=Profile.objects.filter(role='student',course=selected_course.course)
        valid_statuses = {c[0] for c in Attendance.STATUS_CHOICES}
        saved_count = 0

        for student in students_for_save:
            status = request.POST.get(f'status_{student.id}')
            if status not in valid_statuses:
                continue
            Attendance.objects.update_or_create(student=student, subject=selected_course, date=selected_date, defaults={'status': status})
            saved_count += 1
        messages.success(request, f"Attendance saved for {saved_count} students on {selected_date}.")
        return redirect( f"{request.path}?course={selected_course.id}&date={selected_date.isoformat()}")
    students = Profile.objects.none()
    already_marked = False

    if selected_course:
        students = (
            Profile.objects
            .filter(role='student', course=selected_course.course)
            .select_related('user')
            .order_by('name')
        )
        existing = {
            a.student_id: a.status
            for a in Attendance.objects.filter(
                subject=selected_course,
                date=selected_date,
            )
        }
        already_marked = bool(existing)
        for s in students:
            s.current_status = existing.get(s.id, 'present')

    context = {
        'profile':         profile,
        'subjects':        subjects,
        'students':        students,
        'selected_course': str(selected_course.id) if selected_course else '',
        'selected_date':   selected_date,
        'today':           date.today(),
        'already_marked':  already_marked,
    }
    return render(request, 'teacher/mark_attendance.html', context)
@login_required
def teacher_student_list(request):
    profile=Profile.objects.filter(user=request.user,role='teacher').first()
    if profile is None:
        return redirect('login')
    courses=Course.objects.filter(subjects__teacher=profile).distinct()
    students=Profile.objects.filter(role='student',course__in=courses).select_related('user','course').order_by('name')
    search=request.GET.get('search','').strip()
    if search:
        students=students.filter(Q(name__icontains=search)|Q(email__icontains=search)|Q(phone__icontains=search))
    selected_course=request.GET.get('course','')
    if selected_course:
        students=students.filter(course__id=selected_course)
    if request.method=='POST':
        name=request.POST.get('name')
        email=request.POST.get('email')
        password=request.POST.get('password')
        phone=request.POST.get('phone')
        dob=request.POST.get('dob')
        gender=request.POST.get('gender')
        address=request.POST.get('address')
        course_id=request.POST.get('course')
        photo=request.FILES.get('photo')
        with transaction.atomic():
            user=User.objects.create_user(username=email,email=email,password=password,first_name=name)
            course=Course.objects.get(id=course_id)
            Profile.objects.create(user=user,name=name,phone=phone,address=address,date_of_birth=dob,gender=gender,photo=photo,role='student',course=course)

    context={
        'profile': profile,
        'students': students,
        'courses': courses,
        'search': search,
        'selected_course': selected_course,
        'total_students': Profile.objects.filter(role='student',course__in=courses).count(),
    }
    return render(request,'teacher/student_list.html',context)

@login_required
def student_edit(request, student_id):
    profile = Profile.objects.filter(user=request.user, role='teacher').first()
    if profile is None:
        return redirect('login')
    student = get_object_or_404(Profile, id=student_id, role='student')
    if request.method == 'POST':
        # --- ADD: safe reads ---
        name      = (request.POST.get('name') or '').strip()
        email     = (request.POST.get('email') or '').strip()
        phone     = (request.POST.get('phone') or '').strip()
        dob_str   = (request.POST.get('date_of_birth') or '').strip()
        gender    = (request.POST.get('gender') or '').strip()
        course_id = (request.POST.get('course') or '').strip()

        # --- ADD: validation ---
        if not name:
            messages.error(request, 'Name is required.')
            return redirect('teacher_student_list')

        if not email:
            messages.error(request, 'Email is required.')
            return redirect('teacher_student_list')

        if User.objects.filter(email=email).exclude(id=student.user_id).exists():
            messages.error(request, 'Email is already in use.')
            return redirect('teacher_student_list')

        try:
            dob = datetime.strptime(dob_str, '%Y-%m-%d').date()
        except ValueError:
            messages.error(request, 'Invalid date of birth.')
            return redirect('teacher_student_list')

        if gender not in dict(Profile.GENDER_CHOICES):
            messages.error(request, 'Invalid gender.')
            return redirect('teacher_student_list')

        course = None
        if course_id:
            try:
                course = Course.objects.get(id=course_id)
            except (Course.DoesNotExist, ValueError):
                messages.error(request, 'Invalid course.')
                return redirect('teacher_student_list')

        # --- SAVE ---
        student.name          = name
        student.phone         = phone
        student.address       = request.POST.get('address') or ''
        student.date_of_birth = dob
        student.user.email    = email
        student.user.save()
        student.gender        = gender
        student.course        = course
        if 'photo' in request.FILES:
            student.photo = request.FILES['photo']
        student.save()

        messages.success(request, 'Student information updated successfully.')
        return redirect('teacher_student_list')

@login_required
def mark_entry(request):
    profile = Profile.objects.filter(user=request.user, role='teacher').first()
    if profile is None:
            return redirect('login')
    subjects = Subject.objects.filter(teacher=profile).select_related('course')
    subject_id = request.POST.get('subject') if request.method == 'POST' else request.GET.get('subject')
    selected_subject= subjects.filter(id=subject_id).first() if subject_id else None
    students = Profile.objects.none()
    if selected_subject:
        students = Profile.objects.filter(role='student', course=selected_subject.course).select_related('user').order_by('name')
    if request.method == 'POST':
        subject_id = request.POST.get('subject')
        name = request.POST.get('name')
        exam_type = request.POST.get('exam_type')
        max_marks = int(request.POST.get('max_marks'))
        passing_marks = int(request.POST.get('passing_marks'))
        exam_date= request.POST.get('exam_date')
        with transaction.atomic():
                    exam,_=Exam.objects.update_or_create(subject=selected_subject,name=name,exam_type=exam_type,defaults={'date':exam_date,'max_marks':max_marks,'passing_marks':passing_marks})
        for student in students:
            theory=request.POST.get(f'theory_{student.id}')
            practical=request.POST.get(f'practical_{student.id}')
            internal=request.POST.get(f'internal_{student.id}')
            total=request.POST.get(f'total_{student.id}')
            grade=request.POST.get(f'grade_{student.id}')   
            Mark.objects.update_or_create(exam=exam,student=student, defaults={'theory_marks':theory,'practical_marks':practical,'internal_marks':internal,'total_marks':total,'grade':grade})

               
        messages.success(request, "Marks saved successfully.")
    context = {
        'profile': profile,
        'subjects': subjects,
        'selected_subject': selected_subject,
        'students': students,
    }
    return render(request, 'teacher/mark_entry.html',context)
@login_required
def teacher_profile(request):
    profile = Profile.objects.filter(user=request.user, role='teacher').first()
    if profile is None:
        return redirect('login')
    if request.method == 'POST':
        if request.POST.get('action') == 'change_password':
            current_password = request.POST.get('current_password')
            new_password = request.POST.get('new_password')
            confirm_password = request.POST.get('confirm_password')

            if not request.user.check_password(current_password):
                messages.error(request, "Current password is incorrect.")
            elif new_password != confirm_password:
                messages.error(request, "New password and confirm password do not match.")
            else:
                request.user.set_password(new_password)
                request.user.save()
                update_session_auth_hash(request, request.user) 
                messages.success(request, "Password changed successfully.")
        else:
            profile.name = request.POST.get('name')
            profile.phone = request.POST.get('phone')
            profile.date_of_birth = request.POST.get('date_of_birth')
            profile.address = request.POST.get('address')
            if request.FILES.get('photo'):
                profile.photo = request.FILES.get('photo')
                profile.save()
                messages.success(request, "Profile updated successfully.")
    context = {
        'profile': profile,
    }
    return render(request, 'teacher/teacher_profile.html', context)



from django.utils.dateparse import parse_date

def attendance_report(request):
    profile = Profile.objects.filter(
        user=request.user,
        role='teacher'
    ).first()

    if profile is None:
        return redirect('login')

    # Get only subjects assigned to this teacher
    subjects = Subject.objects.filter(
        teacher=profile
    ).select_related('course')

    subject_id = request.GET.get('subject')
    subject = None

    if subject_id:
        subject = subjects.filter(id=subject_id).first()

    # Read optional date filters
    date_from = parse_date(request.GET.get('from', ''))
    date_to = parse_date(request.GET.get('to', ''))

    rows = []
    summary = {
        'student_count': 0,
        'classes_held': 0,
        'class_average': None,
        'low_count': 0,
    }

    low_limit = 75

    if subject:

        # Get attendance records for the selected subject
        attendance_records = Attendance.objects.filter(
            subject=subject
        )

        if date_from:
            attendance_records = attendance_records.filter(
                date__gte=date_from
            )

        if date_to:
            attendance_records = attendance_records.filter(
                date__lte=date_to
            )

        # Count distinct dates on which attendance was recorded
        classes_held = attendance_records.values(
            'date'
        ).distinct().count()

        # Get students belonging to the subject's course
        students = Profile.objects.filter(
            role='student',
            course=subject.course
        ).select_related('user').order_by('name')

        percentages = []

        for student in students:

            student_records = attendance_records.filter(
                student=student
            )

            present = student_records.filter(
                status='present'
            ).count()

            absent = student_records.filter(
                status='absent'
            ).count()

            total = present + absent

            if total > 0:
                percent = round((present / total) * 100, 2)
                percentages.append(percent)

                if percent >= 85:
                    level = 'good'
                elif percent >= low_limit:
                    level = 'warn'
                else:
                    level = 'low'
                    summary['low_count'] += 1

            else:
                percent = None
                level = 'none'

            rows.append({
                'student': student,
                'present': present,
                'absent': absent,
                'total': total,
                'percent': percent,
                'level': level,
            })

        summary['student_count'] = len(rows)
        summary['classes_held'] = classes_held

        if percentages:
            summary['class_average'] = round(
                sum(percentages) / len(percentages), 2
            )

    context = {
        'profile': profile,
        'subjects': subjects,
        'subject': subject,
        'date_from': date_from,
        'date_to': date_to,
        'rows': rows,
        'summary': summary,
        'low_limit': low_limit,
    }

    return render(
        request,
        'teacher/attendance_report.html',
        context
    )




def student_performance(request):

    # Get the logged-in teacher's profile
    profile = Profile.objects.filter(
        user=request.user,
        role='teacher'
    ).first()

    if profile is None:
        return redirect('login')

    # Only show subjects assigned to this teacher
    subjects = Subject.objects.filter(
        teacher=profile
    ).select_related('course')

    subject_id = request.GET.get('subject')
    exam_id = request.GET.get('exam')

    subject = None
    selected_exam = None
    exams = Exam.objects.none()

    rows = []

    summary = {
        'student_count': 0,
        'class_average': None,
        'pass_rate': None,
        'top_name': None,
        'top_avg': None,
        'attention': 0,
    }

    chart_data = {
        'exam_labels': [],
        'exam_values': [],
        'grade_labels': [],
        'grade_values': [],
    }

    has_charts = False

    # Check whether a valid subject was selected
    if subject_id:
        subject = subjects.filter(id=subject_id).first()

    if subject:

        exams = Exam.objects.filter(
            subject=subject
        ).order_by('date', 'id')

        # Check whether a valid exam was selected
        if exam_id:
            selected_exam = exams.filter(id=exam_id).first()

        # Get students enrolled in the subject's course
        students = Profile.objects.filter(
            role='student',
            course=subject.course
        ).select_related('user').order_by('name')

        all_marks = Mark.objects.filter(
            exam__subject=subject
        ).select_related('exam', 'student')

        # Calculate class average for each exam (for the bar chart)
        for exam in exams:
            exam_marks = all_marks.filter(exam=exam)

            percentages = []

            for mark in exam_marks:
                if exam.max_marks and exam.max_marks > 0:
                    percentage = (
                        mark.total_marks / exam.max_marks
                    ) * 100

                    percentages.append(percentage)

            if percentages:
                exam_average = round(
                    sum(percentages) / len(percentages), 2
                )

                chart_data['exam_labels'].append(exam.name)
                chart_data['exam_values'].append(exam_average)

        # Get marks for the selected exam or all exams
        if selected_exam:
            filtered_marks = all_marks.filter(exam=selected_exam)
        else:
            filtered_marks = all_marks

        # Grade distribution
        grade_counts = {}

        for mark in filtered_marks:
            if mark.grade:
                grade_counts[mark.grade] = (
                    grade_counts.get(mark.grade, 0) + 1
                )

        chart_data['grade_labels'] = list(grade_counts.keys())
        chart_data['grade_values'] = list(grade_counts.values())

        has_charts = bool(chart_data['grade_values'])

        # Calculate performance for each student
        class_averages = []
        total_passed = 0
        total_exam_results = 0

        for student in students:

            student_marks = all_marks.filter(
                student=student
            ).order_by('exam__date', 'exam__id')

            if selected_exam:
                student_marks = student_marks.filter(
                    exam=selected_exam
                )

            mark_list = list(student_marks)

            percentages = []

            for mark in mark_list:
                if mark.exam.max_marks and mark.exam.max_marks > 0:
                    percentage = (
                        mark.total_marks / mark.exam.max_marks
                    ) * 100

                    percentages.append({
                        'percentage': percentage,
                        'mark': mark,
                    })

            if percentages:

                # Average percentage across the selected exams
                average = sum(
                    item['percentage'] for item in percentages
                ) / len(percentages)

                average = round(average, 2)
                latest_item = percentages[-1]
                latest_mark = latest_item['mark']

                latest = round(latest_item['percentage'], 2)
                grade = latest_mark.grade

                # Number of exams passed
                passed = 0

                for item in percentages:
                    mark = item['mark']

                    if mark.total_marks >= mark.exam.passing_marks:
                        passed += 1

                exam_count = len(percentages)

                total_passed += passed
                total_exam_results += exam_count
                class_averages.append(average)

                # Trend: latest exam compared with previous exam
                trend = None

                if not selected_exam and len(percentages) >= 2:
                    trend = round(
                        percentages[-1]['percentage']
                        - percentages[-2]['percentage'],
                        2
                    )

                # Performance level
                if average >= 85:
                    level = 'good'
                    status = 'Excellent'
                elif average >= 75:
                    level = 'warn'
                    status = 'Average'
                else:
                    level = 'low'
                    status = 'Needs Attention'

                avg_int = max(0, min(100, round(average)))

            else:
                average = None
                latest = None
                grade = None
                passed = 0
                exam_count = 0
                trend = None
                level = 'none'
                status = 'No Marks'
                avg_int = 0

            # Calculate attendance percentage for this student
            attendance_records = Attendance.objects.filter(
                student=student,
                subject=subject
            )

            present = attendance_records.filter(
                status='present'
            ).count()

            absent = attendance_records.filter(
                status='absent'
            ).count()

            attendance_total = present + absent

            if attendance_total > 0:
                attendance_percentage = round(
                    (present / attendance_total) * 100, 2
                )
            else:
                attendance_percentage = None

            # Count students who need attention
            if (
                (average is not None and average < 75)
                or (
                    attendance_percentage is not None
                    and attendance_percentage < 75
                )
            ):
                summary['attention'] += 1

            rows.append({
                'student': student,
                'avg': average,
                'avg_int': avg_int,
                'latest': latest,
                'grade': grade,
                'trend': trend,
                'passed': passed,
                'exams': exam_count,
                'attendance': attendance_percentage,
                'level': level,
                'status': status,
            })

        # Rank students by average marks
        rows.sort(
            key=lambda row: (
                row['avg'] is not None,
                row['avg'] if row['avg'] is not None else -1
            ),
            reverse=True
        )

        for index, row in enumerate(rows, start=1):
            row['rank'] = index if row['avg'] is not None else None

        # Summary calculations
        summary['student_count'] = len(rows)

        if class_averages:
            summary['class_average'] = round(
                sum(class_averages) / len(class_averages), 2
            )

            top_student = next(
                (row for row in rows if row['avg'] is not None),
                None
            )

            if top_student:
                summary['top_name'] = top_student['student'].name
                summary['top_avg'] = top_student['avg']

        if total_exam_results > 0:
            summary['pass_rate'] = round(
                (total_passed / total_exam_results) * 100, 2
            )

    context = {
        'profile': profile,
        'subjects': subjects,
        'subject': subject,
        'exams': exams,
        'selected_exam': selected_exam,
        'rows': rows,
        'summary': summary,
        'chart_data': chart_data,
        'has_charts': has_charts,
    }

    return render(
        request,
        'teacher/student_performance.html',
        context
    )


def upload_notes(request):

    profile = Profile.objects.filter(
        user=request.user,
        role='teacher'
    ).first()

    if profile is None:
        return redirect('login')

    subjects = Subject.objects.filter(
        teacher=profile
    ).select_related('course')

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        subject_id = request.POST.get('subject')
        uploaded_file = request.FILES.get('file')

        subject = subjects.filter(id=subject_id).first()

        if not subject:
            messages.error(request, 'Please select a valid subject.')

        elif not title or not uploaded_file:
            messages.error(request, 'Title and file are required.')

        elif uploaded_file.size > 10 * 1024 * 1024:
            messages.error(request, 'File size must not exceed 10 MB.')

        elif uploaded_file.name.lower().endswith(
            ('.pdf', '.doc', '.docx', '.ppt', '.pptx')
        ) is False:
            messages.error(request, 'Only PDF, DOC, DOCX, PPT and PPTX files are allowed.')

        else:
            Notes.objects.create(
                title=title,
                description=description,
                subject=subject,
                file=uploaded_file,
                uploaded_by=profile
            )

            messages.success(request, 'Notes uploaded successfully!')
            if request.POST.get('from_manage') == '1':
                return redirect('manage_notes')

            return redirect('upload_notes')

    context = {
        'profile': profile,
        'subjects': subjects,
    }

    return redirect
def manage_notes(request):

    profile = Profile.objects.filter(
        user=request.user,
        role='teacher'
    ).first()

    if profile is None:
        return redirect('login')

    notes = Notes.objects.filter(
        uploaded_by=profile
    ).select_related(
        'subject', 'subject__course'
    ).order_by('-uploaded_at')

    subjects = Subject.objects.filter(
        teacher=profile
    ).select_related('course')

    context = {
        'profile': profile,
        'notes': notes,
        'subjects': subjects,
    }

    return render(
        request,
        'teacher/manage_notes.html',
        context
    )
def delete_notes(request, note_id):

    profile = Profile.objects.filter(
        user=request.user,
        role='teacher'
    ).first()

    if profile is None:
        return redirect('login')

    if request.method == 'POST':
        note = Notes.objects.filter(
            id=note_id,
            uploaded_by=profile
        ).first()

        if note:
            note.file.delete(save=False)
            note.delete()
            messages.success(request, 'Notes deleted successfully.')
        else:
            messages.error(request, 'Notes not found.')

    return redirect('manage_notes')

def manage_assignments(request):

    profile = Profile.objects.filter(
        user=request.user,
        role='teacher'
    ).first()

    if profile is None:
        return redirect('login')

    # Get subjects assigned to this teacher
    subjects = Subject.objects.filter(
        teacher=profile
    ).select_related('course')

    # Handle assignment creation
    if request.method == 'POST':

        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        subject_id = request.POST.get('subject')
        due_date = parse_date(request.POST.get('due_date', ''))
        attachment = request.FILES.get('attachment')

        subject = Subject.objects.filter(
            id=subject_id,
            teacher=profile
        ).first()

        error = None

        if not title:
            error = 'Please enter the assignment title.'

        elif not description:
            error = 'Please enter assignment instructions.'

        elif not subject:
            error = 'Please select a valid subject.'

        elif not due_date:
            error = 'Please select a valid due date.'

        elif due_date < timezone.localdate():
            error = 'Due date cannot be in the past.'

        elif attachment and not attachment.name.lower().endswith('.pdf'):
            error = 'Only PDF files are allowed.'

        elif attachment and attachment.size > 10 * 1024 * 1024:
            error = 'File size must not exceed 10 MB.'

        if error:
            messages.error(request, error)

            # Keep the modal open after validation failure
            assignments = Assignment.objects.filter(
                created_by=profile
            ).select_related(
                'subject',
                'subject__course'
            ).order_by('due_date')

            today = timezone.localdate()
            next_week = today + timedelta(days=7)

            for a in assignments:
                if a.due_date < today:
                    a.state = 'overdue'
                    a.level = 'low'
                    a.label = 'Overdue'
                elif a.due_date == today:
                    a.state = 'active'
                    a.level = 'warn'
                    a.label = 'Due today'
                else:
                    a.state = 'active'
                    a.level = 'good'
                    a.label = 'Upcoming'

            context = {
                'profile': profile,
                'subjects': subjects,
                'assignments': assignments,
                'open_modal': True,
                'stats': {
                    'total': assignments.count(),
                    'active': assignments.filter(
                        due_date__gte=today
                    ).count(),
                    'this_week': assignments.filter(
                        due_date__gte=today,
                        due_date__lte=next_week
                    ).count(),
                    'overdue': assignments.filter(
                        due_date__lt=today
                    ).count(),
                }
            }

            return render(
                request,
                'teacher/manage_assignments.html',
                context
            )

        # Save assignment
        Assignment.objects.create(
            title=title,
            description=description,
            subject=subject,
            due_date=due_date,
            attachment=attachment,
            created_by=profile
        )

        messages.success(
            request,
            'Assignment added successfully!'
        )

        return redirect('manage_assignments')

    # Get teacher assignments
    assignments = Assignment.objects.filter(
        created_by=profile
    ).select_related(
        'subject',
        'subject__course'
    ).order_by('due_date')

    today = timezone.localdate()
    next_week = today + timedelta(days=7)

    # Calculate statistics
    total = assignments.count()

    active = assignments.filter(
        due_date__gte=today
    ).count()

    overdue = assignments.filter(
        due_date__lt=today
    ).count()

    this_week = assignments.filter(
        due_date__gte=today,
        due_date__lte=next_week
    ).count()

    # Add status information for HTML
    for a in assignments:

        if a.due_date < today:
            a.state = 'overdue'
            a.level = 'low'
            a.label = 'Overdue'

        elif a.due_date == today:
            a.state = 'active'
            a.level = 'warn'
            a.label = 'Due today'

        else:
            a.state = 'active'
            a.level = 'good'
            a.label = 'Upcoming'

    context = {
        'profile': profile,
        'subjects': subjects,
        'assignments': assignments,
        'stats': {
            'total': total,
            'active': active,
            'this_week': this_week,
            'overdue': overdue,
        }
    }

    return render(
        request,
        'teacher/manage_assignments.html',
        context
    )


# DELETE ASSIGNMENT
def delete_assignment(request, assignment_id):

    profile = Profile.objects.filter(
        user=request.user,
        role='teacher'
    ).first()

    if profile is None:
        return redirect('login')

    if request.method == 'POST':

        assignment = Assignment.objects.filter(
            id=assignment_id,
            created_by=profile
        ).first()

        if assignment:
            assignment.delete()

            messages.success(
                request,
                'Assignment deleted successfully!'
            )

        else:
            messages.error(
                request,
                'Assignment not found.'
            )

    return redirect('manage_assignments')
def logout_view(request):
    from django.contrib.auth import logout
    logout(request)
    return redirect('login')