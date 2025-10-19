from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Course, AttendanceSession

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'faculty', 'is_staff')
    list_filter = ('role', 'faculty', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'student_id')
    
    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {'fields': ('role', 'faculty', 'mobile_no', 'photo', 'student_id')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Additional Info', {'fields': ('email', 'role', 'faculty', 'mobile_no', 'student_id')}),
    )

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'faculty', 'teacher', 'created_at')
    list_filter = ('faculty', 'created_at')
    search_fields = ('name', 'code', 'teacher__username')
    filter_horizontal = ('students',)

@admin.register(AttendanceSession)
class AttendanceSessionAdmin(admin.ModelAdmin):
    list_display = ('session_name', 'course', 'teacher', 'date', 'start_time', 'end_time', 'is_active')
    list_filter = ('date', 'is_active', 'course__faculty')
    search_fields = ('session_name', 'course__name', 'course__code')

