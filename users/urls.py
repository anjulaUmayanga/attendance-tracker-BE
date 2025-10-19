from django.urls import path

from accounts import views
from .views import (
    register_user, LoginView,
    get_users_by_role, get_students_by_faculty,
    user_profile, deleteUser, get_user_by_id, update_user, delete_user_image,getStatus,getAllFaculties,get_current_user_details,get_student_attendance_details
)
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

urlpatterns = [
    # Authentication
    path('register/', register_user, name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('profile/', user_profile, name='user_profile'),
   
    # User Management
    path('role/<str:role>/', get_users_by_role, name='users_by_role'),
    path('students/faculty/<str:faculty>/', get_students_by_faculty, name='students_by_faculty'),
    path('delete/<int:id>/', deleteUser, name='user_detail'),
    
    path('<int:user_id>/', get_user_by_id, name='get_user_by_id'),
    path('<int:user_id>/update/', update_user, name='update_user'),
    path('images/<int:image_id>/delete/', delete_user_image, name='delete_user_image'),
    path('stats/',getStatus,name="student status"),
    path('faculty/',getAllFaculties,name="get Faculties"),
   path('me/', get_current_user_details, name='current_user_details'),
   path('attendance-details/', get_student_attendance_details, name='student_attendance_details'),
   
]
