# Enhanced urls.py
from django.contrib import admin
from django.urls import path, include
from .views import (
    add_Subjcts, get_Subjcts, add_Sessions, get_Sessions, 
    update_Session, delete_Session, get_ActiveSessions, add_manual_attendance
)
from . import views

urlpatterns = [
    # Subject management
    path('addsubjects/', add_Subjcts, name='add_subjects'),
    path('get-subjects/', get_Subjcts, name='get_subjects'),
    
    # Session management
    path('add-sessions/', add_Sessions, name='add_sessions'),
    path('get-sessions/', get_Sessions, name='get_sessions'),
    path("update-sessions/<int:session_id>/", update_Session, name="update_session"),
    path("delete-sessions/<int:session_id>/", delete_Session, name="delete_session"),
    path('get-activeSessions/', get_ActiveSessions, name='get_active_sessions'),
    
    # Manual attendance
    path('add-manual-attendance/', add_manual_attendance, name='add_manual_attendance'),
    
    # Face Recognition endpoints - ENHANCED
    path('recognize-attendance/', views.recognize_attendance, name='recognize_attendance'),
    path('start-live-recognition/', views.start_live_recognition, name='start_live_recognition'),
    path('process-live-frame/', views.process_live_frame, name='process_live_frame'),
    path('batch-face-recognition/', views.batch_face_recognition, name='batch_face_recognition'),
    
    # Debug and testing endpoints
    path('debug-face-recognition/', views.debug_face_recognition, name='debug_face_recognition'),
    path('test-face-matching/', views.test_face_matching, name='test_face_matching'),
    
    # Attendance management - ENHANCED
    path('attendance/<int:session_id>/', views.get_session_attendance, name='get_session_attendance'),
    path('all-attendance/', views.get_all_attendance, name='get_all_attendance'),
    path ('<int:session_id>/mark-absent/', views.mark_absent_students, name='mark_absent_students'),
    path('attendance-summary/', views.get_attendance_summary, name='get_attendance_summary'),
    path('attendance/update/<int:attendance_id>/', views.update_attendance, name='update_attendance'),
    path('attendance/delete/<int:attendance_id>/', views.delete_attendance, name='delete_attendance'),
    path('preload-embeddings/', views.preload_embeddings, name='preload_embeddings'),
]