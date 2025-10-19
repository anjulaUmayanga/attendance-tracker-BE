import cv2
import numpy as np
import mediapipe as mp
import onnxruntime as ort
import os
from typing import List, Tuple, Optional, Dict
from django.conf import settings
import logging
import pickle
from datetime import datetime, timedelta

# Set up logging
logger = logging.getLogger(__name__)

# --- MediaPipe Detector ---
mp_face_detection = mp.solutions.face_detection
mp_drawing = mp.solutions.drawing_utils

# Use higher confidence for better detection
detector = mp_face_detection.FaceDetection(model_selection=0, min_detection_confidence=0.5)

# --- MobileFaceNet ONNX ---
onnx_model = "models/mobilefacenet.onnx"

# Verify the model file exists
if not os.path.exists(onnx_model):
    raise FileNotFoundError(f"Model file not found: {onnx_model}")

try:
    ort_session = ort.InferenceSession(onnx_model)
    print(f"Successfully loaded model: {onnx_model}")
except Exception as e:
    print(f"Error loading ONNX model: {e}")
    raise

# ========== CRITICAL FIXES START HERE ==========

# Global embedding cache to avoid reloading from disk
EMBEDDING_CACHE = {}
CACHE_EXPIRY = {}
CACHE_TIMEOUT = timedelta(minutes=30)  # Cache for 30 minutes

def get_cached_embeddings(user_id: int, force_reload: bool = False) -> List[np.ndarray]:
    """
    Get cached embeddings for a user or load from disk
    CRITICAL: This prevents reloading embeddings every frame
    """
    current_time = datetime.now()
    
    # Check if cache is valid
    if not force_reload and user_id in EMBEDDING_CACHE:
        if user_id in CACHE_EXPIRY and current_time < CACHE_EXPIRY[user_id]:
            logger.debug(f"Using cached embeddings for user {user_id}")
            return EMBEDDING_CACHE[user_id]
    
    # Load fresh embeddings
    logger.info(f"Loading fresh embeddings for user {user_id}")
    embeddings = load_user_embeddings(user_id)
    
    # Cache them
    EMBEDDING_CACHE[user_id] = embeddings
    CACHE_EXPIRY[user_id] = current_time + CACHE_TIMEOUT
    
    return embeddings

def preload_all_user_embeddings():
    """
    CRITICAL: Preload all user embeddings at startup
    Call this when the Django app starts
    """
    user_uploads_path = get_user_uploads_path()
    
    if not os.path.exists(user_uploads_path):
        logger.warning(f"User uploads path not found: {user_uploads_path}")
        return
    
    logger.info("Preloading all user embeddings...")
    
    for folder_name in os.listdir(user_uploads_path):
        folder_path = os.path.join(user_uploads_path, folder_name)
        
        if not os.path.isdir(folder_path):
            continue
        
        try:
            user_id = int(folder_name)
            embeddings = get_cached_embeddings(user_id, force_reload=True)
            logger.info(f"Loaded {len(embeddings)} embeddings for user {user_id}")
        except ValueError:
            logger.warning(f"Invalid user folder: {folder_name}")
        except Exception as e:
            logger.error(f"Error loading embeddings for user {folder_name}: {e}")

# ========== END CRITICAL FIXES ==========

# Global variables for model info
MODEL_INPUT_SIZE = None
MODEL_OUTPUT_DIM = None

