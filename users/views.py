from django.shortcuts import render, get_object_or_404
from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.db.models import Q, Count
from datetime import date, datetime, timedelta
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
import json
from attendance.models import Session, Attendance, Subject
from .models import Faculty
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from datetime import datetime, timedelta
from attendance.models import Attendance,Session

from .serializers import (
    LoginSerializer, UserProfileSerializer,
    # CourseSerializer, AttendanceSessionSerializer, AttendanceSerializer,
    # AttendanceMarkSerializer
)
from .models import Course, AttendanceSession, UserImage

User = get_user_model()

# Authentication Views
# @api_view(['POST'])
# @permission_classes([AllowAny])
# def register_user(request):
#     """Simple registration view without complex serializer"""
#     try:
#         # Get data from request - note the correct field names
#         first_name = request.data.get('firstName', '')  # matches frontend
#         last_name = request.data.get('lastName', '')    # matches frontend
#         username = request.data.get('userName', '')     # matches frontend (was wrong)
#         email = request.data.get('email', '')
#         password = request.data.get('password', '')
#         password2 = request.data.get('password2', '')   # Add password2
#         admin = request.data.get('admin', False)
#         mobile_no = request.data.get('phoneNo', '')     # matches frontend
#         faculty = request.data.get('faculty', '')
        
#         print("Received data:", request.data)
#         print("Files:", request.FILES)
        
#         # Basic validation
#         if not all([first_name, last_name, username, email, password]):
#             return Response({
#                 "error": "All required fields must be provided"
#             }, status=status.HTTP_400_BAD_REQUEST)
        
#         if password != password2:
#             return Response({
#                 "error": "Passwords do not match"
#             }, status=status.HTTP_400_BAD_REQUEST)
        
#         # Rest of your existing validation code...
        
#         # Create user
#         user = User.objects.create_user(
#             username=username,
#             email=email,
#             password=password,
#             first_name=first_name,
#             last_name=last_name,
#             role='admin' if admin else 'student',
#             mobile_no=mobile_no,
#             faculty=faculty
#         )
        
#         # Handle images with correct field name
#         image_files = request.FILES.getlist("images")  # This matches FormData key
#         for img_file in image_files:
#             UserImage.objects.create(
#                 user=user,
#                 image=img_file,
#                 name=img_file.name
#             )
        
#         return Response({
#             "message": "User registered successfully",
#             "user": {
#                 "id": user.id,
#                 "username": user.username,
#                 "email": user.email,
#                 "name": f"{user.first_name} {user.last_name}".strip(),
#                 "role": user.role,
#                 "images_count": len(image_files)
#             }
#         }, status=status.HTTP_201_CREATED)
        
