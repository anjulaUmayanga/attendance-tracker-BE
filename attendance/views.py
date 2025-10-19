# views.py
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Subject
import json
from django.views.decorators.csrf import csrf_exempt
import json
from django.http import JsonResponse
from .models import Session, Subject
from django.contrib.auth import get_user_model
from django.utils.timezone import now
from datetime import timedelta, datetime
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_http_methods
from .models import Attendance, Attendance
from django.utils import timezone

import json
from datetime import datetime

@csrf_exempt  # Only if you are testing with API calls, remove for production with proper CSRF handling
def add_Subjcts(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            name = data.get("name")
            code = data.get("code")

            if not name or not code:
                return JsonResponse({"error": "Name and code are required"}, status=400)

            # Check if code already exists
            if Subject.objects.filter(code=code).exists():
                return JsonResponse({"error": "Subject code already exists"}, status=400)

            subject = Subject.objects.create(name=name, code=code)
            return JsonResponse({
                "message": "Subject added successfully",
                "subject": {"id": subject.id, "name": subject.name, "code": subject.code},
                "code":200
            })

        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)

    return JsonResponse({"error": "Only POST method allowed"}, status=405)

def get_Subjcts(request):
    if request.method == "GET":
        subjects = list(Subject.objects.all().values("id", "name", "code"))
        return JsonResponse({
            "status": "success",
            "message": "Subjects fetched successfully",
            "data": subjects
        })
    return JsonResponse({"status": "error", "message": "Only GET method allowed"}, status=405)


User = get_user_model()

@csrf_exempt
def add_Sessions(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)

            subject_id = data.get("subject")
            session_type = data.get("session_type")
            date = data.get("date")
            start_time = data.get("start_time")
            duration_minutes = data.get("duration_minutes", 60)
            location = data.get("location")
            lecturer_id = data.get("lecturer")
            student_ids = data.get("students", [])  # List of student IDs

            if not all([subject_id, session_type, date, start_time, location, lecturer_id]):
                return JsonResponse({
                    "status": "error",
                    "message": "All fields are required"
                }, status=400)

            # Get subject and lecturer
            try:
                subject = Subject.objects.get(id=subject_id)
            except Subject.DoesNotExist:
                return JsonResponse({"status": "error", "message": "Subject not found"}, status=404)

            try:
                lecturer = User.objects.get(id=lecturer_id, role="admin")
            except User.DoesNotExist:
                return JsonResponse({"status": "error", "message": "Lecturer not found"}, status=404)

            # Validate students exist
            if student_ids:
                students = User.objects.filter(id__in=student_ids, role="student")
                if students.count() != len(student_ids):
                    return JsonResponse({"status": "error", "message": "One or more students not found"}, status=404)

            # Create session
            session = Session.objects.create(
                subject=subject,
                session_type=session_type,
                date=date,
                start_time=start_time,
                duration_minutes=duration_minutes,
                location=location,
                lecturer=lecturer
            )

            # Add students to the session
            if student_ids:
                session.students.set(student_ids)

            return JsonResponse({
                "status": "success",
                "message": "Session created successfully",
                "data": {
                    "id": session.id,
                    "subject": session.subject.name,
                    "session_type": session.session_type,
                    "date": str(session.date),
                    "start_time": str(session.start_time),
                    "duration_minutes": session.duration_minutes,
                    "location": session.location,
                    "lecturer": session.lecturer.username,
                    "students_count": session.students.count()
                }
            }, status=201)

        except json.JSONDecodeError:
            return JsonResponse({"status": "error", "message": "Invalid JSON"}, status=400)

    return JsonResponse({"status": "error", "message": "Only POST method allowed"}, status=405)


def get_Sessions(request):
    if request.method == "GET":
        sessions = Session.objects.select_related("subject", "lecturer").prefetch_related("students").all()

        data = []
        for s in sessions:
            students_data = [
                {
                    "id": student.id,
                    "username": student.username,
                    "first_name": student.first_name,
                    "last_name": student.last_name,
                    "email": student.email
                }
                for student in s.students.all()
            ]

            data.append({
                "id": s.id,
                "subject": {
                    "id": s.subject.id,
                    "name": s.subject.name,
                    "code": s.subject.code
                },
                "session_type": s.session_type,
                "date": str(s.date),
                "start_time": str(s.start_time),
                "end_time": str(s.end_time),
                "duration_minutes": s.duration_minutes,
                "location": s.location,
                "lecturer": {
                    "id": s.lecturer.id,
                    "username": s.lecturer.username,
                    "email": s.lecturer.email
                },
                "students": students_data,
                "students_count": len(students_data)
            })

        return JsonResponse({
            "status": "success",
            "message": "Sessions retrieved successfully",
            "data": data
        }, safe=False, status=200)

    return JsonResponse({
        "status": "error",
        "message": "Only GET method allowed"
    }, status=405)


@csrf_exempt
def update_Session(request, session_id):
    if request.method == "PUT":
        try:
            data = json.loads(request.body)

            try:
                session = Session.objects.get(id=session_id)
            except Session.DoesNotExist:
                return JsonResponse({"status": "error", "message": "Session not found"}, status=404)

            # Update fields if provided
            if "subject" in data:
                try:
                    session.subject = Subject.objects.get(id=data["subject"])
                except Subject.DoesNotExist:
                    return JsonResponse({"status": "error", "message": "Subject not found"}, status=404)

            if "lecturer" in data:
                try:
                    session.lecturer = User.objects.get(id=data["lecturer"], role="admin")
                except User.DoesNotExist:
                    return JsonResponse({"status": "error", "message": "Lecturer not found"}, status=404)

            # Update students if provided
            if "students" in data:
                student_ids = data["students"]
                if student_ids:
                    students = User.objects.filter(id__in=student_ids, role="student")
                    if students.count() != len(student_ids):
                        return JsonResponse({"status": "error", "message": "One or more students not found"}, status=404)
                    session.students.set(student_ids)
                else:
                    session.students.clear()

            session.session_type = data.get("session_type", session.session_type)
            session.date = data.get("date", session.date)
            session.start_time = data.get("start_time", session.start_time)
            session.duration_minutes = data.get("duration_minutes", session.duration_minutes)
            session.location = data.get("location", session.location)

            session.save()

            return JsonResponse({
                "status": "success",
                "message": "Session updated successfully",
                "data": {
                    "id": session.id,
                    "subject": session.subject.name,
                    "session_type": session.session_type,
                    "date": str(session.date),
                    "start_time": str(session.start_time),
                    "duration_minutes": session.duration_minutes,
                    "location": session.location,
                    "lecturer": session.lecturer.username,
                    "students_count": session.students.count()
                }
            }, status=200)

        except json.JSONDecodeError:
            return JsonResponse({"status": "error", "message": "Invalid JSON"}, status=400)

    return JsonResponse({"status": "error", "message": "Only PUT method allowed"}, status=405)