def debug_model_info():
    """Print model input/output information for debugging"""
    global MODEL_INPUT_SIZE, MODEL_OUTPUT_DIM
    
    print("=== ONNX Model Info ===")
    
    # Input information
    for i, input_detail in enumerate(ort_session.get_inputs()):
        print(f"Input {i}: {input_detail.name}, Shape: {input_detail.shape}, Type: {input_detail.type}")
        if i == 0:  # Primary input
            input_shape = input_detail.shape
            if len(input_shape) == 4 and input_shape[2] > 0:
                MODEL_INPUT_SIZE = input_shape[2]  # Height (assuming square input)
    
    # Output information  
    for i, output_detail in enumerate(ort_session.get_outputs()):
        print(f"Output {i}: {output_detail.name}, Shape: {output_detail.shape}, Type: {output_detail.type}")
        if i == 0:  # Primary output
            output_shape = output_detail.shape
            if len(output_shape) == 2:
                MODEL_OUTPUT_DIM = output_shape[1]
    
    print("=====================")
    
    # Validate model type
    if MODEL_OUTPUT_DIM and MODEL_OUTPUT_DIM in [128, 256, 512]:
        print(f"Face Recognition Model Detected!")
        print(f"Input size: {MODEL_INPUT_SIZE}x{MODEL_INPUT_SIZE}")
        print(f"Embedding dimension: {MODEL_OUTPUT_DIM}")
    elif MODEL_OUTPUT_DIM == 1000:
        print("WARNING: This appears to be a classification model, not face recognition!")
    else:
        print(f"Unknown model type. Output dimension: {MODEL_OUTPUT_DIM}")
    
    return MODEL_INPUT_SIZE, MODEL_OUTPUT_DIM

# Initialize model info
INPUT_SIZE, EMBEDDING_DIM = debug_model_info()

def get_user_uploads_path() -> str:
    """Get the user uploads directory path"""
    return os.path.join(settings.MEDIA_ROOT, 'user_uploads')

def get_user_image_path(user_id: int) -> str:
    """Get the path to a specific user's image directory"""
    return os.path.join(get_user_uploads_path(), str(user_id))

def list_user_images(user_id: int) -> List[str]:
    """List all images for a specific user"""
    user_path = get_user_image_path(user_id)
    
    if not os.path.exists(user_path):
        return []
    
    images = []
    for filename in os.listdir(user_path):
        if filename.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
            images.append(os.path.join(user_path, filename))
    
    return images

def assess_face_quality(face_region: np.ndarray) -> Tuple[bool, float, str]:
    """
    CRITICAL NEW FUNCTION: Assess face quality before processing
    
    Returns:
        (is_good_quality, score, reason)
    """
    try:
        # Check size
        h, w = face_region.shape[:2]
        if h < 40 or w < 40:
            return False, 0.0, "Face too small"
        
        # Check brightness
        gray = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY)
        mean_brightness = np.mean(gray)
        if mean_brightness < 30:
            return False, 0.3, "Too dark"
        if mean_brightness > 220:
            return False, 0.3, "Too bright"
        
        # Check blur (Laplacian variance)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        if laplacian_var < 50:
            return False, 0.4, "Too blurry"
        
        # Calculate overall quality score
        size_score = min(1.0, (h * w) / (80 * 80))
        brightness_score = 1.0 - abs(mean_brightness - 128) / 128
        blur_score = min(1.0, laplacian_var / 200)
        
        overall_score = (size_score + brightness_score + blur_score) / 3
        
        if overall_score < 0.5:
            return False, overall_score, "Low overall quality"
        
        return True, overall_score, "Good quality"
        
    except Exception as e:
        logger.error(f"Error in quality assessment: {e}")
        return False, 0.0, str(e)

