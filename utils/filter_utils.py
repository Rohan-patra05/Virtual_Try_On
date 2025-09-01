import cv2
import numpy as np
from math import atan2, degrees

# Commonly used MediaPipe FaceMesh landmark indices:
# (Ref: MediaPipe FaceMesh 468 points)
# Eye corners (outer):
LEFT_EYE_OUTER = 33    # user's left eye outer corner
RIGHT_EYE_OUTER = 263  # user's right eye outer corner
# Forehead approx and chin for hat sizing:
FOREHEAD = 10
CHIN = 152
# Nose tip for mask anchor:
NOSE_TIP = 4

def load_png_with_alpha(path):
    """
    Loads a PNG image with alpha channel as BGRA. Returns None if load fails.
    """
    if path is None:
        return None
    try:
        img = cv2.imread(path, cv2.IMREAD_UNCHANGED)  # BGRA if available
        if img is None or img.shape[2] not in (3, 4):
            return None
        # Ensure 4 channels (BGRA)
        if img.shape[2] == 3:
            b, g, r = cv2.split(img)
            alpha = np.ones_like(b) * 255
            img = cv2.merge((b, g, r, alpha))
        return img
    except Exception:
        return None

def _landmark_to_point(landmark, img_shape):
    """
    Convert a single normalized landmark to pixel coordinates.
    """
    h, w = img_shape[:2]
    x = int(landmark.x * w)
    y = int(landmark.y * h)
    return np.array([x, y], dtype=np.int32)

def _angle_between(p1, p2):
    """
    Angle in degrees between two points (for rotation).
    """
    return degrees(atan2(p2[1] - p1[1], p2[0] - p1[0]))