@csrf_exempt
def delete_Session(request, session_id):
    if request.method == "DELETE":
        try:
            session = Session.objects.get(id=session_id)
            session.delete()

            return JsonResponse({
                "status": "success",
                "message": "Session deleted successfully"
            }, status=200)

        except Session.DoesNotExist:
            return JsonResponse({"status": "error", "message": "Session not found"}, status=404)

    return JsonResponse({"status": "error", "message": "Only DELETE method allowed"}, status=405)


from django.http import JsonResponse
from django.utils.timezone import now
from datetime import datetime, timedelta
from .models import Session  # Make sure this imports your correct Session model
import json

def get_ActiveSessions(request):
    if request.method == "GET":
        try:
            current_time = now()
            today = current_time.date()
            yesterday = today - timedelta(days=1)
            tomorrow = today + timedelta(days=1)

            # Get sessions between yesterday and tomorrow
            sessions = Session.objects.filter(
                date__range=[yesterday, tomorrow]
            ).select_related("subject", "lecturer").prefetch_related("students")

            active_sessions = []
            for s in sessions:
                # Convert to timezone-aware datetime for comparison
                session_start = datetime.combine(s.date, s.start_time)
                if hasattr(current_time, 'tzinfo') and current_time.tzinfo:
                    # Make session_start timezone-aware to match current_time
                    from django.utils.timezone import make_aware
                    session_start = make_aware(session_start)
                
                session_end = session_start + timedelta(minutes=s.duration_minutes)

                # Active if:
                # 1. It's today and still within duration + 20 min grace
                # 2. It's yesterday or tomorrow (include fully)
                if s.date == today:
                    if session_start <= current_time <= (session_end + timedelta(minutes=20)):
                        active_sessions.append(s)
                elif s.date in [yesterday, tomorrow]:
                    active_sessions.append(s)

            data = []
            for s in active_sessions:
                students_data = [
                    {
                        "id": student.id,
                        "username": student.username,
                        "first_name": student.first_name,
                        "last_name": student.last_name,
                        "email": student.email
                    }
                    for student in s.students.all()
                ]

                data.append({
                    "id": s.id,
                    "subject": {
                        "id": s.subject.id,
                        "name": s.subject.name,
                        "code": s.subject.code
                    },
                    "session_type": s.session_type,
                    "date": str(s.date),
                    "start_time": str(s.start_time),
                    "end_time": str(s.end_time),  # This uses your @property
                    "duration_minutes": s.duration_minutes,
                    "location": s.location,
                    "lecturer": {
                        "id": s.lecturer.id,
                        "username": s.lecturer.username,
                        "first_name": s.lecturer.first_name,
                        "last_name": s.lecturer.last_name,
                        "email": s.lecturer.email
                    },
                    "students": students_data,
                    "students_count": len(students_data)
                })

            return JsonResponse({
                "status": "success",
                "message": "Active sessions retrieved successfully",
                "data": data
            }, safe=False, status=200)
            
        except Exception as e:
            # Log the actual error for debugging
            import logging
            logging.error(f"Error in get_ActiveSessions: {str(e)}")
            
            return JsonResponse({
                "status": "error",
                "message": f"Internal server error: {str(e)}"
            }, status=500)

    return JsonResponse({
        "status": "error",
        "message": "Only GET method allowed"
    }, status=405)




@csrf_exempt
@require_http_methods(["POST"])
def add_manual_attendance(request):
    """
    Add attendance manually for a specific session
    Expected payload:
    {
        "session_id": 1,
        "attendances": [
            {
                "student_id": 1,
                "status": "present",
                "notes": "Optional notes"
            },
            {
                "student_id": 2,
                "status": "absent"
            }
        ]
    }
    """
    try:
        data = json.loads(request.body)
        session_id = data.get('session_id')
        attendances_data = data.get('attendances', [])
        
        if not session_id:
            return JsonResponse({
                "status": "error",
                "message": "Session ID is required"
            }, status=400)
        
        if not attendances_data:
            return JsonResponse({
                "status": "error",
                "message": "Attendance data is required"
            }, status=400)
        
        # Verify session exists - FIXED: Use AttendanceSession instead of Attendance
        try:
            print(f"Session found:{session_id}")
            session = Session.objects.get(id=session_id)
            
        except Session.DoesNotExist:
            return JsonResponse({
                "status": "error",
                "message": "Session not found"
            }, status=404)
        
        # Get the teacher who's marking attendance
        if hasattr(request, 'user') and request.user.is_authenticated:
            marked_by = request.user
        else:
            # For testing - you might want to get this differently
            try:
                marked_by = User.objects.filter(role__in=['teacher', 'admin']).first()
                if not marked_by:
                    return JsonResponse({
                        "status": "error",
                        "message": "No teacher found to mark attendance"
                    }, status=400)
            except Exception as e:
                return JsonResponse({
                    "status": "error",
                    "message": f"Error finding teacher: {str(e)}"
                }, status=400)
        
        created_attendances = []
        updated_attendances = []
        errors = []
        
        for attendance_data in attendances_data:
            student_id = attendance_data.get('student_id')
            status = attendance_data.get('status', 'absent')
            notes = attendance_data.get('notes', '')
            
            if not student_id:
                errors.append("Student ID missing for one attendance record")
                continue
            
            if status not in ['present', 'absent', 'late', 'excused']:
                errors.append(f"Invalid status '{status}' for student {student_id}")
                continue
            
            try:
                student = User.objects.get(id=student_id, role='student')
            except User.DoesNotExist:
                errors.append(f"Student with ID {student_id} not found")
                continue
            
            # Check if attendance already exists
            attendance, created = Attendance.objects.update_or_create(
                session=session,
                student=student,
                defaults={
                    'status': status,
                    'marked_by': marked_by,
                    'notes': notes
                }
            )
            
            attendance_info = {
                'student_id': student.id,
                'student_name': f"{student.first_name} {student.last_name}",
                'status': status,
                'notes': notes
            }
            
            if created:
                created_attendances.append(attendance_info)
            else:
                attendance_info['previous_status'] = status  
                updated_attendances.append(attendance_info)
        
        response_data = {
            "status": "success",
            "message": "Attendance processed successfully",
            "created_count": len(created_attendances),
            "updated_count": len(updated_attendances),
            "error_count": len(errors),
            "created_attendances": created_attendances,
            "updated_attendances": updated_attendances
        }
        
        if errors:
            response_data["errors"] = errors
        
        return JsonResponse(response_data, status=201 if created_attendances else 200)
        
    except json.JSONDecodeError:
        return JsonResponse({
            "status": "error",
            "message": "Invalid JSON data"
        }, status=400)
    except Exception as e:
        print(f"Error in add_manual_attendance: {str(e)}")  # For debugging
        return JsonResponse({
            "status": "error",
            "message": f"Internal server error: {str(e)}"
        }, status=500)
    