#     except Exception as e:
#         return Response({
#             "error": f"Registration failed: {str(e)}"
#         }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    """User registration with image upload support"""
    try:
        # Get data from request with correct field names
        first_name = request.data.get('firstName', '').strip()
        last_name = request.data.get('lastName', '').strip()
        username = request.data.get('userName', '').strip()
        email = request.data.get('email', '').strip()
        password = request.data.get('password', '')
        password2 = request.data.get('password2', '')
        admin = request.data.get('admin', 'false').lower() == 'true'
        mobile_no = request.data.get('phoneNo', '').strip()
        faculty_id = request.data.get('faculty', '').strip()  # Now expecting faculty ID
        gender = request.data.get('gender', '').strip()
        
        print("=== Registration Debug Info ===")
        print("Received data keys:", list(request.data.keys()))
        print("Received files:", list(request.FILES.keys()))
        print("First name:", first_name)
        print("Last name:", last_name)
        print("Username:", username)
        print("Email:", email)
        print("Admin:", admin)
        print("Mobile:", mobile_no)
        print("Faculty ID:", faculty_id)
        print("Gender:", gender)
        
        # Basic validation
        required_fields = {
            'firstName': first_name,
            'lastName': last_name,
            'userName': username,
            'email': email,
            'password': password,
            'faculty': faculty_id,
            'gender': gender
        }
        
        missing_fields = [field for field, value in required_fields.items() if not value]
        if missing_fields:
            return Response({
                "error": f"Missing required fields: {', '.join(missing_fields)}"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Password validation
        if password != password2:
            return Response({
                "error": "Passwords do not match"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            validate_password(password)
        except ValidationError as e:
            return Response({
                "error": f"Password validation failed: {'; '.join(e.messages)}"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if username/email already exists
        if User.objects.filter(username=username).exists():
            return Response({
                "error": "Username already exists"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if User.objects.filter(email=email).exists():
            return Response({
                "error": "Email already exists"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate faculty exists
        try:
            faculty = Faculty.objects.get(id=faculty_id)
        except Faculty.DoesNotExist:
            return Response({
                "error": "Invalid faculty ID. Faculty does not exist."
            }, status=status.HTTP_400_BAD_REQUEST)
        except ValueError:
            return Response({
                "error": "Invalid faculty ID format. Must be a number."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            role='admin' if admin else 'student',
            mobile_no=mobile_no,
            faculty=faculty  # Now passing Faculty object instead of string
        )
        
        # Handle profile images
        image_files = request.FILES.getlist("images")
        print(f"Processing {len(image_files)} image files")
        
        saved_images = []
        for i, img_file in enumerate(image_files):
            try:
                # Create UserImage instance
                user_image = UserImage.objects.create(
                    user=user,
                    image=img_file,
                    name=img_file.name or f"Profile Image {i+1}"
                )
                saved_images.append({
                    'id': user_image.id,
                    'name': user_image.name,
                    'url': user_image.image.url if user_image.image else None
                })
                print(f"Saved image: {user_image.name}")
            except Exception as img_error:
                print(f"Error saving image {i+1}: {str(img_error)}")
        
        return Response({
            "message": "User registered successfully",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "name": f"{user.first_name} {user.last_name}".strip(),
                "role": user.role,
                "faculty": {
                    "id": user.faculty.id,
                    "name": user.faculty.name,
                    "code": user.faculty.code
                } if user.faculty else None,
                "mobile_no": user.mobile_no,
                "images": saved_images
            }
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        print(f"Registration error: {str(e)}")
        return Response({
            "error": f"Registration failed: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([AllowAny])
def test_endpoint(request):
    return Response({"message": "API is working!"})

class LoginView(generics.GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            password = serializer.validated_data['password']

            user = authenticate(request, username=email, password=password)
            if not user:
                return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

            refresh = RefreshToken.for_user(user)
            return Response({
                "message": "Login successful",
                "refresh": str(refresh),
                "access": str(refresh.access_token),
                "user": UserProfileSerializer(user).data
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# User Management Views
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_users_by_role(request, role):
    """Get users by role (student/teacher/admin)"""
    if role not in ['student', 'teacher', 'admin']:
        return Response({"error": "Invalid role"}, status=status.HTTP_400_BAD_REQUEST)
    
    users = User.objects.filter(role=role)
    serializer = UserProfileSerializer(users, many=True)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_students_by_faculty(request, faculty):
    """Get students by faculty"""
    students = User.objects.filter(role='student', faculty=faculty)
    serializer = UserProfileSerializer(students, many=True)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_profile(request):
    """Get current user profile"""
    serializer = UserProfileSerializer(request.user)
    return Response(serializer.data)

@api_view(['DELETE'])
def deleteUser(request, id):
    user = get_object_or_404(User, id=id)
    user.delete()
    return Response({"message": "User deleted successfully"}, status=status.HTTP_204_NO_CONTENT)



# Add these views to your existing views.py file

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_by_id(request, user_id):
    """Get user by ID with their images"""
    try:
        user = get_object_or_404(User, id=user_id)
        
        # Serialize user data
        user_data = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'role': user.role,
            'faculty': user.faculty,
            'mobile_no': user.mobile_no,
            'gender': getattr(user, 'gender', ''),  # Handle if gender field doesn't exist
            'created_at': user.created_at,
            'images': []
        }
        
        # Add user images
        user_images = UserImage.objects.filter(user=user)
        for img in user_images:
            user_data['images'].append({
                'id': img.id,
                'name': img.name,
                'url': img.image.url if img.image else None,
                'created_at': img.created_at
            })
        
        return Response(user_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            "error": f"Failed to get user: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_user(request, user_id):
    """Update user information (including optional password)"""
    try:
        user = get_object_or_404(User, id=user_id)
        
        # Get data from request
        first_name = request.data.get('first_name', '').strip()
        last_name = request.data.get('last_name', '').strip()
        mobile_no = request.data.get('mobile_no', '').strip()
        faculty = request.data.get('faculty', '').strip()
        gender = request.data.get('gender', '').strip()
        password = request.data.get('password', '').strip()  # Optional password
        
        print("=== Update User Debug Info ===")
        print("User ID:", user_id)
        print("Received data keys:", list(request.data.keys()))
        print("Received files:", list(request.FILES.keys()))
        print("First name:", first_name)
        print("Last name:", last_name)
        print("Mobile:", mobile_no)
        print("Faculty:", faculty)
        print("Gender:", gender)
        print("Password provided:", bool(password))  # Don't log actual password
        
        # Validate faculty if provided
        if faculty:
            valid_faculties = [choice[0] for choice in User.FACULTY_CHOICES]
            if faculty not in valid_faculties:
                return Response({
                    "error": f"Invalid faculty. Choose from: {', '.join(valid_faculties)}"
                }, status=status.HTTP_400_BAD_REQUEST)
        
        # Update user fields
        if first_name:
            user.first_name = first_name
        if last_name:
            user.last_name = last_name
        if mobile_no:
            user.mobile_no = mobile_no
        if faculty:
            user.faculty = faculty
        if gender:
            # Add gender field validation if needed
            if hasattr(user, 'gender'):
                user.gender = gender
        
        # Update password only if provided
        if password:
            # Validate password length
            if len(password) < 6:
                return Response({
                    "error": "Password must be at least 6 characters long"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Set the new password (this will hash it automatically if using Django's user model)
            user.set_password(password)
            print("Password updated for user")
        
        user.save()
        
        # Handle new profile images (add to existing ones)
        image_files = request.FILES.getlist("images")
        print(f"Processing {len(image_files)} new image files")
        
        new_images = []
        for i, img_file in enumerate(image_files):
            try:
                user_image = UserImage.objects.create(
                    user=user,
                    image=img_file,
                    name=img_file.name or f"Profile Image {i+1}"
                )
                new_images.append({
                    'id': user_image.id,
                    'name': user_image.name,
                    'url': user_image.image.url if user_image.image else None
                })
                print(f"Added new image: {user_image.name}")
            except Exception as img_error:
                print(f"Error saving new image {i+1}: {str(img_error)}")
        
        # Get all user images for response
        all_images = []
        user_images = UserImage.objects.filter(user=user)
        for img in user_images:
            all_images.append({
                'id': img.id,
                'name': img.name,
                'url': img.image.url if img.image else None
            })
        
        response_message = "User updated successfully"
        if password:
            response_message += " (including password)"
        
        return Response({
            "message": response_message,
            "user": {
                "id": user.id,
                "username": user.username,  # Read-only
                "email": user.email,        # Read-only
                "name": f"{user.first_name} {user.last_name}".strip(),
                "first_name": user.first_name,
                "last_name": user.last_name,
                "role": user.role,
                "faculty": user.faculty,
                "mobile_no": user.mobile_no,
                "gender": getattr(user, 'gender', ''),
                "images": all_images,
                "new_images_added": len(new_images),
                "password_updated": bool(password)  # Indicate if password was updated
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        print(f"Update user error: {str(e)}")
        return Response({
            "error": f"Update failed: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_user_image(request, image_id):
    """Delete a specific user image"""
    try:
        user_image = get_object_or_404(UserImage, id=image_id)
        
        # Check if the requesting user can delete this image
        # (either it's their own image or they're an admin)
        if request.user != user_image.user and request.user.role != 'admin':
            return Response({
                "error": "You don't have permission to delete this image"
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Delete the image file from storage
        if user_image.image:
            user_image.image.delete()
        
        # Delete the database record
        user_image.delete()
        
        return Response({
            "message": "Image deleted successfully"
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            "error": f"Failed to delete image: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def getStatus(request):
    """
    Get comprehensive attendance statistics
    Returns: Total Students, Present Today, Absent Today, Attendance Rate
    """
    try:
        today = date.today()
        
        # Get total students count
        total_students = User.objects.filter(role='student').count()
        
        # Get today's sessions
        today_sessions = Session.objects.filter(date=today)
        
        # Initialize counters
        present_today = 0
        absent_today = 0
        late_today = 0
        total_attendance_records_today = 0
        
        # Count attendance for today's sessions
        for session in today_sessions:
            session_attendances = Attendance.objects.filter(session=session)
            
            present_count = session_attendances.filter(status='present').count()
            late_count = session_attendances.filter(status='late').count()
            absent_count = session_attendances.filter(status='absent').count()
            
            present_today += present_count
            late_today += late_count
            absent_today += absent_count
            total_attendance_records_today += session_attendances.count()
        
        # Calculate attendance rate for today
        if total_attendance_records_today > 0:
            attendance_rate_today = round(
                ((present_today + late_today) / total_attendance_records_today) * 100, 2
            )
        else:
            attendance_rate_today = 0.0
        
        # Calculate overall attendance statistics (last 30 days)
        last_30_days = today - timedelta(days=30)
        recent_sessions = Session.objects.filter(date__gte=last_30_days, date__lte=today)
        
        total_recent_attendances = Attendance.objects.filter(
            session__in=recent_sessions
        ).count()
        
        present_recent = Attendance.objects.filter(
            session__in=recent_sessions,
            status__in=['present', 'late']
        ).count()
        
        overall_attendance_rate = 0.0
        if total_recent_attendances > 0:
            overall_attendance_rate = round(
                (present_recent / total_recent_attendances) * 100, 2
            )
        
        # Get active sessions count for today
        active_sessions_today = today_sessions.count()
        
        # Get subject-wise statistics for today
        subject_stats = []
        for session in today_sessions:
            session_attendances = Attendance.objects.filter(session=session)
            session_present = session_attendances.filter(status='present').count()
            session_total = session_attendances.count()
            
            session_rate = 0.0
            if session_total > 0:
                session_rate = round((session_present / session_total) * 100, 2)
            
            subject_stats.append({
                'subject': session.subject.name,
                'session_type': session.session_type,
                'time': session.start_time.strftime('%H:%M'),
                'present': session_present,
                'total': session_total,
                'attendance_rate': session_rate
            })
        
        # Recent attendance trend (last 7 days)
        attendance_trend = []
        for i in range(7):
            check_date = today - timedelta(days=i)
            day_sessions = Session.objects.filter(date=check_date)
            
            day_total = 0
            day_present = 0
            
            for session in day_sessions:
                session_attendances = Attendance.objects.filter(session=session)
                day_total += session_attendances.count()
                day_present += session_attendances.filter(
                    status__in=['present', 'late']
                ).count()
            
            day_rate = 0.0
            if day_total > 0:
                day_rate = round((day_present / day_total) * 100, 2)
            
            attendance_trend.append({
                'date': check_date.strftime('%Y-%m-%d'),
                'day': check_date.strftime('%A'),
                'attendance_rate': day_rate,
                'total_records': day_total
            })
        
        # Reverse to show oldest to newest
        attendance_trend.reverse()
        
        response_data = {
            'status': 'success',
            'data': {
                # Main statistics
                'total_students': total_students,
                'present_today': present_today,
                'late_today': late_today,
                'absent_today': absent_today,
                'attendance_rate_today': attendance_rate_today,
                'overall_attendance_rate_30_days': overall_attendance_rate,
                
                # Session information
                'active_sessions_today': active_sessions_today,
                'total_attendance_records_today': total_attendance_records_today,
                
                # Detailed breakdowns
                'today_sessions': subject_stats,
                'attendance_trend_7_days': attendance_trend,
                
                # Summary metrics
                'summary': {
                    'date': today.strftime('%Y-%m-%d'),
                    'day': today.strftime('%A'),
                    'students_with_attendance_today': present_today + late_today + absent_today,
                    'students_without_attendance_today': max(0, total_students - (present_today + late_today + absent_today)) if active_sessions_today > 0 else 0
                }
            },
            'message': 'Attendance statistics retrieved successfully'
        }
        
        return Response(response_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        print(f"Error in getStatus: {str(e)}")
        return Response({
            'status': 'error',
            'message': f'Failed to get attendance statistics: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def getAllFaculties(request):
    """
    Get all faculties with basic statistics (total courses, teachers, students)
    """
    try:
        faculties = Faculty.objects.all()
        data = []

        for faculty in faculties:
            total_courses = Course.objects.filter(faculty=faculty).count()
            total_teachers = User.objects.filter(faculty=faculty, role='teacher').count()
            total_students = User.objects.filter(faculty=faculty, role='student').count()

            data.append({
                'id': faculty.id,
                'name': faculty.name,
                'code': getattr(faculty, 'code', None),  # if code exists
                'description': getattr(faculty, 'description', ''),
                'created_at': getattr(faculty, 'created_at', None),
                'statistics': {
                    'total_courses': total_courses,
                    'total_teachers': total_teachers,
                    'total_students': total_students
                }
            })

        return Response({
            'success': True,
            'data': data
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            'success': False,
            'message': 'Error fetching faculty details',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# # Course Management Views
# class CourseListCreateView(generics.ListCreateAPIView):
#     serializer_class = CourseSerializer
#     permission_classes = [IsAuthenticated]

#     def get_queryset(self):
#         queryset = Course.objects.all()
#         faculty = self.request.query_params.get('faculty')
#         if faculty:
#             queryset = queryset.filter(faculty=faculty)
#         return queryset

#     def perform_create(self, serializer):
#         if self.request.user.role == 'teacher':
#             serializer.save(teacher=self.request.user)
#         else:
#             serializer.save()

# class CourseDetailView(generics.RetrieveUpdateDestroyAPIView):
#     queryset = Course.objects.all()
#     serializer_class = CourseSerializer
#     permission_classes = [IsAuthenticated]

# @api_view(['POST'])
# @permission_classes([IsAuthenticated])
# def enroll_student(request, course_id):
#     """Enroll a student in a course"""
#     course = get_object_or_404(Course, id=course_id)
#     student_id = request.data.get('student_id')
    
#     if not student_id:
#         return Response({"error": "Student ID required"}, status=status.HTTP_400_BAD_REQUEST)
    
#     student = get_object_or_404(User, id=student_id, role='student')
#     course.students.add(student)
    
#     return Response({"message": f"Student {student.username} enrolled successfully"})

# # Attendance Session Views
# class AttendanceSessionListCreateView(generics.ListCreateAPIView):
#     serializer_class = AttendanceSessionSerializer
#     permission_classes = [IsAuthenticated]

#     def get_queryset(self):
#         queryset = AttendanceSession.objects.all()
#         course_id = self.request.query_params.get('course')
#         date_param = self.request.query_params.get('date')
        
#         if course_id:
#             queryset = queryset.filter(course_id=course_id)
#         if date_param:
#             queryset = queryset.filter(date=date_param)
            
#         return queryset.order_by('-date', '-start_time')

#     def perform_create(self, serializer):
#         if self.request.user.role == 'teacher':
#             serializer.save(teacher=self.request.user)
#         else:
#             serializer.save()

# @api_view(['POST'])
# @permission_classes([IsAuthenticated])
# def mark_attendance(request, session_id):
#     """Mark attendance for multiple students"""
#     session = get_object_or_404(AttendanceSession, id=session_id)
#     attendances_data = request.data.get('attendances', [])
    
#     if not attendances_data:
#         return Response({"error": "Attendances data required"}, status=status.HTTP_400_BAD_REQUEST)
    
#     marked_count = 0
#     for attendance_data in attendances_data:
#         serializer = AttendanceMarkSerializer(data=attendance_data)
#         if serializer.is_valid():
#             student = get_object_or_404(User, id=serializer.validated_data['student_id'])
            
#             attendance, created = Attendance.objects.update_or_create(
#                 session=session,
#                 student=student,
#                 defaults={
#                     'status': serializer.validated_data['status'],
#                     'notes': serializer.validated_data.get('notes', ''),
#                     'marked_by': request.user
#                 }
#             )
#             marked_count += 1
    
#     return Response({"message": f"Attendance marked for {marked_count} students"})

# # Attendance Views
# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def get_attendance_by_session(request, session_id):
#     """Get attendance for a specific session"""
#     session = get_object_or_404(AttendanceSession, id=session_id)
#     attendances = Attendance.objects.filter(session=session)
#     serializer = AttendanceSerializer(attendances, many=True)
#     return Response(serializer.data)

# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def get_student_attendance_history(request, student_id):
#     """Get attendance history for a student"""
#     student = get_object_or_404(User, id=student_id, role='student')
#     course_id = request.query_params.get('course')
    
#     attendances = Attendance.objects.filter(student=student)
#     if course_id:
#         attendances = attendances.filter(session__course_id=course_id)
    
#     attendances = attendances.order_by('-session__date')
#     serializer = AttendanceSerializer(attendances, many=True)
#     return Response(serializer.data)

# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def get_attendance_stats(request, course_id):
#     """Get attendance statistics for a course"""
#     course = get_object_or_404(Course, id=course_id)
    
#     total_sessions = AttendanceSession.objects.filter(course=course).count()
#     total_students = course.students.count()
    
#     stats = {
#         'course': CourseSerializer(course).data,
#         'total_sessions': total_sessions,
#         'total_students': total_students,
#         'attendance_summary': []
#     }
    
#     for student in course.students.all():
#         student_attendances = Attendance.objects.filter(
#             session__course=course,
#             student=student
#         )
#         present_count = student_attendances.filter(status='present').count()
#         attendance_percentage = (present_count / total_sessions * 100) if total_sessions > 0 else 0
        
#         stats['attendance_summary'].append({
#             'student': UserProfileSerializer(student).data,
#             'present_count': present_count,
#             'total_sessions': total_sessions,
#             'attendance_percentage': round(attendance_percentage, 2)
#         })
    
#     return Response(stats)

# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def get_current_user_details(request):
#     """
#     Get current authenticated user's complete details
#     Uses JWT token from Authorization header
#     """
#     try:
#         # User is automatically available from JWT authentication
#         user = request.user
        
#         # Get user images
#         user_images = UserImage.objects.filter(user=user)
#         images_data = [
#             {
#                 'id': img.id,
#                 'image_url': request.build_absolute_uri(img.image.url) if img.image else None,
#                 'name': img.name,
#                 'created_at': img.created_at.isoformat()
#             }
#             for img in user_images
#         ]
        
#         # Get enrolled courses (if student)
#         enrolled_courses = []
#         if user.role == 'student':
#             courses = user.enrolled_courses.all()
#             enrolled_courses = [
#                 {
#                     'id': course.id,
#                     'name': course.name,
#                     'code': course.code,
#                     'description': course.description,
#                     'teacher': {
#                         'id': course.teacher.id,
#                         'name': f"{course.teacher.first_name} {course.teacher.last_name}",
#                         'email': course.teacher.email
#                     } if course.teacher else None,
#                     'faculty': {
#                         'id': course.faculty.id,
#                         'name': course.faculty.name,
#                         'code': course.faculty.code
#                     } if course.faculty else None
#                 }
#                 for course in courses
#             ]
        
#         # Get teaching courses (if teacher)
#         teaching_courses = []
#         if user.role == 'teacher':
#             courses = user.course_set.all()
#             teaching_courses = [
#                 {
#                     'id': course.id,
#                     'name': course.name,
#                     'code': course.code,
#                     'description': course.description,
#                     'students_count': course.students.count(),
#                     'faculty': {
#                         'id': course.faculty.id,
#                         'name': course.faculty.name,
#                         'code': course.faculty.code
#                     } if course.faculty else None
#                 }
#                 for course in courses
#             ]
        
#         # Build response
#         user_data = {
#             'id': user.id,
#             'username': user.username,
#             'email': user.email,
#             'first_name': user.first_name,
#             'last_name': user.last_name,
#             'full_name': f"{user.first_name} {user.last_name}".strip() or user.username,
#             'role': user.role,
#             'student_id': user.student_id,
#             'mobile_no': user.mobile_no,
#             'photo': request.build_absolute_uri(user.photo.url) if user.photo else None,
#             'faculty': {
#                 'id': user.faculty.id,
#                 'name': user.faculty.name,
#                 'code': user.faculty.code,
#                 'description': user.faculty.description
#             } if user.faculty else None,
#             'is_active': user.is_active,
#             'is_staff': user.is_staff,
#             'date_joined': user.date_joined.isoformat(),
#             'created_at': user.created_at.isoformat(),
#             'updated_at': user.updated_at.isoformat(),
#             'images': images_data,
#             'images_count': len(images_data),
#             'enrolled_courses': enrolled_courses if user.role == 'student' else [],
#             'teaching_courses': teaching_courses if user.role == 'teacher' else [],
#         }
        
#         return Response({
#             'status': 'success',
#             'message': 'User details retrieved successfully',
#             'data': user_data
#         })
        
#     except Exception as e:
#         return Response({
#             'status': 'error',
#             'message': f'Error retrieving user details: {str(e)}'
#         }, status=500)





@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_current_user_details(request):
    """
    Get current authenticated user's complete details
    Uses JWT token from Authorization header
    """
    try:
        user = request.user
        
        # User images
        user_images = UserImage.objects.filter(user=user)
        images_data = [
            {
                'id': img.id,
                'image_url': request.build_absolute_uri(img.image.url) if img.image else None,
                'name': img.name,
                'created_at': img.created_at.isoformat()
            }
            for img in user_images
        ]

        # Enrolled courses (student)
        enrolled_courses = []
        if user.role == 'student':
            courses = user.enrolled_courses.all()
            enrolled_courses = [
                {
                    'id': course.id,
                    'name': course.name,
                    'code': course.code,
                    'description': course.description,
                    'teacher': {
                        'id': course.teacher.id,
                        'name': f"{course.teacher.first_name} {course.teacher.last_name}",
                        'email': course.teacher.email
                    } if course.teacher else None,
                    'faculty': {
                        'id': course.faculty.id,
                        'name': course.faculty.name,
                        'code': course.faculty.code
                    } if course.faculty else None
                }
                for course in courses
            ]

            # 🔹 Get the next upcoming class/session
            now = timezone.now()
            today = now.date()
            current_time = now.time()

            upcoming_session = (
                Session.objects.filter(
                    students=user,
                    date__gte=today
                )
                .order_by('date', 'start_time')
                .first()
            )

            next_class = None
            if upcoming_session:
                next_class = {
                    'id': upcoming_session.id,
                    'subject': {
                        'id': upcoming_session.subject.id,
                        'name': upcoming_session.subject.name,
                        'code': upcoming_session.subject.code,
                    },
                    'session_type': upcoming_session.session_type,
                    'date': upcoming_session.date.isoformat(),
                    'start_time': upcoming_session.start_time.strftime('%H:%M'),
                    'end_time': upcoming_session.end_time.strftime('%H:%M'),
                    'duration_minutes': upcoming_session.duration_minutes,
                    'location': upcoming_session.location,
                    'lecturer': {
                        'id': upcoming_session.lecturer.id,
                        'name': f"{upcoming_session.lecturer.first_name} {upcoming_session.lecturer.last_name}",
                        'email': upcoming_session.lecturer.email,
                    } if upcoming_session.lecturer else None
                }
            else:
                next_class = None
        else:
            next_class = None

        # Teaching courses (teacher)
        teaching_courses = []
        if user.role == 'teacher':
            courses = user.course_set.all()
            teaching_courses = [
                {
                    'id': course.id,
                    'name': course.name,
                    'code': course.code,
                    'description': course.description,
                    'students_count': course.students.count(),
                    'faculty': {
                        'id': course.faculty.id,
                        'name': course.faculty.name,
                        'code': course.faculty.code
                    } if course.faculty else None
                }
                for course in courses
            ]

        # Response
        user_data = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'full_name': f"{user.first_name} {user.last_name}".strip() or user.username,
            'role': user.role,
            'student_id': user.student_id,
            'mobile_no': user.mobile_no,
            'photo': request.build_absolute_uri(user.photo.url) if user.photo else None,
            'faculty': {
                'id': user.faculty.id,
                'name': user.faculty.name,
                'code': user.faculty.code,
                'description': user.faculty.description
            } if user.faculty else None,
            'is_active': user.is_active,
            'is_staff': user.is_staff,
            'date_joined': user.date_joined.isoformat(),
            'created_at': user.created_at.isoformat(),
            'updated_at': user.updated_at.isoformat(),
            'images': images_data,
            'images_count': len(images_data),
            'enrolled_courses': enrolled_courses if user.role == 'student' else [],
            'teaching_courses': teaching_courses if user.role == 'teacher' else [],
            'next_class': next_class,  # ✅ Added field
        }

        return Response({
            'status': 'success',
            'message': 'User details retrieved successfully',
            'data': user_data
        })
    
    except Exception as e:
        return Response({
            'status': 'error',
            'message': f'Error retrieving user details: {str(e)}'
        }, status=500)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_student_attendance_details(request):
    """
    Get comprehensive attendance details for the authenticated student
    Uses JWT token from Authorization header
    Returns:
    - Overall attendance statistics
    - Monthly attendance breakdown
    - Recent attendance history
    - Subject-wise attendance
    - Upcoming sessions
    """
    try:
        user = request.user
        
        # Check if user is a student
        if user.role != 'student':
            return Response({
                'status': 'error',
                'message': 'This endpoint is only available for students'
            }, status=403)

        # Get all attendance records for this student
        attendance_records = Attendance.objects.filter(student=user).select_related(
            'session', 'session__subject', 'session__lecturer', 'marked_by'
        ).order_by('-session__date', '-session__start_time')

        # Overall Statistics
        total_sessions = attendance_records.count()
        present_count = attendance_records.filter(status='present').count()
        late_count = attendance_records.filter(status='late').count()
        absent_count = attendance_records.filter(status='absent').count()
        
        overall_percentage = round((present_count / total_sessions * 100), 2) if total_sessions > 0 else 0
        
        # Monthly Attendance (Last 6 months)
        now = timezone.now()
        six_months_ago = now - timedelta(days=180)
        
        monthly_data = []
        for i in range(6):
            month_start = (now - timedelta(days=30*i)).replace(day=1)
            month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            
            month_records = attendance_records.filter(
                session__date__gte=month_start.date(),
                session__date__lte=month_end.date()
            )
            
            month_total = month_records.count()
            month_present = month_records.filter(status='present').count()
            month_late = month_records.filter(status='late').count()
            month_absent = month_records.filter(status='absent').count()
            
            monthly_data.append({
                'month': month_start.strftime('%B'),
                'year': month_start.year,
                'total': month_total,
                'present': month_present,
                'late': month_late,
                'absent': month_absent,
                'percentage': round((month_present / month_total * 100), 2) if month_total > 0 else 0
            })
        
        monthly_data.reverse()  # Most recent last

        # Recent Attendance History (Last 20 records)
        recent_history = []
        for record in attendance_records[:20]:
            session = record.session
            recent_history.append({
                'id': record.id,
                'date': session.date.isoformat(),
                'subject': {
                    'id': session.subject.id,
                    'name': session.subject.name,
                    'code': session.subject.code
                },
                'session_type': session.session_type,
                'start_time': session.start_time.strftime('%H:%M'),
                'end_time': session.end_time.strftime('%H:%M'),
                'location': session.location,
                'status': record.status,
                'confidence_score': record.confidence_score,
                'capture_method': record.capture_method,
                'notes': record.notes,
                'marked_by': {
                    'id': record.marked_by.id,
                    'name': f"{record.marked_by.first_name} {record.marked_by.last_name}",
                    'email': record.marked_by.email
                } if record.marked_by else None,
                'lecturer': {
                    'id': session.lecturer.id,
                    'name': f"{session.lecturer.first_name} {session.lecturer.last_name}",
                    'email': session.lecturer.email
                } if session.lecturer else None,
                'created_at': record.created_at.isoformat(),
                'updated_at': record.updated_at.isoformat()
            })

        # Subject-wise Attendance
        subjects = {}
        for record in attendance_records:
            subject_id = record.session.subject.id
            subject_name = record.session.subject.name
            subject_code = record.session.subject.code
            
            if subject_id not in subjects:
                subjects[subject_id] = {
                    'subject_id': subject_id,
                    'subject_name': subject_name,
                    'subject_code': subject_code,
                    'total': 0,
                    'present': 0,
                    'late': 0,
                    'absent': 0
                }
            
            subjects[subject_id]['total'] += 1
            if record.status == 'present':
                subjects[subject_id]['present'] += 1
            elif record.status == 'late':
                subjects[subject_id]['late'] += 1
            elif record.status == 'absent':
                subjects[subject_id]['absent'] += 1
        
        subject_wise_attendance = []
        for subject_data in subjects.values():
            percentage = round((subject_data['present'] / subject_data['total'] * 100), 2) if subject_data['total'] > 0 else 0
            subject_wise_attendance.append({
                **subject_data,
                'percentage': percentage
            })

        # Upcoming Sessions (next 10)
        upcoming_sessions = Session.objects.filter(
            students=user,
            date__gte=now.date()
        ).select_related('subject', 'lecturer').order_by('date', 'start_time')[:10]
        
        upcoming_sessions_data = []
        for session in upcoming_sessions:
            upcoming_sessions_data.append({
                'id': session.id,
                'subject': {
                    'id': session.subject.id,
                    'name': session.subject.name,
                    'code': session.subject.code
                },
                'session_type': session.session_type,
                'date': session.date.isoformat(),
                'start_time': session.start_time.strftime('%H:%M'),
                'end_time': session.end_time.strftime('%H:%M'),
                'duration_minutes': session.duration_minutes,
                'location': session.location,
                'lecturer': {
                    'id': session.lecturer.id,
                    'name': f"{session.lecturer.first_name} {session.lecturer.last_name}",
                    'email': session.lecturer.email
                } if session.lecturer else None
            })

        # Weekly Attendance (Current Week)
        week_start = now - timedelta(days=now.weekday())
        week_end = week_start + timedelta(days=6)
        
        weekly_records = attendance_records.filter(
            session__date__gte=week_start.date(),
            session__date__lte=week_end.date()
        )
        
        weekly_stats = {
            'total': weekly_records.count(),
            'present': weekly_records.filter(status='present').count(),
            'late': weekly_records.filter(status='late').count(),
            'absent': weekly_records.filter(status='absent').count()
        }
        weekly_stats['percentage'] = round(
            (weekly_stats['present'] / weekly_stats['total'] * 100), 2
        ) if weekly_stats['total'] > 0 else 0

        # Response Data
        response_data = {
            'student_info': {
                'id': user.id,
                'name': f"{user.first_name} {user.last_name}".strip() or user.username,
                'email': user.email,
                'student_id': user.student_id,
                'faculty': {
                    'id': user.faculty.id,
                    'name': user.faculty.name,
                    'code': user.faculty.code
                } if user.faculty else None
            },
            'overall_statistics': {
                'total_sessions': total_sessions,
                'present': present_count,
                'late': late_count,
                'absent': absent_count,
                'overall_percentage': overall_percentage
            },
            'weekly_statistics': weekly_stats,
            'monthly_attendance': monthly_data,
            'subject_wise_attendance': subject_wise_attendance,
            'recent_history': recent_history,
            'upcoming_sessions': upcoming_sessions_data
        }

        return Response({
            'status': 'success',
            'message': 'Attendance details retrieved successfully',
            'data': response_data
        })
    
    except Exception as e:
        return Response({
            'status': 'error',
            'message': f'Error retrieving attendance details: {str(e)}'
        }, status=500)