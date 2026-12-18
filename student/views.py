from collections import defaultdict
from django.db.models import Count ,Q
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from accounts.models import Profile
from teacher.models import Subject,Notes,Assignment,AssignmentSubmission
from .models import Exam, Mark,Attendance
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.utils import timezone


@login_required
def dashboard(request):
    profile = Profile.objects.filter(user=request.user).first()
    if profile is None or profile.role!='student':
        return redirect('login')
    records=Attendance.objects.filter(student=profile)
    total_classes =records.count()
    total_present=records.filter(status='present').count()
    overall_percentage = round((total_present / total_classes * 100)) if total_classes > 0 else 0
    subjects=profile.course.subjects.all() if profile.course else []
    attendance = []
    if profile.course:
        rows = subjects.annotate(
            total=Count('attendances_records', filter=Q(attendances_records__student=profile)),
            present=Count('attendances_records',
                          filter=Q(attendances_records__student=profile,
                                   attendances_records__status='present')),
        )
        for s in rows:
            if s.total == 0:
                continue                      # no classes marked yet for this subject
            percent = round(s.present / s.total * 100)

            if percent >= 85:
                fill, color = 'fill-green', '#48bb78'
            elif percent >= 75:
                fill, color = 'fill-orange', '#ff6b35'
            else:
                fill, color = 'fill-red', '#f56565'

            attendance.append({
                'name': s.name,
                'percent': percent,
                'present': s.present,
                'total': s.total,
                'fill': fill,
                'color': color,
            })
    context={
        'profile': profile,
        'overall_percentage': overall_percentage,
          'subjects': subjects,
          'attendance': attendance,
    }
    return render(request,'student/student_dashboard.html',context)

def my_subjects(request):
    profile = Profile.objects.filter(user=request.user).first()
    if profile is None:
        return redirect('login')
    subjects = Subject.objects.none()
    if profile.course:
        subjects = Subject.objects.filter(course=profile.course).select_related('teacher')
    marks=Mark.objects.filter(student=profile).select_related('exam','exam__subject')
    for subject in subjects:
        mark=marks.filter(exam__subject=subject).order_by('-exam__date').first()
        subject.grade=mark.grade if mark else None
        subject.total_mark=mark.total_marks if mark else None
    context = {
        'profile': profile,
        'subjects': subjects,
    }
    return render(request, 'student/my_subjects.html', context)

def student_grades(request):
    profile = Profile.objects.filter(user=request.user, role='student').first()
    if profile is None:
        return redirect('login')
    marks= Mark.objects.filter(student=profile).select_related('exam', 'exam__subject').order_by('exam__date')
    grouped_marks = defaultdict(list)
    for mark in marks:
        max_marks=mark.exam.max_marks
        mark.percentage=round(mark.total_marks/max_marks *100) if max_marks else 0
        grouped_marks[mark.exam.name].append(mark)
        print("SETTING PERCENTAGE:", mark.total_marks, max_marks, mark.percentage)
    
    context = {
        'profile': profile,
        'grouped_marks': dict(grouped_marks),
    }
    return render(request, 'student/grades.html', context)

def student_attendance(request):
    profile = Profile.objects.filter(user=request.user, role='student').first()
    if profile is None:
            return redirect('login')
    records=Attendance.objects.filter(student=profile).select_related('subject').order_by('-date')
    subject_stats=[]
    if profile.course:
        subjects=Subject.objects.filter(course=profile.course)
        for subject in subjects:
            sub_records=records.filter(subject=subject)
            total_days=sub_records.count()
            present_days=sub_records.filter(status='present').count()
            percentage= round((present_days/total_days*100)) if total_days > 0 else 0

            subject_stats.append({
                 'subject_name': subject.name,
                'subject_code': subject.code,
                'total_days': total_days,
                'present_days': present_days,
                'absent_days': total_days - present_days,
                'percentage': percentage,
                'status': 'good' if percentage >= 75 else 'warning',
                'color': '#48bb78' if percentage >= 75 else ('#f59e0b' if percentage >= 50 else '#e53e3e')
            })
    total_classes =records.count()
    total_present=records.filter(status='present').count()
    overall_percentage = round((total_present / total_classes * 100)) if total_classes > 0 else 0
    context={
        'profile' : profile,
        'records': records[:30], # Show the last 30 records in the log
        'subject_stats': subject_stats,
        'overall_percentage': overall_percentage,
        'total_classes': total_classes,
        'total_present': total_present,
    }
    return render(request,'student/attendance.html',context)

def my_profile(request):
    profile=Profile.objects.filter(user=request.user,role='student').first()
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
    

    context={
        'profile':profile,
    }
    return render(request,'student/my_profile.html',context)

from collections import defaultdict

from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count, ExpressionWrapper, F, FloatField, Q
from django.shortcuts import render, redirect

from accounts.models import Profile
from .models import Attendance, Mark          # adjust the import path to where your models live


def status_for(percent):
    if percent >= 75:
        return 'Excellent', 'good'
    if percent >= 60:
        return 'Good', 'good'
    if percent >= 40:
        return 'Average', 'avg'
    return 'Needs attention', 'low'