@require_http_methods(["GET"])
def get_session_attendance(request, session_id):
    """
    Get attendance records for a specific session
    """
    try:
        session = Session.objects.get(id=session_id)  
    except Session.DoesNotExist:
        return JsonResponse({
            "status": "error",
            "message": "Session not found"
        }, status=404)
    
    # Get all students enrolled in the course
    enrolled_students = session.students.all()
    
    # Get existing attendance records
    attendances = Attendance.objects.filter(session=session).select_related('student', 'marked_by')
    attendance_dict = {att.student.id: att for att in attendances}
    
    students_data = []
    for student in enrolled_students:
        attendance = attendance_dict.get(student.id)
        students_data.append({
            "student_id": student.id,
            "username": student.username,
            "first_name": student.first_name,
            "last_name": student.last_name,
            "email": student.email,
            "status": attendance.status if attendance else "absent",
            # "marked_at": attendance.marked_at.isoformat() if attendance else None,
            "marked_by": attendance.marked_by_id if attendance else None,
            "notes": attendance.notes if attendance else ""
        })
    
    return JsonResponse({
        "status": "success",
        "session": {
            "id": session.id,
            "session_name": session.session_type,
            "date": str(session.date),
            "start_time": str(session.start_time),
            "duration": str(session.duration_minutes),
        },
        "students": students_data,
        "total_students": len(students_data),
        "present_count": len([s for s in students_data if s["status"] == "present"]),
        "absent_count": len([s for s in students_data if s["status"] == "absent"]),
        "late_count": len([s for s in students_data if s["status"] == "late"]),
        "excused_count": len([s for s in students_data if s["status"] == "excused"])
    })

@require_http_methods(["GET"])
def get_all_attendance(request):
    """
    Get all attendance records across all sessions
    """
    attendances = Attendance.objects.select_related('student', 'session', 'marked_by').all()
    
    if not attendances.exists():
        return JsonResponse({
            "status": "error",
            "message": "No attendance records found"
        }, status=404)
    
    data = []
    for att in attendances:
        data.append({
            "attendance_id": att.id,
            "student_id": att.student.id,
            "username": att.student.username,
            "first_name": att.student.first_name,
            "last_name": att.student.last_name,
            "email": att.student.email,
            "status": att.status,
            "notes": att.notes or "",
            "capture_method": att.capture_method,
            "confidence_score": att.confidence_score,
            "status": att.status,
            "session": {
                "id": att.session.id,
                "session_name": att.session.session_type,
                "date": str(att.session.date),
                "start_time": str(att.session.start_time),
                "duration": str(att.session.duration_minutes),
            }
        })
    
    # Optional summary counts
    present_count = len([a for a in data if a["status"] == "present"])
    absent_count = len([a for a in data if a["status"] == "absent"])
    late_count = len([a for a in data if a["status"] == "late"])
    excused_count = len([a for a in data if a["status"] == "excused"])

    return JsonResponse({
        "status": "success",
        "message": "Active sessions retrieved successfully",
        "data": data
    })

@csrf_exempt
def update_attendance(request, attendance_id):
    """Update an attendance record"""
    if request.method != 'PUT':
        return JsonResponse({"status": "error", "message": "Invalid request method"})
    
    try:
        data = json.loads(request.body)
        
        # Get the attendance record
        try:
            attendance = Attendance.objects.get(id=attendance_id)
        except Attendance.DoesNotExist:
            return JsonResponse({"status": "error", "message": "Attendance record not found"})
        
        # Update fields if provided
        if 'status' in data:
            attendance.status = data['status']
        if 'notes' in data:
            attendance.notes = data['notes']
        
        attendance.save()
        
        return JsonResponse({
            "status": "success",
            "message": "Attendance record updated successfully",
            "data": {
                'id': attendance.id,
                'status': attendance.status,
                'notes': attendance.notes,
                'updated_at': attendance.updated_at.isoformat()
            }
        })
        
    except Exception as e:
        logger.error(f"Error updating attendance: {str(e)}")
        return JsonResponse({"status": "error", "message": str(e)})


