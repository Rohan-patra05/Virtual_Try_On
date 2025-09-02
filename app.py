import os
import cv2
import time
import numpy as np
from PIL import Image
import streamlit as st
import mediapipe as mp
from utils.filter_utils import load_png_with_alpha, apply_filter

# Config
WINDOW_TITLE = "Virtual Try-On App (Multi-Filters)"
OUTPUT_DIR = "outputs"
FILTERS_DIR = "filters"
CAM_INDEX = 0

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Map filters: Name -> (file_path, kind)
FILTER_MAP = {
    "Glasses": (os.path.join(FILTERS_DIR, "glasses.png"), "glasses"),
    "Moustache": (os.path.join(FILTERS_DIR, "moustache.png"), "moustache"),
    "Hat": (os.path.join(FILTERS_DIR, "hat.png"), "hat"),
}

# MediaPipe setup
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(refine_landmarks=True, max_num_faces=1)

# Streamlit UI
st.set_page_config(page_title=WINDOW_TITLE, layout="wide")
st.title(WINDOW_TITLE)

# Sidebar options
st.sidebar.header("Select Filters")
selected_filters = []
for name in FILTER_MAP.keys():
    if st.sidebar.checkbox(name):
        selected_filters.append(name)

# Custom filter uploader
st.sidebar.subheader("Upload Custom PNG/JPG Filter")
uploaded_file = st.sidebar.file_uploader("Choose a Filter Image", type=["png", "jpg", "jpeg"])

# Load default filters
preloaded_filters = {}
for name, (path, kind) in FILTER_MAP.items():
    img = load_png_with_alpha(path)
    preloaded_filters[name] = (img, kind)

# If custom filter uploaded, replace the selected filter image
if uploaded_file:
    for name in selected_filters:
        _, kind = FILTER_MAP[name]
        custom_img = Image.open(uploaded_file).convert("RGBA")
        preloaded_filters[name] = (np.array(custom_img), kind)
        st.sidebar.success(f"Custom filter loaded for {name}")

# Capture state
if "capture" not in st.session_state:
    st.session_state.capture = False

# Buttons
if st.sidebar.button("📸 Capture & Save"):
    st.session_state.capture = True

stop_btn = st.sidebar.button("🛑 Stop Camera")

# Webcam stream
cap = cv2.VideoCapture(CAM_INDEX)
frame_placeholder = st.empty()
preview_placeholder = st.sidebar.empty()  # For preview after capture

while cap.isOpened():
    ret, frame_bgr = cap.read()
    if not ret:
        st.warning("Unable to read from webcam.")
        break

    # Convert to RGB for mediapipe
    frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    results = face_mesh.process(frame_rgb)

    # Apply filters if landmarks detected
    if results.multi_face_landmarks:
        landmarks = results.multi_face_landmarks[0].landmark
        for name in selected_filters:
            filter_img, kind = preloaded_filters.get(name, (None, None))
            if filter_img is not None:
                frame_bgr = apply_filter(frame_bgr, landmarks, filter_img, kind)

    # Convert back to RGB for display
    frame_rgb_disp = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)

    # Show in Streamlit
    frame_placeholder.image(frame_rgb_disp, channels="RGB")

    # Handle capture
    if st.session_state.capture:
        ts = time.strftime("%Y%m%d_%H%M%S")
        out_path = os.path.join(OUTPUT_DIR, f"capture_{ts}.png")
        cv2.imwrite(out_path, cv2.cvtColor(frame_rgb_disp, cv2.COLOR_RGB2BGR))
        st.sidebar.success(f"Saved: {out_path}")
        preview_placeholder.image(frame_rgb_disp, caption="Captured Image", channels="RGB")
        st.session_state.capture = False  # Reset after one save

    if stop_btn:
        break

cap.release()







# import os
# import cv2
# import time
# import numpy as np
# from PIL import Image, ImageFilter, ImageEnhance
# import streamlit as st
# import mediapipe as mp
# from typing import Tuple, Optional
# import math

# # Config
# WINDOW_TITLE = "Realistic Virtual Try-On App"
# OUTPUT_DIR = "outputs"
# FILTERS_DIR = "filters"
# CAM_INDEX = 0

# os.makedirs(OUTPUT_DIR, exist_ok=True)

