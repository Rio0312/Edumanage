from django.shortcuts import render,redirect
from .models import Profile
from django.contrib import messages 
from django.db import transaction
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.http import HttpResponse, HttpResponseForbidden
from openpyxl import load_workbook
from datetime import datetime, date
# Create your views here.
def register(request):
     if request.method=='POST':
        name=request.POST['sname']
        email=request.POST['email']
        password=request.POST['password']
        confirm_password=request.POST['confirm_password']
        number=request.POST['number']
        address=request.POST['address']
        dob=request.POST['dob']
        photo=request.FILES['photo']
        gender=request.POST['gender']
        with transaction.atomic():
            user=User.objects.create_user(username=email,email=email,password=password,first_name=name)
            Profile.objects.create(user=user,name=name,phone=number,address=address,date_of_birth=dob,gender=gender,photo=photo,role='student')
        messages.success(request,'Registration Successful')
        return redirect('login')
     return render(request,'accounts/register.html')

def login(request):
    if request.method=='POST':
        email=request.POST['username']
        password=request.POST['password']
        user_obj=User.objects.filter(username=email).first()
        if user_obj:
            user=authenticate(username=user_obj.username,password=password)
        else:
            user=None
        if user is not None:
            if user.profile.role=='teacher':
                auth_login(request,user)
                return redirect('teacher_dashboard')
            elif user.profile.role=='student':
                auth_login(request,user)
                return redirect('student_dashboard')
            else:
                messages.error(request,'No user found ')
    return render(request,'accounts/login.html')


def bulk_register_students(request):

    # Only administrators can access this feature
    if not request.user.is_authenticated:
        return redirect('login')

    if not request.user.is_superuser:
        return HttpResponseForbidden("Access denied.")

    if request.method == 'POST':

        excel_file = request.FILES.get('excel_file')

        if not excel_file:
            messages.error(request, 'Please select an Excel file.')
            return redirect('bulk_register_students')

        if not excel_file.name.lower().endswith('.xlsx'):
            messages.error(request, 'Please upload an .xlsx file.')
            return redirect('bulk_register_students')

        if excel_file.size > 5 * 1024 * 1024:
            messages.error(request, 'File size must be below 5 MB.')
            return redirect('bulk_register_students')

        try:
            workbook = load_workbook(
                excel_file,
                read_only=True,
                data_only=True
            )

            sheet = workbook.active
            rows = sheet.iter_rows(values_only=True)

            headers = next(rows, None)

            if not headers:
                messages.error(request, 'Excel file is empty.')
                workbook.close()
                return redirect('bulk_register_students')

            headers = [
                str(h).strip().lower() if h is not None else ''
                for h in headers
            ]

            required_columns = [
                'name', 'email', 'password', 'phone',
                'address', 'date_of_birth', 'gender'
            ]

            if not all(col in headers for col in required_columns):
                messages.error(
                    request,
                    'Please use the required Excel column headings.'
                )
                workbook.close()
                return redirect('bulk_register_students')

            success_count = 0
            errors = []

            for row_number, row in enumerate(rows, start=2):

                if not any(value is not None for value in row):
                    continue

                try:
                    data = dict(zip(headers, row))

                    name = str(data.get('name') or '').strip()
                    email = str(data.get('email') or '').strip().lower()
                    password = str(data.get('password') or '').strip()
                    phone = str(data.get('phone') or '').strip()
                    address = str(data.get('address') or '').strip()
                    gender = str(data.get('gender') or 'male').strip().lower()

                    dob_value = data.get('date_of_birth')

                    if not all([name, email, password, phone, dob_value]):
                        raise ValueError('Required details are missing.')

                    if User.objects.filter(username=email).exists():
                        raise ValueError('Email is already registered.')

                    if User.objects.filter(email=email).exists():
                        raise ValueError('Email is already in use.')

                    if gender not in ['male', 'female', 'other']:
                        raise ValueError('Invalid gender.')

                    if isinstance(dob_value, datetime):
                        dob = dob_value.date()
                    elif isinstance(dob_value, date):
                        dob = dob_value
                    else:
                        dob = datetime.strptime(
                            str(dob_value).strip(), '%Y-%m-%d'
                        ).date()

                    with transaction.atomic():

                        user = User.objects.create_user(
                            username=email,
                            email=email,
                            password=password,
                            first_name=name
                        )

                        Profile.objects.create(
                            user=user,
                            name=name,
                            phone=phone,
                            address=address,
                            date_of_birth=dob,
                            gender=gender,
                            role='student'
                        )

                    success_count += 1

                except (ValueError, TypeError) as e:
                    errors.append(f'Row {row_number}: {e}')

            workbook.close()

            return render(
                request,
                'accounts/bulk_register.html',
                {
                    'success_count': success_count,
                    'errors': errors,
                    'completed': True
                }
            )

        except Exception:
            messages.error(
                request,
                'Unable to read the Excel file. Please check the file format.'
            )
            return redirect('bulk_register_students')

    return render(request, 'accounts/bulk_register.html')