@require_http_methods(["GET"])
def get_active_sessions(request):
    """
    Get currently active sessions (sessions happening today or recently)
    """
    from datetime import date, timedelta
    
    today = date.today()
    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)
    
    sessions = Attendance.objects.filter(
        date__range=[yesterday, tomorrow],
        is_active=True
    ).select_related('course', 'teacher').prefetch_related('course__students')
    
    sessions_data = []
    for session in sessions:
        # Count attendance records
        total_students = session.course.students.count()
        attendances = Attendance.objects.filter(session=session)
        present_count = attendances.filter(status='present').count()
        
        sessions_data.append({
            "id": session.id,
            "course": {
                "id": session.course.id,
                "name": session.course.name,
                "code": session.course.code
            },
            "session_name": session.session_name,
            "date": str(session.date),
            "start_time": str(session.start_time),
            "end_time": str(session.end_time),
            "teacher": {
                "id": session.teacher.id,
                "username": session.teacher.username,
                "first_name": session.teacher.first_name,
                "last_name": session.teacher.last_name
            },
            "is_active": session.is_active,
            "total_students": total_students,
            "attendance_marked": attendances.count(),
            "present_count": present_count,
            "attendance_percentage": round((present_count / total_students * 100), 2) if total_students > 0 else 0
        })
    
    return JsonResponse({
        "status": "success",
        "message": "Active sessions retrieved successfully",
        "data": sessions_data
    })


import json
import base64
import cv2
import numpy as np
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage
from django.conf import settings
from django.contrib.auth import get_user_model
import os
import logging
from .models import Session, Attendance
from .face_utils import (
    detect_and_embed, 
    find_best_match, 
    debug_user_folder,
    get_user_uploads_path,
    validate_model,
    load_user_embeddings
)
from datetime import datetime, time

# Get the user model
User = get_user_model()

logger = logging.getLogger(__name__)