# # Enhanced filter map with positioning data
# FILTER_MAP = {
#     "Glasses": {
#         "path": os.path.join(FILTERS_DIR, "glasses.png"), 
#         "kind": "glasses",
#         "anchor_points": [33, 263],  # Left and right eye corners
#         "scale_factor": 1.2,
#         "offset": (0, -10)
#     },
#     "Sunglasses": {
#         "path": os.path.join(FILTERS_DIR, "sunglasses.png"), 
#         "kind": "glasses",
#         "anchor_points": [33, 263],
#         "scale_factor": 1.3,
#         "offset": (0, -15)
#     },
#     "Moustache": {
#         "path": os.path.join(FILTERS_DIR, "moustache.png"), 
#         "kind": "moustache",
#         "anchor_points": [19, 20],  # Nose base points
#         "scale_factor": 0.8,
#         "offset": (0, 15)
#     },
#     "Hat": {
#         "path": os.path.join(FILTERS_DIR, "hat.png"), 
#         "kind": "hat",
#         "anchor_points": [10, 151],  # Forehead points
#         "scale_factor": 1.5,
#         "offset": (0, -50)
#     },
#     "Earrings": {
#         "path": os.path.join(FILTERS_DIR, "earrings.png"), 
#         "kind": "earrings",
#         "anchor_points": [234, 454],  # Ear points
#         "scale_factor": 0.6,
#         "offset": (0, 0)
#     }
# }

# # MediaPipe setup
# mp_face_mesh = mp.solutions.face_mesh
# face_mesh = mp_face_mesh.FaceMesh(
#     refine_landmarks=True, 
#     max_num_faces=1,
#     min_detection_confidence=0.7,
#     min_tracking_confidence=0.5
# )

# def load_png_with_alpha(image_path: str) -> Optional[np.ndarray]:
#     """Load PNG image with alpha channel support"""
#     try:
#         if os.path.exists(image_path):
#             img = Image.open(image_path).convert("RGBA")
#             return np.array(img)
#         else:
#             st.warning(f"Filter image not found: {image_path}")
#             return None
#     except Exception as e:
#         st.error(f"Error loading {image_path}: {e}")
#         return None

# def create_default_filter(filter_kind: str, width: int = 200, height: int = 100) -> np.ndarray:
#     """Create a default filter when image file is missing"""
#     filter_img = np.zeros((height, width, 4), dtype=np.uint8)
    
#     if filter_kind == "glasses":
#         # Create simple glasses shape
#         cv2.ellipse(filter_img, (width//4, height//2), (30, 20), 0, 0, 360, (0, 0, 0, 255), 2)
#         cv2.ellipse(filter_img, (3*width//4, height//2), (30, 20), 0, 0, 360, (0, 0, 0, 255), 2)
#         cv2.line(filter_img, (width//4 + 30, height//2), (3*width//4 - 30, height//2), (0, 0, 0, 255), 2)
    
#     elif filter_kind == "moustache":
#         # Create simple moustache shape
#         pts = np.array([[width//2-40, height//2], [width//2-20, height//2-10], 
#                        [width//2, height//2-5], [width//2+20, height//2-10], 
#                        [width//2+40, height//2]], np.int32)
#         cv2.fillPoly(filter_img, [pts], (139, 69, 19, 255))
    
#     elif filter_kind == "hat":
#         # Create simple hat shape
#         cv2.ellipse(filter_img, (width//2, height-20), (width//2-20, 15), 0, 0, 360, (255, 0, 0, 255), -1)
#         cv2.rectangle(filter_img, (20, 20, width-20, height-30), (255, 0, 0, 255), -1)
    
#     elif filter_kind == "earrings":
#         # Create simple earring dots
#         cv2.circle(filter_img, (50, height//2), 15, (255, 215, 0, 255), -1)
#         cv2.circle(filter_img, (width-50, height//2), 15, (255, 215, 0, 255), -1)
    
#     return filter_img

# def calculate_distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
#     """Calculate Euclidean distance between two points"""
#     return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

# def calculate_angle(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
#     """Calculate angle between two points in degrees"""
#     return math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))

# def adjust_lighting(filter_img: np.ndarray, face_brightness: float) -> np.ndarray:
#     """Adjust filter lighting to match face brightness"""
#     if face_brightness < 80:  # Dark conditions
#         enhancer = ImageEnhance.Brightness(Image.fromarray(filter_img))
#         filter_img = np.array(enhancer.enhance(0.7))
#     elif face_brightness > 180:  # Bright conditions
#         enhancer = ImageEnhance.Brightness(Image.fromarray(filter_img))
#         filter_img = np.array(enhancer.enhance(1.3))
    
