from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from .models import Course, AttendanceSession

User = get_user_model()

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()

class UserProfileSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'name', 'first_name', 'last_name', 'role', 
                 'faculty', 'mobile_no', 'photo', 'student_id', 'date_joined')
        read_only_fields = ('id', 'date_joined')
    
    def get_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip()