def preprocess_face(img: np.ndarray, box, target_size: int = None) -> Tuple[np.ndarray, float]:
    """
    Enhanced face preprocessing with quality assessment
    
    Returns:
        (face_tensor, quality_score)
    """
    try:
        # Use detected input size or default to 112
        if target_size is None:
            target_size = INPUT_SIZE if INPUT_SIZE else 112
        
        h, w, _ = img.shape
        
        # Convert relative coordinates to absolute coordinates
        x1 = max(0, int(box.xmin * w))
        y1 = max(0, int(box.ymin * h))
        x2 = min(w, int((box.xmin + box.width) * w))
        y2 = min(h, int((box.ymin + box.height) * h))
        
        # Add padding around face for better context (15% expansion - reduced from 25%)
        face_w = x2 - x1
        face_h = y2 - y1
        
        # Calculate padding
        pad_w = int(face_w * 0.15)
        pad_h = int(face_h * 0.15)
        
        # Apply padding with bounds checking
        x1 = max(0, x1 - pad_w)
        y1 = max(0, y1 - pad_h)
        x2 = min(w, x2 + pad_w)
        y2 = min(h, y2 + pad_h)
        
        # Validate bounding box
        if x2 <= x1 or y2 <= y1:
            raise ValueError(f"Invalid bounding box: ({x1}, {y1}, {x2}, {y2})")
        
        # Extract face region
        face = img[y1:y2, x1:x2]
        
        # Check if face region is valid
        if face.size == 0:
            raise ValueError("Empty face region extracted")
        
        # CRITICAL: Assess face quality
        is_good, quality_score, reason = assess_face_quality(face)
        if not is_good:
            logger.warning(f"Low quality face: {reason} (score: {quality_score:.2f})")
            # Still process but return quality score for filtering
        
        # Resize to target size with proper interpolation
        face_resized = cv2.resize(face, (target_size, target_size), 
                                interpolation=cv2.INTER_CUBIC)
        
        # Convert BGR to RGB
        face_rgb = cv2.cvtColor(face_resized, cv2.COLOR_BGR2RGB)
        
        # Enhanced preprocessing for MobileFaceNet
        # Normalize to [-1, 1] range
        face_normalized = (face_rgb.astype(np.float32) / 127.5) - 1.0
        
        # Convert HWC to CHW format
        face_chw = np.transpose(face_normalized, (2, 0, 1))
        
        # Add batch dimension: (1, C, H, W)
        face_tensor = np.expand_dims(face_chw, axis=0)
        
        return face_tensor, quality_score
        
    except Exception as e:
        logger.error(f"Error in preprocess_face: {str(e)}")
        raise

def get_embedding(face_tensor: np.ndarray) -> np.ndarray:
    """
    Enhanced MobileFaceNet inference with proper error handling
    """
    try:
        # Get input name dynamically
        input_name = ort_session.get_inputs()[0].name
        
        # Prepare input dictionary
        ort_inputs = {input_name: face_tensor}
        
        # Run inference
        outputs = ort_session.run(None, ort_inputs)
        emb = outputs[0]
        
        # Flatten the embedding
        emb_flat = emb.flatten()
        
        # L2 normalize the embedding (CRITICAL for face recognition)
        emb_norm = emb_flat / (np.linalg.norm(emb_flat) + 1e-8)
        
        return emb_norm
        
    except Exception as e:
        logger.error(f"Error in get_embedding: {str(e)}")
        raise

def cosine_similarity(emb1: np.ndarray, emb2: np.ndarray) -> float:
    """
    Calculate cosine similarity between two embeddings
    """
    # Ensure embeddings are normalized
    emb1_norm = emb1 / (np.linalg.norm(emb1) + 1e-8)
    emb2_norm = emb2 / (np.linalg.norm(emb2) + 1e-8)
    
    # Calculate cosine similarity
    similarity = np.dot(emb1_norm, emb2_norm)
    
    return float(similarity)

def compare_faces(emb1: np.ndarray, emb2: np.ndarray, threshold: float = 0.75) -> Tuple[bool, float]:
    """
    Compare two face embeddings
    INCREASED threshold from 0.6 to 0.75 for better accuracy
    """
    similarity = cosine_similarity(emb1, emb2)
    is_match = similarity >= threshold
    
    return is_match, similarity

class BoundingBox:
    """Enhanced bounding box class"""
    def __init__(self, rel_box, img_shape: Tuple[int, int, int]):
        h, w, _ = img_shape
        self.xmin = max(0, int(rel_box.xmin * w))
        self.ymin = max(0, int(rel_box.ymin * h))
        self.width = int(rel_box.width * w)
        self.height = int(rel_box.height * h)
        self.xmax = self.xmin + self.width
        self.ymax = self.ymin + self.height
        
        # Confidence from detection
        self.confidence = getattr(rel_box, 'confidence', 0.0)
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return {
            'x': self.xmin,
            'y': self.ymin,
            'width': self.width,
            'height': self.height,
            'confidence': self.confidence
        }