#     return filter_img

# def add_shadow_effect(frame: np.ndarray, x: int, y: int, w: int, h: int, 
#                      filter_kind: str) -> np.ndarray:
#     """Add realistic shadow effects for certain filters"""
#     if filter_kind in ["hat", "glasses"]:
#         shadow_offset = 3
#         shadow_alpha = 0.2
        
#         # Create shadow region
#         shadow_y = min(y + h + shadow_offset, frame.shape[0])
#         shadow_region = frame[y+h:shadow_y, x:x+w]
        
#         if shadow_region.size > 0:
#             # Darken the shadow region
#             shadow_region = (shadow_region * (1 - shadow_alpha)).astype(np.uint8)
#             frame[y+h:shadow_y, x:x+w] = shadow_region
    
#     return frame

# def apply_realistic_filter(frame: np.ndarray, landmarks, filter_data: dict, 
#                           filter_img: np.ndarray) -> np.ndarray:
#     """Apply filter with realistic positioning and effects"""
#     if filter_img is None:
#         return frame
        
#     h, w, _ = frame.shape
#     filter_kind = filter_data["kind"]
#     anchor_points = filter_data["anchor_points"]
#     scale_factor = filter_data["scale_factor"]
#     offset = filter_data["offset"]
    
#     # Get landmark coordinates
#     if len(anchor_points) >= 2:
#         p1 = landmarks[anchor_points[0]]
#         p2 = landmarks[anchor_points[1]]
        
#         x1, y1 = int(p1.x * w), int(p1.y * h)
#         x2, y2 = int(p2.x * w), int(p2.y * h)
        
#         # Calculate center point and dimensions
#         center_x = (x1 + x2) // 2 + offset[0]
#         center_y = (y1 + y2) // 2 + offset[1]
        
#         # Calculate filter size based on face proportions
#         face_width = calculate_distance((x1, y1), (x2, y2))
#         filter_width = int(face_width * scale_factor)
#         filter_height = int(filter_img.shape[0] * filter_width / filter_img.shape[1])
        
#         # Calculate rotation angle for glasses and hats
#         rotation_angle = 0
#         if filter_kind in ["glasses", "sunglasses", "hat"]:
#             rotation_angle = calculate_angle((x1, y1), (x2, y2))
        
#         # Resize filter
#         filter_resized = cv2.resize(filter_img, (filter_width, filter_height))
        
#         # Rotate filter if needed
#         if abs(rotation_angle) > 2:  # Only rotate if angle is significant
#             rotation_matrix = cv2.getRotationMatrix2D(
#                 (filter_width//2, filter_height//2), rotation_angle, 1
#             )
#             filter_resized = cv2.warpAffine(filter_resized, rotation_matrix, 
#                                           (filter_width, filter_height))
        
#         # Calculate face brightness for lighting adjustment
#         face_roi = frame[max(0, center_y-50):min(h, center_y+50),
#                         max(0, center_x-50):min(w, center_x+50)]
#         face_brightness = np.mean(cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)) if face_roi.size > 0 else 128
        
#         # Adjust filter lighting
#         filter_resized = adjust_lighting(filter_resized, face_brightness)
        
#         # Calculate position for overlay
#         start_x = max(0, center_x - filter_width // 2)
#         start_y = max(0, center_y - filter_height // 2)
#         end_x = min(w, start_x + filter_width)
#         end_y = min(h, start_y + filter_height)
        
#         # Adjust filter size if it goes beyond frame boundaries
#         actual_width = end_x - start_x
#         actual_height = end_y - start_y
        
#         if actual_width > 0 and actual_height > 0:
#             filter_cropped = filter_resized[:actual_height, :actual_width]
            
#             # Add shadow effect before applying filter
#             frame = add_shadow_effect(frame, start_x, start_y, actual_width, 
#                                     actual_height, filter_kind)
            
#             # Enhanced alpha blending with edge smoothing
#             if filter_cropped.shape[2] == 4:  # Has alpha channel
#                 alpha = filter_cropped[:, :, 3] / 255.0
                
#                 # Apply gaussian blur to alpha for smoother edges
#                 alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
                
#                 alpha_3d = np.stack([alpha] * 3, axis=2)
                