def analysis(request):
    profile = Profile.objects.filter(user=request.user, role='student').first()
    if profile is None:
        return redirect('login')

    marks = list(
        Mark.objects
        .filter(student=profile, exam__max_marks__gt=0)
        .select_related('exam', 'exam__subject')
        .order_by('exam__date', 'exam__subject__name')
    )

    if not marks:
        return render(request, 'student/analysis.html', {'profile': profile, 'has_data': False})

    # ---- percentage and pass/fail for every mark ----
    for m in marks:
        m.percent = round(m.total_marks / m.exam.max_marks * 100, 1)
        m.passed = m.total_marks >= m.exam.passing_marks

    # ---- overall ----
    obtained = sum(m.total_marks for m in marks)
    maximum = sum(m.exam.max_marks for m in marks)
    overall = round(obtained / maximum * 100, 1)
    passed_count = sum(1 for m in marks if m.passed)
    failed_count = len(marks) - passed_count

    # ---- attendance per subject (one query) ----
    att_rows = (
        Attendance.objects.filter(student=profile)
        .values('subject_id')
        .annotate(total=Count('id'), present=Count('id', filter=Q(status='present')))
    )
    attendance = {r['subject_id']: round(r['present'] / r['total'] * 100) for r in att_rows if r['total']}
    att_total = sum(r['total'] for r in att_rows)
    att_present = sum(r['present'] for r in att_rows)
    overall_attendance = round(att_present / att_total * 100) if att_total else None

    # ---- class average per subject (only an average, no other student's data) ----
    subject_ids = {m.exam.subject_id for m in marks}
    pct_expr = ExpressionWrapper(F('total_marks') * 100.0 / F('exam__max_marks'), output_field=FloatField())
    class_rows = (
        Mark.objects.filter(exam__subject_id__in=subject_ids, exam__max_marks__gt=0)
        .values('exam__subject_id')
        .annotate(avg=Avg(pct_expr))
    )
    class_avg = {r['exam__subject_id']: round(r['avg'], 1) for r in class_rows}

    # ---- subject-wise rows ----
    by_subject = defaultdict(list)
    for m in marks:
        by_subject[m.exam.subject].append(m)

    subject_rows = []
    for subject, items in by_subject.items():
        avg = round(sum(i.percent for i in items) / len(items), 1)
        latest = items[-1].percent
        change = round(latest - items[-2].percent, 1) if len(items) >= 2 else None
        status, status_class = status_for(avg)
        c_avg = class_avg.get(subject.id)
        subject_rows.append({
            'name': subject.name,
            'exams': len(items),
            'avg': avg,
            'avg_int': round(avg),
            'latest': latest,
            'change': change,
            'status': status,
            'status_class': status_class,
            'attendance': attendance.get(subject.id),
            'class_avg': c_avg,
            'vs_class': round(avg - c_avg, 1) if c_avg is not None else None,
        })
    subject_rows.sort(key=lambda r: r['avg'], reverse=True)

    # ---- trend: average percentage per exam name, in date order ----
    by_exam = defaultdict(list)
    exam_date = {}
    for m in marks:
        by_exam[m.exam.name].append(m.percent)
        exam_date[m.exam.name] = min(exam_date.get(m.exam.name, m.exam.date), m.exam.date)
    trend = sorted(by_exam.items(), key=lambda kv: exam_date[kv[0]])
    trend_labels = [name for name, _ in trend]
    trend_values = [round(sum(v) / len(v), 1) for _, v in trend]

    # ---- grade distribution ----
    grade_labels = ['A', 'B', 'C', 'D', 'F']
    grade_values = [sum(1 for m in marks if m.grade == g) for g in grade_labels]

    # ---- insights (plain sentences) ----
    insights = []
    best, worst = subject_rows[0], subject_rows[-1]
    insights.append(f"Your strongest subject is {best['name']} with an average of {best['avg']}%.")
    if len(subject_rows) > 1 and worst['avg'] < 60:
        insights.append(f"{worst['name']} needs the most attention at {worst['avg']}%.")
    if len(trend_values) >= 2:
        diff = round(trend_values[-1] - trend_values[-2], 1)
        if diff > 0:
            insights.append(f"Your average rose by {diff} points in {trend_labels[-1]} compared with {trend_labels[-2]}.")
        elif diff < 0:
            insights.append(f"Your average dropped by {abs(diff)} points in {trend_labels[-1]} compared with {trend_labels[-2]}.")
    if failed_count:
        insights.append(f"You are below the passing marks in {failed_count} exam result(s).")
    for r in subject_rows:
        if r['attendance'] is not None and r['attendance'] < 75:
            insights.append(f"Attendance in {r['name']} is {r['attendance']}%. Low attendance often affects marks.")

    chart_data = {
        'trend_labels': trend_labels,
        'trend_values': trend_values,
        'subject_labels': [r['name'] for r in subject_rows],
        'subject_values': [r['avg'] for r in subject_rows],
        'class_values': [r['class_avg'] for r in subject_rows],
        'grade_labels': grade_labels,
        'grade_values': grade_values,
    }
    context={
         'profile': profile,
                'has_data': True,
                'overall': overall,
                'overall_int': round(overall),
                'overall_status': status_for(overall)[0],
                'passed_count': passed_count,
                'failed_count': failed_count,
                'total_results': len(marks),
                'overall_attendance': overall_attendance,
                'best': best,
                'worst': worst,
                'subject_rows': subject_rows,
                'insights': insights,
                'chart_data': chart_data,
    }
    return render(request, 'student/analysis.html',context)


