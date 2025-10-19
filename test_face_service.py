# test_face_detection.py
# Run this in Django shell: python manage.py shell
# Then: exec(open('test_face_detection.py').read())

import os
import cv2
from django.conf import settings
from attendance.face_utils import detect_and_embed, test_single_face

def test_folder_structure():
    """Test and display your folder structure"""
    print("=== Testing Folder Structure ===")
    
    media_root = settings.MEDIA_ROOT
    user_uploads_path = os.path.join(media_root, 'user_uploads')
    
    print(f"Media root: {media_root}")
    print(f"User uploads path: {user_uploads_path}")
    print(f"User uploads exists: {os.path.exists(user_uploads_path)}")
    
    if os.path.exists(user_uploads_path):
        print("\nStudent folders found:")
        for folder in os.listdir(user_uploads_path):
            folder_path = os.path.join(user_uploads_path, folder)
            if os.path.isdir(folder_path):
                images = [f for f in os.listdir(folder_path) 
                         if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                print(f"  - Student {folder}: {len(images)} images")
                for img in images[:3]:  # Show first 3 images
                    print(f"    * {img}")
    else:
        print("❌ user_uploads folder not found!")
    
    return user_uploads_path

def test_student_11_detection():
    """Test face detection on student 11's images"""
    print("\n=== Testing Face Detection for Student 11 ===")
    
    user_uploads_path = os.path.join(settings.MEDIA_ROOT, 'user_uploads')
    student_11_path = os.path.join(user_uploads_path, '11')
    
    if not os.path.exists(student_11_path):
        print(f"❌ Student 11 folder not found: {student_11_path}")
        return
    
    print(f"Student 11 folder: {student_11_path}")
    
    images = [f for f in os.listdir(student_11_path) 
             if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    
    if not images:
        print("❌ No images found in student 11 folder")
        return
    
    print(f"Found {len(images)} images: {images}")
    
    for img_file in images:
        img_path = os.path.join(student_11_path, img_file)
        print(f"\n--- Testing {img_file} ---")
        
        try:
            # Test with our face_utils function
            embeddings = test_single_face(img_path)
            
            if embeddings:
                print(f"✅ {img_file}: {len(embeddings)} faces detected")
                for i, (bbox, emb) in enumerate(embeddings):
                    print(f"   Face {i+1}: confidence={bbox.confidence:.3f}, embedding_dim={len(emb)}")
            else:
                print(f"❌ {img_file}: No faces detected")
                
        except Exception as e:
            print(f"❌ {img_file}: Error - {str(e)}")

def test_image_loading():
    """Test basic image loading"""
    print("\n=== Testing Image Loading ===")
    
    user_uploads_path = os.path.join(settings.MEDIA_ROOT, 'user_uploads')
    student_11_path = os.path.join(user_uploads_path, '11')
    
    if not os.path.exists(student_11_path):
        print(f"❌ Student 11 folder not found")
        return
    
    images = [f for f in os.listdir(student_11_path) 
             if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    
    for img_file in images[:2]:  # Test first 2 images
        img_path = os.path.join(student_11_path, img_file)
        print(f"Testing {img_file}:")
        
        try:
            img = cv2.imread(img_path)
            if img is None:
                print(f"  ❌ Could not load image")
            else:
                print(f"  ✅ Loaded successfully - Shape: {img.shape}")
        except Exception as e:
            print(f"  ❌ Error loading: {str(e)}")

def full_test():
    """Run all tests"""
    print("🔍 Starting comprehensive face detection test...")
    
    test_folder_structure()
    test_image_loading()
    test_student_11_detection()
    
    print("\n=== Test Complete ===")

# Run the test
if __name__ == "__main__":
    full_test()