#                 roi = frame[start_y:end_y, start_x:end_x]
#                 filter_rgb = filter_cropped[:, :, :3]
                
#                 # Color correction for better blending
#                 if filter_kind == "glasses" and face_brightness > 150:
#                     # Reduce reflection on glasses in bright conditions
#                     filter_rgb = (filter_rgb * 0.9).astype(np.uint8)
                
#                 blended = roi * (1 - alpha_3d) + filter_rgb * alpha_3d
#                 frame[start_y:end_y, start_x:end_x] = blended.astype(np.uint8)
#             else:
#                 # Fallback for images without alpha
#                 frame[start_y:end_y, start_x:end_x] = filter_cropped[:, :, :3]
    
#     return frame

# # Streamlit UI
# st.set_page_config(page_title=WINDOW_TITLE, layout="wide")

# # Custom CSS for better styling
# st.markdown("""
# <style>
#     .main-header {
#         text-align: center;
#         color: #2E86AB;
#         font-size: 2.5rem;
#         margin-bottom: 1rem;
#     }
#     .filter-section {
#         background-color: #f0f2f6;
#         padding: 1rem;
#         border-radius: 10px;
#         margin-bottom: 1rem;
#     }
# </style>
# """, unsafe_allow_html=True)

# st.markdown('<h1 class="main-header">🎭 Realistic Virtual Try-On App</h1>', unsafe_allow_html=True)

# # Create columns for better layout
# col1, col2 = st.columns([2, 1])

# with col2:
#     st.markdown('<div class="filter-section">', unsafe_allow_html=True)
#     st.header("🎨 Filters & Settings")
    
#     # Check if filters folder exists
#     if not os.path.exists(FILTERS_DIR):
#         st.error(f"❌ Filters folder '{FILTERS_DIR}' not found!")
#         st.info("📁 Please create a 'filters' folder and add your filter images:")
#         st.code("""
# Required filter files:
# - filters/glasses.png
# - filters/sunglasses.png  
# - filters/moustache.png
# - filters/hat.png
# - filters/earrings.png
#         """)
#         st.info("💡 The app will use default shapes if images are missing.")
    
#     # Filter selection
#     st.subheader("Select Filters")
#     selected_filters = []
#     for name in FILTER_MAP.keys():
#         if st.checkbox(name, key=f"filter_{name}"):
#             selected_filters.append(name)
    
#     # Realism settings
#     st.subheader("⚙️ Realism Settings")
#     enable_lighting = st.checkbox("Auto Lighting Adjustment", value=True)
#     enable_shadows = st.checkbox("Shadow Effects", value=True)
#     enable_rotation = st.checkbox("Auto Rotation Correction", value=True)
    
#     # Custom filter uploader
#     st.subheader("📁 Upload Custom Filter")
#     uploaded_file = st.file_uploader("Choose PNG/JPG with transparency", 
#                                    type=["png", "jpg", "jpeg"])
    
#     if uploaded_file:
#         custom_filter_type = st.selectbox("Filter Type:", 
#                                         ["glasses", "moustache", "hat", "earrings"])
    
#     # Camera controls
#     st.subheader("📷 Camera Controls")
#     capture_btn = st.button("📸 Capture Photo", type="primary")
#     stop_btn = st.button("🛑 Stop Camera", type="secondary")
    
#     # Help section for setting up filters
#     with st.expander("📋 Setup Instructions"):
#         st.write("**To use custom filter images:**")
#         st.write("1. Create a folder named 'filters' in your project directory")
#         st.write("2. Add PNG images with transparent backgrounds:")
        
#         folder_structure = """
#         your-project/
#         ├── filters/
#         │   ├── glasses.png
#         │   ├── sunglasses.png
#         │   ├── moustache.png
#         │   ├── hat.png
#         │   └── earrings.png
#         ├── outputs/
#         └── your_app.py
#         """
#         st.code(folder_structure)
        
#         st.write("**Tips for best results:**")
#         st.write("• Use PNG format with transparent background")
#         st.write("• Keep images reasonably sized (200-500px)")
#         st.write("• Ensure good contrast for visibility")
    
#     st.markdown('</div>', unsafe_allow_html=True)

# # Load filters
# @st.cache_data
# def load_filters():
#     filters = {}
#     missing_filters = []
    
#     for name, data in FILTER_MAP.items():
#         img = load_png_with_alpha(data["path"])
#         if img is not None:
#             filters[name] = (img, data)
#         else:
#             # Create default filter if image file is missing
#             default_img = create_default_filter(data["kind"])
#             filters[name] = (default_img, data)
#             missing_filters.append(name)
    