def report_card(request):
    profile=Profile.objects.filter(user=request.user,role='student').first()
    if profile is None:
        return redirect('login')
    all_exams=collect_report_data(profile)
    exam_names=[e['name'] for e in all_exams]
    selected_exam=request.GET.get('exam','')
    if selected_exam in exam_names:
        exams=[e for e in all_exams if e['name']==selected_exam]
    else:
        selected_exam=''
        exams=all_exams
    total_obtained=sum(e['obtained'] for e in exams)
    total_maximum=sum(e['maximum'] for e in exams)
    context={
        'profile': profile,
        'exams': exams,
        'exam_names': exam_names,
        'selected_exam': selected_exam,
        'total_obtained': total_obtained,
        'total_maximum': total_maximum,
        'overall_percent': round(total_obtained / total_maximum * 100, 1) if total_maximum else 0,
        'result_count': sum(len(e['rows']) for e in exams),
        'pass_count': sum(1 for e in exams for r in e['rows'] if r['passed']),
    }
    return render(request,'student/reportcard.html',context)

def collect_report_data(profile,exam_name=None):
    qs=Mark.objects.filter(student=profile,exam__max_marks__gt=0).select_related('exam','exam__subject').order_by('exam__date','exam__subject__name')
    print("MARKS FOUND:", [(m.exam.name, m.exam.max_marks, m.exam.passing_marks) for m in qs])
    if exam_name:
        qs=qs.filter(exam__name=exam_name)
    group=defaultdict(list)
    for m in qs:
        group[m.exam.name].append(m)
    exams=[]
    for name,items in group.items():
        rows=[{
            'subject': m.exam.subject.name,
            'theory': m.theory_marks,
            'practical': m.practical_marks,
            'internal': m.internal_marks,
            'total': m.total_marks,
            'max': m.exam.max_marks,
            'grade': m.grade or '-',
            'passed': m.total_marks >= m.exam.passing_marks,
        } for m in items]

        obtained=sum(r['total'] for r in rows)
        maximum=sum(r['max'] for r in rows)
        exams.append({
            'name': name,
            'date': min(m.exam.date for m in items),
            'rows': rows,
            'obtained': obtained,
            'maximum': maximum,
            'percent': round(obtained / maximum * 100, 1),
        })
    exams.sort(key=lambda e : e['date'])
    return exams

def student_notes(request):

    profile = Profile.objects.filter(
        user=request.user,
        role='student'
    ).first()

    if profile is None:
        return redirect('login')

    notes = Notes.objects.filter(
        subject__course=profile.course
    ).select_related(
        'subject', 'uploaded_by'
    ).order_by('-uploaded_at')

    context = {
        'profile': profile,
        'notes': notes,
    }

    return render(
        request,
        'student/student_notes.html',
        context
    )

def student_assignments(request):

    profile = Profile.objects.filter(
        user=request.user,
        role='student'
    ).first()

    if profile is None:
        return redirect('login')

    # Get assignments for the student's course
    assignments = Assignment.objects.filter(
        subject__course=profile.course
    ).select_related(
        'subject', 'created_by'
    ).order_by('-created_at') if profile.course else Assignment.objects.none()

    # Handle PDF submission
    if request.method == 'POST':

        assignment_id = request.POST.get('assignment_id')
        answer_file = request.FILES.get('answer_file')

        assignment = assignments.filter(id=assignment_id).first()

        if assignment is None:
            messages.error(request, "Invalid assignment.")
            return redirect('student_assignments')

        if assignment.due_date < timezone.localdate():
            messages.error(request, "The submission deadline has passed.")

        elif not answer_file:
            messages.error(request, "Please select a PDF file.")

        elif not answer_file.name.lower().endswith('.pdf'):
            messages.error(request, "Only PDF files are allowed.")

        elif answer_file.size > 10 * 1024 * 1024:
            messages.error(request, "File size must not exceed 10 MB.")

        else:
            submission, created = AssignmentSubmission.objects.get_or_create(
                assignment=assignment,
                student=profile,
                defaults={'answer_file': answer_file}
            )

            if not created:
                submission.answer_file = answer_file
                submission.save()

            messages.success(request, "Assignment submitted successfully.")

        return redirect('student_assignments')

    # Attach each student's submission to its assignment
    for assignment in assignments:
        assignment.student_submission = assignment.submissions.filter(
            student=profile
        ).first()

    context = {
        'profile': profile,
        'assignments': assignments,
    }

    return render(request, 'student/student_assignments.html', context)
def logout_view(request):
    from django.contrib.auth import logout
    if request.method == 'POST':
        logout(request)
    return redirect('login')