def _overlay_bgra(background_bgr, overlay_bgra, center):
    """
    Overlay a BGRA image onto a BGR background at a given center point.
    Handles clipping and alpha blending.
    """
    bh, bw = background_bgr.shape[:2]
    oh, ow = overlay_bgra.shape[:2]
    cx, cy = int(center[0]), int(center[1])

    x1 = max(cx - ow // 2, 0)
    y1 = max(cy - oh // 2, 0)
    x2 = min(x1 + ow, bw)
    y2 = min(y1 + oh, bh)

    overlay_x1 = max(0, - (cx - ow // 2))
    overlay_y1 = max(0, - (cy - oh // 2))
    overlay_x2 = overlay_x1 + (x2 - x1)
    overlay_y2 = overlay_y1 + (y2 - y1)

    if x1 >= x2 or y1 >= y2:
        return background_bgr  # nothing to draw

    # Extract regions
    roi = background_bgr[y1:y2, x1:x2]
    overlay_crop = overlay_bgra[overlay_y1:overlay_y2, overlay_x1:overlay_x2]

    # Split channels
    overlay_rgb = overlay_crop[..., :3]
    alpha = overlay_crop[..., 3:] / 255.0

    # Blend
    roi = (1.0 - alpha) * roi + alpha * overlay_rgb
    background_bgr[y1:y2, x1:x2] = roi.astype(np.uint8)
    return background_bgr

def _transform_filter(filter_bgra, angle_deg, target_w, target_h):
    """
    Rotate and resize the filter image to target size.
    """
    if target_w < 1 or target_h < 1:
        return None
    # Resize first
    resized = cv2.resize(filter_bgra, (int(target_w), int(target_h)), interpolation=cv2.INTER_AREA)
    # Rotate around center
    (h, w) = resized.shape[:2]
    M = cv2.getRotationMatrix2D((w // 2, h // 2), angle_deg, 1.0)
    rotated = cv2.warpAffine(resized, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0,0,0,0))
    return rotated

def apply_filter(frame_bgr, landmarks, filter_bgra, kind="glasses"):
    """
    Apply a filter on the frame based on detected landmarks.

    Parameters:
        frame_bgr   : np.ndarray (H, W, 3)
        landmarks   : list of 468 normalized landmarks (mediapipe)
        filter_bgra : np.ndarray (h, w, 4) BGRA
        kind        : "glasses" | "mask" | "hat"
    """
    h, w = frame_bgr.shape[:2]

    def pt(idx):  # helper to convert landmark index -> pixel coords
        return _landmark_to_point(landmarks[idx], frame_bgr.shape)

    # Safety: ensure BGRA
    if filter_bgra is None or filter_bgra.shape[2] != 4:
        return frame_bgr

    if kind == "glasses":
        # Use eye outer corners to size & rotate
        left = pt(LEFT_EYE_OUTER)
        right = pt(RIGHT_EYE_OUTER)
        eye_dist = np.linalg.norm(right - left)

        # Target width: a bit wider than eye distance
        target_w = int(eye_dist * 2.0)
        # Target height proportional to original aspect ratio
        aspect = filter_bgra.shape[0] / filter_bgra.shape[1]
        target_h = int(target_w * aspect)

        angle = _angle_between(left, right)

        # Center slightly above the midpoint (to sit on nose nicely)
        center = ( (left[0] + right[0]) / 2.0, (left[1] + right[1]) / 2.0 - target_h * 0.1 )

        transformed = _transform_filter(filter_bgra, angle, target_w, target_h)
        if transformed is not None:
            frame_bgr = _overlay_bgra(frame_bgr, transformed, center)

    elif kind == "moustache":
    # Position moustache slightly below nose tip
        nose = pt(NOSE_TIP)
        left = pt(LEFT_EYE_OUTER)
        right = pt(RIGHT_EYE_OUTER)

    # Width roughly equal to eye distance
        eye_dist = np.linalg.norm(right - left)
        target_w = int(eye_dist * 1.2)
        target_h = int(target_w * (filter_bgra.shape[0] / filter_bgra.shape[1]))

    # Angle same as eyes
        angle = _angle_between(left, right)

    # Position: slightly below the nose tip
        center = (nose[0], nose[1] + target_h * 0.3)

        transformed = _transform_filter(filter_bgra, angle, target_w, target_h)
        if transformed is not None:
            frame_bgr = _overlay_bgra(frame_bgr, transformed, center)


    elif kind == "hat":
        # Size from forehead to chin; place above forehead
        forehead = pt(FOREHEAD)
        chin = pt(CHIN)
        face_h = np.linalg.norm(chin - forehead)

        target_h = int(face_h * 0.8)
        target_w = int(target_h * (filter_bgra.shape[1] / filter_bgra.shape[0]))

        # Place above forehead
        center = (forehead[0], forehead[1] - target_h * 0.6)

        # Use horizontal angle from eye line for slight tilt
        left = pt(LEFT_EYE_OUTER)
        right = pt(RIGHT_EYE_OUTER)
        angle = _angle_between(left, right)

        transformed = _transform_filter(filter_bgra, angle, target_w, target_h)
        if transformed is not None:
            frame_bgr = _overlay_bgra(frame_bgr, transformed, center)

    else:
        # Default to glasses behavior
        left = pt(LEFT_EYE_OUTER)
        right = pt(RIGHT_EYE_OUTER)
        eye_dist = np.linalg.norm(right - left)
        target_w = int(eye_dist * 2.0)
        aspect = filter_bgra.shape[0] / filter_bgra.shape[1]
        target_h = int(target_w * aspect)
        angle = _angle_between(left, right)
        center = ( (left[0] + right[0]) / 2.0, (left[1] + right[1]) / 2.0 )
        transformed = _transform_filter(filter_bgra, angle, target_w, target_h)
        if transformed is not None:
            frame_bgr = _overlay_bgra(frame_bgr, transformed, center)

    return frame_bgr










# def overlay_transparent(background, overlay, x, y, overlay_size=None):
#     """Overlay transparent image on background at (x,y) position."""
#     bg = background.copy()

#     if overlay_size is not None:
#         overlay = cv2.resize(overlay, overlay_size)

#     b, g, r, a = cv2.split(overlay)
#     overlay_color = cv2.merge((b, g, r))

#     mask = cv2.merge((a, a, a))

#     h, w, _ = overlay_color.shape
#     roi = bg[y:y+h, x:x+w]

#     img1_bg = cv2.bitwise_and(roi.copy(), 255 - mask)
#     img2_fg = cv2.bitwise_and(overlay_color, mask)

#     bg[y:y+h, x:x+w] = cv2.add(img1_bg, img2_fg)

#     return bg

# def draw_lipstick(image, landmarks, color=(0, 0, 255)):
#     """Apply lipstick effect using lips landmarks."""
#     lips_points = [
#         61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 308
#     ]
#     lips = np.array([(int(landmarks[p].x * image.shape[1]), int(landmarks[p].y * image.shape[0])) for p in lips_points])
#     cv2.fillPoly(image, [lips], color)