@csrf_exempt
def start_live_recognition(request):
    """Initialize live recognition session with enhanced validation"""
    if request.method != 'POST':
        return JsonResponse({"status": "error", "message": "Invalid request method"})
    
    try:
        data = json.loads(request.body)
        session_id = data.get('session_id')
        print(f"Starting live recognition for session_id: {session_id}")
        print(f"Request data: {data}")

        if not session_id:
            return JsonResponse({"status": "error", "message": "Session ID required"})
        
        # Verify session exists
        try:
            session = Session.objects.get(id=session_id)
        except Session.DoesNotExist:
            return JsonResponse({"status": "error", "message": "Session not found"})
        
        # Validate face recognition setup
        try:
            if not validate_model():
                return JsonResponse({
                    "status": "error", 
                    "message": "Face recognition model validation failed"
                })
        except Exception as model_error:
            return JsonResponse({
                "status": "error", 
                "message": f"Model validation error: {str(model_error)}"
            })
        
        # Check user uploads directory and count users with images
        user_uploads_path = get_user_uploads_path()
        user_count = 0
        users_info = []
        
        if os.path.exists(user_uploads_path):
            for folder_name in os.listdir(user_uploads_path):
                folder_path = os.path.join(user_uploads_path, folder_name)
                if os.path.isdir(folder_path):
                    try:
                        user_id = int(folder_name)
                        # Check if user exists in database and is a student
                        try:
                            user = User.objects.get(id=user_id, role='student')
                            images = [f for f in os.listdir(folder_path) 
                                     if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                            if images:
                                user_count += 1
                                users_info.append({
                                    'id': user_id,
                                    'name': f"{user.first_name} {user.last_name}",
                                    'email': user.email,
                                    'student_id': user.student_id,
                                    'image_count': len(images)
                                })
                        except User.DoesNotExist:
                            logger.warning(f"User folder {user_id} exists but user not in database or not a student")
                    except ValueError:
                        logger.warning(f"Invalid user folder name: {folder_name}")
        else:
            logger.error(f"User uploads directory not found: {user_uploads_path}")
        
        return JsonResponse({
            "status": "success",
            "message": "Live recognition session initialized successfully",
            "data": {
                "session_info": {
                    "id": session.id,
                    "subject": session.subject.name,
                    "date": str(session.date),
                    "start_time": str(session.start_time)
                },
                "users_with_images": user_count,
                "users_info": users_info,
                "user_uploads_path": user_uploads_path,
                "next_endpoint": "/api/process-live-frame/"
            }
        })
        
    except Exception as e:
        logger.error(f"Error in start_live_recognition: {str(e)}")
        return JsonResponse({"status": "error", "message": str(e)})

# @csrf_exempt
# def process_live_frame(request):
#     """Process a single frame from live camera feed with enhanced matching"""
#     if request.method != 'POST':
#         return JsonResponse({"status": "error", "message": "Invalid request method"})
    
#     try:
#         data = json.loads(request.body)
#         session_id = data.get('session_id')
#         image_data = data.get('image')
        
#         if not session_id or not image_data:
#             return JsonResponse({
#                 "status": "error", 
#                 "message": "Session ID and image data required"
#             })
        
#         # Get session
#         try:
#             session = Session.objects.get(id=session_id)
#         except Session.DoesNotExist:
#             return JsonResponse({"status": "error", "message": "Session not found"})
        
#         # Decode base64 image
#         try:
#             # Remove data URL prefix if present
#             if ',' in image_data:
#                 image_data = image_data.split(',')[1]
            
#             # Decode base64
#             img_bytes = base64.b64decode(image_data)
#             nparr = np.frombuffer(img_bytes, np.uint8)
#             frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
#             if frame is None:
#                 return JsonResponse({"status": "error", "message": "Invalid image data"})
                
#         except Exception as e:
#             logger.error(f"Image decode error: {str(e)}")
#             return JsonResponse({"status": "error", "message": f"Image decode error: {str(e)}"})
        
#         # Process frame for face recognition
#         recognized_faces = []
#         attendance_records = []
        
#         try:
#             # Detect faces and get embeddings
#             face_detections = detect_and_embed(frame, min_confidence=0.5)
            
#             if not face_detections:
#                 return JsonResponse({
#                     "status": "success",
#                     "data": {
#                         "recognized_faces": [],
#                         "attendance_records": [],
#                         "total_faces_detected": 0,
#                         "total_recognized": 0
#                     }
#                 })
            
#             logger.info(f"Detected {len(face_detections)} faces in frame")
            
#             # Process each detected face
#             for i, (bbox, detected_embedding) in enumerate(face_detections):
#                 logger.info(f"Processing detected face {i+1}/{len(face_detections)}")
                
#                 # Find best matching user
#                 best_user_id, best_similarity = find_best_match(
#                     detected_embedding, 
#                     threshold=0.6
#                 )
                
#                 if best_user_id:
#                     try:
#                         user = User.objects.get(id=best_user_id, role='student')
                        
#                         # Check if already marked present today
#                         existing_attendance = Attendance.objects.filter(
#                             student=user,
#                             session=session
#                         ).first()
                        
#                         if not existing_attendance:
#                             # Create new attendance record
#                             attendance = Attendance.objects.create(
#                                 student=user,
#                                 session=session,
#                                 status='present',
#                                 confidence_score=best_similarity,
#                                 capture_method='ml'
#                             )
                            
#                             attendance_records.append({
#                                 'id': attendance.id,
#                                 'student_id': user.id,
#                                 'student_name': f"{user.first_name} {user.last_name}",
#                                 'student_email': user.email,
#                                 'status': attendance.status,
#                                 'similarity': round(best_similarity, 4),
#                                 'capture_method': 'ml'
#                             })
                            
#                             logger.info(f"New attendance recorded for {user.first_name} {user.last_name}")
#                         else:
#                             logger.info(f"User {user.first_name} {user.last_name} already marked present")
                        
#                         # Add to recognized faces list
#                         recognized_faces.append({
#                             'student_id': user.id,
#                             'student_name': f"{user.first_name} {user.last_name}",
#                             'student_email': user.email,
#                             'similarity': round(best_similarity, 4),
#                             'bbox': bbox.to_dict(),
#                             'already_marked': existing_attendance is not None
#                         })
                        
#                     except User.DoesNotExist:
#                         logger.error(f"User with ID {best_user_id} not found in database or not a student")
                        
#                 else:
#                     logger.info(f"No matching user found for detected face {i+1}")
        
#         except Exception as recognition_error:
#             logger.error(f"Face recognition error: {str(recognition_error)}")
#             return JsonResponse({
#                 "status": "error", 
#                 "message": f"Face recognition failed: {str(recognition_error)}"
#             })
        
#         return JsonResponse({
#             "status": "success",
#             "data": {
#                 "recognized_faces": recognized_faces,
#                 "attendance_records": attendance_records,
#                 "total_faces_detected": len(face_detections),
#                 "total_recognized": len(recognized_faces),
#                 "frame_processed_at": datetime.now().isoformat()
#             }
#         })
        
#     except Exception as e:
#         logger.error(f"Error in process_live_frame: {str(e)}")
#         return JsonResponse({"status": "error", "message": str(e)})

@csrf_exempt
def process_live_frame(request):
    """Process a single frame from live camera feed with enhanced matching"""
    if request.method != 'POST':
        return JsonResponse({"status": "error", "message": "Invalid request method"})
    
    try:
        # Handle FormData from multipart/form-data
        if request.content_type and 'multipart/form-data' in request.content_type:
            session_id = request.POST.get('session_id')
            image_file = request.FILES.get('image')
            
            if not session_id or not image_file:
                return JsonResponse({
                    "status": "error", 
                    "message": "Session ID and image file required"
                })
            
            # Read image file directly
            image_data = image_file.read()
            nparr = np.frombuffer(image_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
        else:
            # Fallback to JSON with base64 (for backward compatibility)
            data = json.loads(request.body)
            session_id = data.get('session_id')
            image_data = data.get('image')
            
            if not session_id or not image_data:
                return JsonResponse({
                    "status": "error", 
                    "message": "Session ID and image data required"
                })
            
            # Decode base64 image
            if ',' in image_data:
                image_data = image_data.split(',')[1]
            
            img_bytes = base64.b64decode(image_data)
            nparr = np.frombuffer(img_bytes, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return JsonResponse({"status": "error", "message": "Invalid image data"})
        
        # Get session
        try:
            session = Session.objects.get(id=session_id)
        except Session.DoesNotExist:
            return JsonResponse({"status": "error", "message": "Session not found"})
        
        # Process frame for face recognition
        recognized_faces = []
        attendance_records = []
        
        try:
            # Detect faces and get embeddings
            face_detections = detect_and_embed(frame, min_confidence=0.5)
            
            if not face_detections:
                return JsonResponse({
                    "status": "success",
                    "data": {
                        "recognized_faces": [],
                        "attendance_records": [],
                        "total_faces_detected": 0,
                        "total_recognized": 0
                    }
                })
            
            logger.info(f"Detected {len(face_detections)} faces in frame")
            
            # Process each detected face
            for i, (bbox, detected_embedding) in enumerate(face_detections):
                logger.info(f"Processing detected face {i+1}/{len(face_detections)}")
                
                # Find best matching user
                best_user_id, best_similarity = find_best_match(
                    detected_embedding, 
                    threshold=0.6
                )
                
                if best_user_id:
                    try:
                        user = User.objects.get(id=best_user_id, role='student')
                        
                        # Check if already marked present today
                        existing_attendance = Attendance.objects.filter(
                            student=user,
                            session=session
                        ).first()
                        
                        if not existing_attendance:
                            # Create new attendance record
                            attendance = Attendance.objects.create(
                                student=user,
                                session=session,
                                status='present',
                                confidence_score=best_similarity,
                                capture_method='ml'
                            )
                            
                            attendance_records.append({
                                'id': attendance.id,
                                'student_id': user.id,
                                'student_name': f"{user.first_name} {user.last_name}",
                                'student_email': user.email,
                                'status': attendance.status,
                                'similarity': round(best_similarity, 4),
                                'capture_method': 'ml'
                            })
                            
                            logger.info(f"New attendance recorded for {user.first_name} {user.last_name}")
                        else:
                            logger.info(f"User {user.first_name} {user.last_name} already marked present")
                        
                        # Add to recognized faces list
                        recognized_faces.append({
                            'student_id': user.id,
                            'student_name': f"{user.first_name} {user.last_name}",
                            'student_email': user.email,
                            'confidence': best_similarity,  # Already a decimal
                            'similarity': round(best_similarity, 4),
                            'bbox': bbox.to_dict(),
                            'already_marked': existing_attendance is not None
                        })
                        
                    except User.DoesNotExist:
                        logger.error(f"User with ID {best_user_id} not found in database or not a student")
                        
                else:
                    logger.info(f"No matching user found for detected face {i+1}")
        
        except Exception as recognition_error:
            logger.error(f"Face recognition error: {str(recognition_error)}")
            return JsonResponse({
                "status": "error", 
                "message": f"Face recognition failed: {str(recognition_error)}"
            })
        
        return JsonResponse({
            "status": "success",
            "data": {
                "recognized_faces": recognized_faces,
                "attendance_records": attendance_records,
                "total_faces_detected": len(face_detections),
                "total_recognized": len(recognized_faces),
                "frame_processed_at": datetime.now().isoformat()
            }
        })
        
    except Exception as e:
        logger.error(f"Error in process_live_frame: {str(e)}")
        return JsonResponse({"status": "error", "message": str(e)})

@csrf_exempt
def debug_face_recognition(request):
    """Debug endpoint to test face recognition with stored images"""
    if request.method != 'POST':
        return JsonResponse({"status": "error", "message": "Invalid request method"})
    
    try:
        data = json.loads(request.body)
        user_id = data.get('user_id', 11)  # Default to user 11
        
        # Convert to int if it's a string
        if isinstance(user_id, str):
            user_id = int(user_id)
        
        logger.info(f"Debugging face recognition for user {user_id}")
        
        # Get debug information
        debug_info = debug_user_folder(user_id)
        
        # Add additional system info
        user_uploads_path = get_user_uploads_path()
        debug_info.update({
            "system_info": {
                "user_uploads_path": user_uploads_path,
                "user_uploads_exists": os.path.exists(user_uploads_path),
                "media_root": settings.MEDIA_ROOT,
            }
        })
        
        # Test face matching if images exist
        if debug_info["total_images"] > 0:
            try:
                # Load user embeddings
                user_embeddings = load_user_embeddings(user_id)
                debug_info["embedding_info"] = {
                    "total_embeddings_extracted": len(user_embeddings),
                    "embedding_dimensions": [len(emb) for emb in user_embeddings[:3]]  # First 3 only
                }
                
                # Test matching with the first embedding against all others
                if len(user_embeddings) > 1:
                    from .face_utils import compare_faces
                    similarities = []
                    for i in range(1, min(len(user_embeddings), 4)):  # Test against first 3 others
                        _, similarity = compare_faces(user_embeddings[0], user_embeddings[i])
                        similarities.append(round(similarity, 4))
                    
                    debug_info["self_similarity_test"] = {
                        "description": "Similarity between user's own images",
                        "similarities": similarities,
                        "average_similarity": round(sum(similarities) / len(similarities), 4) if similarities else 0
                    }
                
            except Exception as embedding_error:
                debug_info["embedding_error"] = str(embedding_error)
        
        return JsonResponse({
            "status": "success",
            "data": debug_info
        })
        
    except Exception as e:
        logger.error(f"Debug face recognition error: {str(e)}")
        return JsonResponse({"status": "error", "message": str(e)})

@csrf_exempt
def test_face_matching(request):
    """Test face matching between two specific images"""
    if request.method != 'POST':
        return JsonResponse({"status": "error", "message": "Invalid request method"})
    
    try:
        data = json.loads(request.body)
        user1_id = data.get('user1_id')
        user2_id = data.get('user2_id')
        threshold = data.get('threshold', 0.6)
        
        if not user1_id or not user2_id:
            return JsonResponse({
                "status": "error", 
                "message": "Both user1_id and user2_id required"
            })
        
        # Load embeddings for both users
        embeddings1 = load_user_embeddings(int(user1_id))
        embeddings2 = load_user_embeddings(int(user2_id))
        
        if not embeddings1 or not embeddings2:
            return JsonResponse({
                "status": "error", 
                "message": f"Could not load embeddings for users {user1_id} or {user2_id}"
            })
        
        # Compare all combinations
        from .face_utils import compare_faces
        comparisons = []
        
        for i, emb1 in enumerate(embeddings1[:2]):  # Test first 2 embeddings
            for j, emb2 in enumerate(embeddings2[:2]):  # Test first 2 embeddings
                is_match, similarity = compare_faces(emb1, emb2, threshold)
                comparisons.append({
                    'user1_embedding': i,
                    'user2_embedding': j,
                    'similarity': round(similarity, 4),
                    'is_match': is_match
                })
        
        # Calculate average similarity
        avg_similarity = sum(comp['similarity'] for comp in comparisons) / len(comparisons)
        max_similarity = max(comp['similarity'] for comp in comparisons)
        
        return JsonResponse({
            "status": "success",
            "data": {
                "user1_id": user1_id,
                "user2_id": user2_id,
                "user1_embeddings_count": len(embeddings1),
                "user2_embeddings_count": len(embeddings2),
                "threshold": threshold,
                "comparisons": comparisons,
                "summary": {
                    "average_similarity": round(avg_similarity, 4),
                    "max_similarity": round(max_similarity, 4),
                    "would_match": max_similarity >= threshold
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Test face matching error: {str(e)}")
        return JsonResponse({"status": "error", "message": str(e)})

@csrf_exempt
def batch_face_recognition(request):
    """Enhanced batch face recognition for multiple images"""
    if request.method != 'POST':
        return JsonResponse({"status": "error", "message": "Invalid request method"})
    
    try:
        data = json.loads(request.body)
        session_id = data.get('session_id')
        images = data.get('images', [])  # List of base64 encoded images
        
        if not session_id:
            return JsonResponse({"status": "error", "message": "Session ID required"})
        
        if not images:
            return JsonResponse({"status": "error", "message": "No images provided"})
        
        # Get session
        try:
            session = Session.objects.get(id=session_id)
        except Session.DoesNotExist:
            return JsonResponse({"status": "error", "message": "Session not found"})
        
        batch_results = []
        total_faces_detected = 0
        total_recognized = 0
        all_attendance_records = []
        
        for idx, image_data in enumerate(images):
            try:
                # Decode image
                if ',' in image_data:
                    image_data = image_data.split(',')[1]
                
                img_bytes = base64.b64decode(image_data)
                nparr = np.frombuffer(img_bytes, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if frame is None:
                    batch_results.append({
                        "image_index": idx,
                        "error": "Could not decode image"
                    })
                    continue
                
                # Process frame
                face_detections = detect_and_embed(frame, min_confidence=0.5)
                total_faces_detected += len(face_detections)
                
                image_recognized = []
                image_attendance = []
                
                for bbox, detected_embedding in face_detections:
                    best_user_id, best_similarity = find_best_match(
                        detected_embedding, 
                        threshold=0.6
                    )
                    
                    if best_user_id:
                        try:
                            user = User.objects.get(id=best_user_id, role='student')
                            
                            # Check if already marked present
                            existing_attendance = Attendance.objects.filter(
                                student=user,
                                session=session
                            ).first()
                            
                            if not existing_attendance:
                                attendance = Attendance.objects.create(
                                    student=user,
                                    session=session,
                                    status='present',
                                    confidence_score=best_similarity,
                                    capture_method='ml'
                                )
                                
                                attendance_record = {
                                    'id': attendance.id,
                                    'student_id': user.id,
                                    'student_name': f"{user.first_name} {user.last_name}",
                                    'student_email': user.email,
                                    'status': attendance.status,
                                    'similarity': round(best_similarity, 4),
                                    'capture_method': 'ml'
                                }
                                
                                image_attendance.append(attendance_record)
                                all_attendance_records.append(attendance_record)
                            
                            image_recognized.append({
                                'student_id': user.id,
                                'student_name': f"{user.first_name} {user.last_name}",
                                'student_email': user.email,
                                'similarity': round(best_similarity, 4),
                                'bbox': bbox.to_dict(),
                                'already_marked': existing_attendance is not None
                            })
                            
                        except User.DoesNotExist:
                            continue
                
                total_recognized += len(image_recognized)
                
                batch_results.append({
                    "image_index": idx,
                    "faces_detected": len(face_detections),
                    "faces_recognized": len(image_recognized),
                    "recognized_faces": image_recognized,
                    "attendance_records": image_attendance
                })
                
            except Exception as img_error:
                batch_results.append({
                    "image_index": idx,
                    "error": str(img_error)
                })
                continue
        
        return JsonResponse({
            "status": "success",
            "data": {
                "session_id": session_id,
                "total_images_processed": len(images),
                "total_faces_detected": total_faces_detected,
                "total_recognized": total_recognized,
                "total_attendance_marked": len(all_attendance_records),
                "batch_results": batch_results,
                "all_attendance_records": all_attendance_records,
                "processed_at": datetime.now().isoformat()
            }
        })
        
    except Exception as e:
        logger.error(f"Batch face recognition error: {str(e)}")
        return JsonResponse({"status": "error", "message": str(e)})

@csrf_exempt
def get_attendance_summary(request):
    """Get attendance summary for a session"""
    if request.method == 'GET':
        try:
            session_id = request.GET.get('session_id')
            
            if not session_id:
                return JsonResponse({"status": "error", "message": "Session ID required"})
            
            try:
                session = Session.objects.get(id=session_id)
            except Session.DoesNotExist:
                return JsonResponse({"status": "error", "message": "Session not found"})
            
            # Get attendance for this session
            session_attendance = Attendance.objects.filter(
                session=session
            ).select_related('student')
            
            attendance_list = []
            for attendance in session_attendance:
                attendance_list.append({
                    'id': attendance.id,
                    'student_id': attendance.student.id,
                    'student_name': f"{attendance.student.first_name} {attendance.student.last_name}",
                    'student_email': attendance.student.email,
                    'status': attendance.status,
                    'confidence_score': attendance.confidence_score,
                    'capture_method': attendance.capture_method,
                    'created_at': attendance.created_at.isoformat()
                })
            
            return JsonResponse({
                "status": "success",
                "data": {
                    "session_info": {
                        "id": session.id,
                        "subject": session.subject.name,
                        "date": str(session.date),
                        "start_time": str(session.start_time)
                    },
                    "attendance_count": len(attendance_list),
                    "attendance_records": attendance_list,
                    "retrieved_at": datetime.now().isoformat()
                }
            })
            
        except Exception as e:
            logger.error(f"Get attendance summary error: {str(e)}")
            return JsonResponse({"status": "error", "message": str(e)})
    
    return JsonResponse({"status": "error", "message": "Invalid request method"})



@csrf_exempt
def recognize_attendance(request):
    """Process single image for face recognition"""
    if request.method != 'POST':
        return JsonResponse({"status": "error", "message": "Invalid request method"})
    
    try:
        # Handle both FormData and JSON
        if request.content_type and 'multipart/form-data' in request.content_type:
            session_id = request.POST.get('session_id')
            image_file = request.FILES.get('image')
            
            if not session_id or not image_file:
                return JsonResponse({
                    "status": "error", 
                    "message": "Session ID and image file required"
                })
            
            # Read image file
            image_data = image_file.read()
            nparr = np.frombuffer(image_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
        else:
            # Handle JSON with base64 image
            data = json.loads(request.body)
            session_id = data.get('session_id')
            image_data = data.get('image')
            
            if not session_id or not image_data:
                return JsonResponse({
                    "status": "error", 
                    "message": "Session ID and image data required"
                })
            
            # Decode base64 image
            if ',' in image_data:
                image_data = image_data.split(',')[1]
            
            img_bytes = base64.b64decode(image_data)
            nparr = np.frombuffer(img_bytes, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return JsonResponse({"status": "error", "message": "Invalid image data"})
        
        # Get session
        try:
            session = Session.objects.get(id=session_id)
        except Session.DoesNotExist:
            return JsonResponse({"status": "error", "message": "Session not found"})
        
        # Process frame for face recognition
        recognized_faces = []
        attendance_records = []
        
        try:
            # Detect faces and get embeddings
            face_detections = detect_and_embed(frame, min_confidence=0.5)
            
            if not face_detections:
                return JsonResponse({
                    "status": "success",
                    "data": {
                        "recognized_faces": [],
                        "attendance_records": [],
                        "total_faces_detected": 0
                    }
                })
            
            # Process each detected face
            for bbox, detected_embedding in face_detections:
                best_user_id, best_similarity = find_best_match(
                    detected_embedding, 
                    threshold=0.6
                )
                
                if best_user_id:
                    try:
                        user = User.objects.get(id=best_user_id, role='student')
                        
                        # Check if already marked present
                        existing_attendance = Attendance.objects.filter(
                            student=user,
                            session=session
                        ).first()
                        
                        if not existing_attendance:
                            # Create new attendance record
                            attendance = Attendance.objects.create(
                                student=user,
                                session=session,
                                status='present',
                                confidence_score=best_similarity,
                                capture_method='ml'
                            )
                            
                            attendance_records.append({
                                'id': attendance.id,
                                'student_id': user.id,
                                'student_name': f"{user.first_name} {user.last_name}",
                                'confidence': best_similarity
                            })
                        
                        recognized_faces.append({
                            'user_id': user.id,
                            'name': f"{user.first_name} {user.last_name}",
                            'confidence': best_similarity * 100,  # Convert to percentage
                            'bbox': bbox.to_dict(),
                            'timestamp': datetime.now().isoformat()
                        })
                        
                    except User.DoesNotExist:
                        continue
            
            return JsonResponse({
                "status": "success",
                "data": {
                    "recognized_faces": recognized_faces,
                    "attendance_records": attendance_records,
                    "total_faces_detected": len(face_detections)
                }
            })
            
        except Exception as recognition_error:
            logger.error(f"Face recognition error: {str(recognition_error)}")
            return JsonResponse({
                "status": "error", 
                "message": f"Face recognition failed: {str(recognition_error)}"
            })
        
    except Exception as e:
        logger.error(f"Error in recognize_attendance: {str(e)}")
        return JsonResponse({"status": "error", "message": str(e)})

@csrf_exempt
def delete_attendance(request, attendance_id):
    """Delete an attendance record"""
    if request.method != 'DELETE':
        return JsonResponse({"status": "error", "message": "Invalid request method"})
    
    try:
        # Get the attendance record
        try:
            attendance = Attendance.objects.get(id=attendance_id)
        except Attendance.DoesNotExist:
            return JsonResponse({"status": "error", "message": "Attendance record not found"})
        
        attendance.delete()
        
        return JsonResponse({
            "status": "success",
            "message": "Attendance record deleted successfully"
        })
        
    except Exception as e:
        logger.error(f"Error deleting attendance: {str(e)}")
        return JsonResponse({"status": "error", "message": str(e)})

@csrf_exempt
def preload_embeddings(request):
    """Manually trigger embedding preload"""
    try:
        from .face_utils import preload_all_user_embeddings, EMBEDDING_CACHE, get_model_info
        
        logger.info("Starting manual embedding preload...")
        preload_all_user_embeddings()
        
        cache_info = {}
        for user_id, embeddings in EMBEDDING_CACHE.items():
            cache_info[str(user_id)] = {
                "embedding_count": len(embeddings),
                "first_embedding_shape": embeddings[0].shape if embeddings else None
            }
        
        return JsonResponse({
            "status": "success",
            "message": "Embeddings preloaded successfully",
            "cached_users": len(EMBEDDING_CACHE),
            "cache_details": cache_info,
            "model_info": get_model_info()
        })
    except Exception as e:
        logger.error(f"Preload error: {str(e)}")
        return JsonResponse({
            "status": "error",
            "message": str(e)
        })

@require_http_methods(["POST"])
@csrf_exempt
def mark_absent_students(request, session_id):
    """
    Mark all students who were not marked present/late as absent
    This is called when stopping live recognition
    """
    try:
        # Get the session
        try:
            session = Session.objects.get(id=session_id)
            print(f"session found: {session_id}")
        except Session.DoesNotExist:
            return JsonResponse({
                "status": "error",
                "message": "Session not found"
            }, status=404)
        
        # Get all students enrolled in the session
        enrolled_students = session.students.all()
        
        if not enrolled_students.exists():
            return JsonResponse({
                "status": "error",
                "message": "No students enrolled in this session"
            }, status=400)
        
        # Get students who already have attendance records for this session
        existing_attendance = Attendance.objects.filter(
            session=session
        ).values_list('student_id', flat=True)
        
        # Find students who don't have attendance records
        absent_students = enrolled_students.exclude(id__in=existing_attendance)
        
        # Create absent records for these students
        absent_records = []
        newly_marked_count = 0
        
        for student in absent_students:
            attendance_record = Attendance.objects.create(
                session_id=session_id,
                student=student,
                status='absent',
                capture_method='manual',
                # marked_by=request.user,
                created_at=timezone.now(),
                updated_at=timezone.now(),
                notes='Automatically marked absent - not detected during session'
            )
            absent_records.append({
                'attendance_id': attendance_record.id,
                'student_id': student.id,
                'student_name': f"{student.first_name} {student.last_name}",
                'username': student.username,
                'status': 'absent'
            })
            newly_marked_count += 1
        
        # Get summary statistics
        total_students = enrolled_students.count()
        present_count = Attendance.objects.filter(
            session=session, 
            status='present'
        ).count()
        late_count = Attendance.objects.filter(
            session=session, 
            status='late'
        ).count()
        absent_count = Attendance.objects.filter(
            session=session, 
            status='absent'
        ).count()
        
        return JsonResponse({
            "status": "success",
            "message": f"Successfully marked {newly_marked_count} students as absent",
            "data": {
                "newly_marked_absent": newly_marked_count,
                "absent_records": absent_records,
                "summary": {
                    "total_students": total_students,
                    "present_count": present_count,
                    "late_count": late_count,
                    "absent_count": absent_count,
                    "attendance_rate": round((present_count / total_students * 100), 2) if total_students > 0 else 0
                }
            }
        })
        
    except Exception as e:
        return JsonResponse({
            "status": "error",
            "message": f"Error marking absent students: {str(e)}"
        }, status=500)
    