def detect_and_embed(frame: np.ndarray, min_confidence: float = 0.6, 
                     min_quality: float = 0.5) -> List[Tuple[BoundingBox, np.ndarray]]:
    """
    Enhanced face detection and embedding extraction with quality filtering
    INCREASED min_confidence from 0.5 to 0.6
    """
    try:
        # Convert BGR to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Detect faces
        results = detector.process(rgb_frame)
        
        embeddings = []
        
        if results.detections:
            logger.info(f"Detected {len(results.detections)} faces")
            
            for i, det in enumerate(results.detections):
                try:
                    box = det.location_data.relative_bounding_box
                    
                    # Get detection confidence
                    confidence = det.score[0] if det.score else 0.0
                    
                    # Skip low confidence detections
                    if confidence < min_confidence:
                        logger.debug(f"Skipping face {i+1}: low detection confidence ({confidence:.3f})")
                        continue
                    
                    # Preprocess face WITH quality check
                    face_tensor, quality_score = preprocess_face(frame, box)
                    
                    # CRITICAL: Skip low quality faces
                    if quality_score < min_quality:
                        logger.warning(f"Skipping face {i+1}: low quality ({quality_score:.3f})")
                        continue
                    
                    # Get embedding
                    emb = get_embedding(face_tensor)
                    
                    # Create enhanced bounding box
                    bbox = BoundingBox(box, frame.shape)
                    bbox.confidence = confidence
                    
                    embeddings.append((bbox, emb))
                    logger.debug(f"Successfully processed face {i+1} (conf: {confidence:.3f}, quality: {quality_score:.3f})")
                    
                except Exception as face_error:
                    logger.error(f"Error processing face {i+1}: {str(face_error)}")
                    continue
        
        logger.info(f"Returning {len(embeddings)} high-quality face embeddings")
        return embeddings
        
    except Exception as e:
        logger.error(f"Error in detect_and_embed: {str(e)}")
        raise

def load_user_embeddings(user_id: int) -> List[np.ndarray]:
    """
    Load all embeddings for a specific user from their reference images
    """
    embeddings = []
    user_images = list_user_images(user_id)
    
    logger.info(f"Loading embeddings for user {user_id} from {len(user_images)} images")
    
    for img_path in user_images:
        try:
            # Load image
            img = cv2.imread(img_path)
            if img is None:
                logger.warning(f"Could not load image: {img_path}")
                continue
            
            # Get embeddings from the image with HIGHER quality threshold
            face_detections = detect_and_embed(img, min_confidence=0.5, min_quality=0.6)
            
            # Add all detected face embeddings
            for _, embedding in face_detections:
                embeddings.append(embedding)
                logger.debug(f"Added embedding from {os.path.basename(img_path)}")
                
        except Exception as e:
            logger.error(f"Error processing reference image {img_path}: {str(e)}")
            continue
    
    logger.info(f"Loaded {len(embeddings)} high-quality embeddings for user {user_id}")
    return embeddings

def find_best_match(detected_embedding: np.ndarray, threshold: float = 0.75,
                   top_k: int = 3) -> Tuple[Optional[int], float]:
    """
    Find the best matching user for a detected face
    INCREASED threshold from 0.6 to 0.75 for better accuracy
    Added top_k averaging for more robust matching
    
    Args:
        detected_embedding: Embedding vector from detected face
        threshold: Minimum similarity threshold (INCREASED to 0.75)
        top_k: Number of top matches to average for decision
        
    Returns:
        Tuple of (user_id, best_similarity) or (None, 0.0) if no match
    """
    user_matches = {}  # user_id -> list of similarities
    
    user_uploads_path = get_user_uploads_path()
    
    if not os.path.exists(user_uploads_path):
        logger.error(f"User uploads directory not found: {user_uploads_path}")
        return None, 0.0
    
    # Iterate through all user folders
    for folder_name in os.listdir(user_uploads_path):
        folder_path = os.path.join(user_uploads_path, folder_name)
        
        if not os.path.isdir(folder_path):
            continue
            
        try:
            user_id = int(folder_name)
        except ValueError:
            continue
        
        # CRITICAL: Use cached embeddings instead of reloading
        user_embeddings = get_cached_embeddings(user_id)
        
        if not user_embeddings:
            continue
        
        # Compare with all user embeddings
        similarities = []
        for ref_embedding in user_embeddings:
            _, similarity = compare_faces(detected_embedding, ref_embedding, threshold)
            similarities.append(similarity)
        
        if similarities:
            user_matches[user_id] = similarities
    
    # Find best match using top-k averaging
    best_user_id = None
    best_avg_similarity = 0.0
    
    for user_id, similarities in user_matches.items():
        # Sort and take top-k similarities
        top_similarities = sorted(similarities, reverse=True)[:top_k]
        avg_similarity = np.mean(top_similarities)
        
        logger.debug(f"User {user_id}: top-{len(top_similarities)} avg = {avg_similarity:.4f}, "
                    f"max = {max(similarities):.4f}, all = {[f'{s:.3f}' for s in sorted(similarities, reverse=True)[:5]]}")
        
        if avg_similarity > best_avg_similarity and avg_similarity >= threshold:
            best_avg_similarity = avg_similarity
            best_user_id = user_id
    
    if best_user_id:
        logger.info(f"✓ MATCH: User {best_user_id} with avg similarity {best_avg_similarity:.4f}")
    else:
        logger.info(f"✗ NO MATCH: Best score {best_avg_similarity:.4f} below threshold {threshold}")
    
    return best_user_id, best_avg_similarity

