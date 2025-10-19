# Attendance System Backend

A Django REST API backend for an attendance management system with user authentication and management.

## Features

- User registration and authentication
- JWT token-based authentication
- Custom user model with role-based access
- RESTful API endpoints
- MySQL database support
- CORS enabled for frontend integration

## Setup Instructions

### 1. Environment Variables

Create a `.env` file in the root directory with the following variables:

```env
# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database Settings (MySQL)
DB_NAME=attendance_db
DB_USER=root
DB_PASSWORD=your_password_here
DB_HOST=127.0.0.1
DB_PORT=3306

# JWT Settings
ACCESS_TOKEN_LIFETIME=30
REFRESH_TOKEN_LIFETIME=1
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Database Setup

1. Create a MySQL database named `attendance_db`
2. Run migrations:
```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Create Superuser

```bash
python manage.py createsuperuser
```

### 5. Run the Server

```bash
python manage.py runserver
```

## API Endpoints

### User Registration
- **URL**: `POST /api/users/register/`
- **Body**:
```json
{
    "username": "johndoe",
    "email": "john@example.com",
    "password": "securepassword123",
    "password2": "securepassword123",
    "first_name": "John",
    "last_name": "Doe",
    "role": "student",
    "faculty": "engineering",
    "mobile_no": "+1234567890"
}
```

### User Login
- **URL**: `POST /api/users/login/`
- **Body**:
```json
{
    "email": "john@example.com",
    "password": "securepassword123"
}
```

### Response Format
Both endpoints return user information and JWT tokens (for login):

```json
{
    "message": "Login successful",
    "refresh": "refresh_token_here",
    "access": "access_token_here",
    "user": {
        "id": 1,
        "username": "johndoe",
        "email": "john@example.com",
        "first_name": "John",
        "last_name": "Doe",
        "role": "student",
        "faculty": "engineering",
        "mobile_no": "+1234567890"
    }
}
```

## User Roles

- **student**: Student user
- **teacher**: Teacher/Instructor user
- **admin**: Administrative user

## Faculties

- engineering
- science
- arts
- business
- medicine
- law

## Authentication

The API uses JWT tokens for authentication. Include the access token in the Authorization header:

```
Authorization: Bearer <access_token>
```

## Database Models

### UserProfile
- Custom user model extending Django's AbstractBaseUser
- Supports email-based authentication
- Includes academic information (role, faculty)
- Profile fields (photo, mobile number)

## Development

- Django 5.2.5
- Django REST Framework 3.16.1
- JWT authentication with djangorestframework-simplejwt
- MySQL database backend
- CORS headers for frontend integration