#     if missing_filters:
#         st.sidebar.warning(f"⚠️ Using default filters for: {', '.join(missing_filters)}")
#         st.sidebar.info("💡 Add your own filter images to the 'filters' folder!")
    
#     return filters

# preloaded_filters = load_filters()

# # Handle custom filter upload
# if uploaded_file:
#     try:
#         custom_img = Image.open(uploaded_file).convert("RGBA")
#         custom_array = np.array(custom_img)
        
#         # Replace selected filter with custom image
#         for name in selected_filters:
#             if FILTER_MAP[name]["kind"] == custom_filter_type:
#                 preloaded_filters[name] = (custom_array, FILTER_MAP[name])
#                 st.success(f"Custom {custom_filter_type} loaded for {name}")
#                 break
#     except Exception as e:
#         st.error(f"Error loading custom filter: {e}")

# # Capture state
# if "capture" not in st.session_state:
#     st.session_state.capture = False

# if capture_btn:
#     st.session_state.capture = True

# # Main camera feed
# with col1:
#     st.subheader("📹 Live Preview")
#     frame_placeholder = st.empty()
    
#     # Performance metrics
#     metrics_placeholder = st.empty()

# # Camera processing
# @st.cache_resource
# def get_camera():
#     return cv2.VideoCapture(CAM_INDEX)

# cap = get_camera()

# if not cap.isOpened():
#     st.error("Cannot access camera. Please check your camera permissions.")
#     st.stop()

# # Processing loop
# frame_count = 0
# fps_start_time = time.time()

# while True:
#     ret, frame_bgr = cap.read()
#     if not ret:
#         st.warning("Unable to read from webcam.")
#         break
    
#     # Flip frame horizontally for mirror effect
#     frame_bgr = cv2.flip(frame_bgr, 1)
    
#     # Convert to RGB for mediapipe
#     frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
#     results = face_mesh.process(frame_rgb)
    
#     # Apply filters if face detected
#     if results.multi_face_landmarks:
#         landmarks = results.multi_face_landmarks[0].landmark
        
#         for name in selected_filters:
#             filter_img, filter_data = preloaded_filters.get(name, (None, None))
#             if filter_img is not None:
#                 # Apply settings
#                 if not enable_lighting:
#                     filter_data = filter_data.copy()
#                 if not enable_shadows:
#                     filter_data = filter_data.copy()
#                 if not enable_rotation:
#                     filter_data = filter_data.copy()
#                     filter_data["anchor_points"] = filter_data["anchor_points"][:1] * 2
                
#                 frame_bgr = apply_realistic_filter(frame_bgr, landmarks, 
#                                                  filter_data, filter_img)
    
#     # Convert back to RGB for display
#     frame_rgb_display = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    
#     # Calculate FPS
#     frame_count += 1
#     if frame_count % 30 == 0:
#         fps = 30 / (time.time() - fps_start_time)
#         fps_start_time = time.time()
        
#         # Display metrics
#         face_detected = "✅" if results.multi_face_landmarks else "❌"
#         active_filters = ", ".join(selected_filters) if selected_filters else "None"
        
#         with col2:
#             metrics_placeholder.markdown(f"""
#             **Performance Metrics:**
#             - FPS: {fps:.1f}
#             - Face Detected: {face_detected}
#             - Active Filters: {active_filters}
#             """)
    
#     # Display frame
#     frame_placeholder.image(frame_rgb_display, channels="RGB", use_container_width=True)
    
#     # Handle capture
#     if st.session_state.capture:
#         timestamp = time.strftime("%Y%m%d_%H%M%S")
#         filename = f"realistic_tryon_{timestamp}.png"
#         output_path = os.path.join(OUTPUT_DIR, filename)
        
#         # Save high-quality image
#         cv2.imwrite(output_path, cv2.cvtColor(frame_rgb_display, cv2.COLOR_RGB2BGR))
        
#         with col2:
#             st.success(f"✅ Photo saved: {filename}")
#             st.image(frame_rgb_display, caption="Captured Photo", width=200)
        
#         st.session_state.capture = False
    
#     if stop_btn:
#         break
    
#     # Small delay to prevent overwhelming the browser
#     time.sleep(0.033)  # ~30 FPS

# cap.release()