def validate_model() -> bool:
    """Enhanced model validation"""
    try:
        print("Validating model...")
        
        input_shape = ort_session.get_inputs()[0].shape
        output_shape = ort_session.get_outputs()[0].shape
        
        print(f"Model input shape: {input_shape}")
        print(f"Model output shape: {output_shape}")
        
        # Create test tensor
        if len(input_shape) == 4:
            batch_size = 1
            channels = input_shape[1] if input_shape[1] != -1 else 3
            height = input_shape[2] if input_shape[2] != -1 else 112
            width = input_shape[3] if input_shape[3] != -1 else 112
        else:
            raise ValueError(f"Unexpected input shape format: {input_shape}")
        
        test_tensor = np.random.randn(batch_size, channels, height, width).astype(np.float32)
        
        # Run test inference
        input_name = ort_session.get_inputs()[0].name
        ort_inputs = {input_name: test_tensor}
        
        output = ort_session.run(None, ort_inputs)
        print(f"Model test successful! Output shape: {[o.shape for o in output]}")
        
        output_dim = output[0].shape[1]
        if output_dim in [128, 256, 512, 1024]:
            print(f"✓ Valid face recognition model! Embedding dimension: {output_dim}")
            return True
        else:
            print(f"⚠ Unusual output dimension: {output_dim}")
            return True
        
    except Exception as e:
        print(f"✗ Model validation failed: {str(e)}")
        return False

def get_model_info() -> dict:
    """Get comprehensive model information"""
    return {
        "input_size": INPUT_SIZE,
        "embedding_dim": EMBEDDING_DIM,
        "model_path": onnx_model,
        "model_exists": os.path.exists(onnx_model),
        "model_size_mb": os.path.getsize(onnx_model) / (1024 * 1024) if os.path.exists(onnx_model) else 0,
        "cached_users": len(EMBEDDING_CACHE)
    }

def debug_user_folder(user_id: int) -> Dict:
    """Debug information for a specific user folder"""
    user_path = get_user_image_path(user_id)
    images = list_user_images(user_id)
    
    debug_info = {
        "user_id": user_id,
        "folder_path": user_path,
        "folder_exists": os.path.exists(user_path),
        "total_images": len(images),
        "images": [os.path.basename(img) for img in images],
        "face_detection_results": []
    }
    
    # Test face detection on each image
    for img_path in images:
        try:
            img = cv2.imread(img_path)
            if img is None:
                continue
                
            embeddings = detect_and_embed(img, min_confidence=0.5, min_quality=0.5)
            debug_info["face_detection_results"].append({
                "image": os.path.basename(img_path),
                "faces_detected": len(embeddings),
                "image_shape": list(img.shape)
            })
        except Exception as e:
            debug_info["face_detection_results"].append({
                "image": os.path.basename(img_path),
                "error": str(e)
            })
    
    return debug_info

# Initialize on import
if __name__ == "__main__" or True:  # Always run on import
    print("=== Enhanced Face Utility with Fixes ===")
    is_valid = validate_model()
    
    if is_valid:
        print("✓ Face recognition system ready!")
        print(f"  - Threshold: 0.75 (75%)")
        print(f"  - Min detection confidence: 0.6")
        print(f"  - Min face quality: 0.5")
        print(f"  - Top-K averaging: 3")
        print("\nCall preload_all_user_embeddings() at Django startup!")