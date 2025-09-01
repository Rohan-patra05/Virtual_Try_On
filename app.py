# import os
# import cv2
# import time
# import numpy as np
# from PIL import Image, ImageTk
# from tkinter import Tk, Label, Button, StringVar, OptionMenu, filedialog, messagebox
# import mediapipe as mp

# from utils.filter_utils import load_png_with_alpha, apply_filter

# # -------------------------
# # Settings / Constants
# # -------------------------
# WINDOW_TITLE = "Virtual Try-On App (OpenCV + MediaPipe + Tkinter)"
# WINDOW_W, WINDOW_H = 1000, 720
# CAM_INDEX = 0  # change if you have multiple cameras
# OUTPUT_DIR = "outputs"
# FILTERS_DIR = "filters"

# # Map UI names -> (filename, kind)
# # kind can be: "glasses", "mask", "hat"
# FILTER_MAP = {
#     "Glasses": (os.path.join(FILTERS_DIR, "glasses.png"), "glasses"),
#     "Mask":    (os.path.join(FILTERS_DIR, "mask.png"), "mask"),
#     "Hat":     (os.path.join(FILTERS_DIR, "hat.png"), "hat"),
# }

# # -------------------------
# # MediaPipe Face Mesh
# # -------------------------
# mp_face_mesh = mp.solutions.face_mesh
# face_mesh = mp_face_mesh.FaceMesh(
#     static_image_mode=False,
#     max_num_faces=1,
#     refine_landmarks=True,  # enables iris + detailed lips/eyes
#     min_detection_confidence=0.5,
#     min_tracking_confidence=0.5
# )

# # -------------------------
# # Tkinter App
# # -------------------------
# class TryOnApp:
#     def __init__(self, root):
#         self.root = root
#         self.root.title(WINDOW_TITLE)
#         self.root.geometry(f"{WINDOW_W}x{WINDOW_H}")

#         # Ensure output dir exists
#         os.makedirs(OUTPUT_DIR, exist_ok=True)

#         # Camera
#         self.cap = cv2.VideoCapture(CAM_INDEX)
#         if not self.cap.isOpened():
#             messagebox.showerror("Camera Error", "Could not open the webcam. Check your camera index.")
#             raise SystemExit

#         # UI Elements
#         self.video_label = Label(self.root)
#         self.video_label.pack(pady=10)

#         self.filter_choice = StringVar(value="Glasses")
#         self.filter_menu = OptionMenu(self.root, self.filter_choice, *FILTER_MAP.keys())
#         self.filter_menu.config(width=20)
#         self.filter_menu.pack()

#         self.btn_row = Label(self.root)
#         self.btn_row.pack(pady=6)

#         self.capture_btn = Button(self.root, text="📸 Capture & Save", command=self.capture_frame, width=20)
#         self.capture_btn.pack(pady=4)

#         self.load_custom_btn = Button(self.root, text="➕ Load Custom PNG Filter", command=self.load_custom_filter, width=25)
#         self.load_custom_btn.pack(pady=4)

#         # Preload filters (if present). Missing files are allowed; we handle gracefully.
#         self.preloaded_filters = {}
#         for name, (path, kind) in FILTER_MAP.items():
#             img = load_png_with_alpha(path)  # returns None if not found
#             self.preloaded_filters[name] = (img, kind)

#         self.last_frame_bgr = None  # store last frame for capture
#         self.running = True

#         # Start update loop
#         self.update_frame()

#         # Handle window close
#         self.root.protocol("WM_DELETE_WINDOW", self.on_close)

#     def on_close(self):
#         self.running = False
#         try:
#             self.cap.release()
#         except Exception:
#             pass
#         self.root.destroy()

#     def load_custom_filter(self):
#         """Allow user to add a custom PNG filter and map it temporarily to current selection."""
#         file_path = filedialog.askopenfilename(
#             title="Select PNG Filter",
#             filetypes=[("PNG Images", "*.png")]
#         )
#         if not file_path:
#             return
#         # Map the currently selected filter name to this custom file, keeping kind
#         current_name = self.filter_choice.get()
#         _, kind = FILTER_MAP[current_name]
#         img = load_png_with_alpha(file_path)
#         if img is None:
#             messagebox.showerror("Invalid File", "Could not load the selected PNG.")
#             return
#         # Store temporarily in preloaded filters
#         self.preloaded_filters[current_name] = (img, kind)
#         messagebox.showinfo("Loaded", f"Custom filter loaded for '{current_name}'")

#     def capture_frame(self):
#         if self.last_frame_bgr is None:
#             messagebox.showwarning("No Frame", "No frame available to capture yet.")
#             return
#         ts = time.strftime("%Y%m%d_%H%M%S")
#         out_path = os.path.join(OUTPUT_DIR, f"capture_{ts}.png")
#         # Save as BGR -> PNG
#         cv2.imwrite(out_path, self.last_frame_bgr)
#         messagebox.showinfo("Saved", f"Saved: {out_path}")

#     def update_frame(self):
#         if not self.running:
#             return

#         ok, frame_bgr = self.cap.read()
#         if not ok:
#             # Try again shortly
#             self.root.after(10, self.update_frame)
#             return

#         # Keep original size for capture
#         self.last_frame_bgr = frame_bgr.copy()

#         # Optionally resize for display (keep aspect)
#         display_w = WINDOW_W - 40
#         h, w = frame_bgr.shape[:2]
#         scale = display_w / float(w)
#         frame_bgr = cv2.resize(frame_bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_LINEAR)

#         # Convert to RGB for MediaPipe
#         frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)

#         # MediaPipe processing
#         results = face_mesh.process(frame_rgb)

#         # If face detected, apply selected filter
#         if results.multi_face_landmarks:
#             landmarks = results.multi_face_landmarks[0].landmark
#             current_name = self.filter_choice.get()
#             filter_img, kind = self.preloaded_filters.get(current_name, (None, "glasses"))
#             if filter_img is None:
#                 # Try reload from disk if missing earlier
#                 path = FILTER_MAP[current_name][0]
#                 filter_img = load_png_with_alpha(path)

#             if filter_img is not None:
#                 frame_bgr = apply_filter(frame_bgr, landmarks, filter_img, kind)

#         # Convert for Tkinter and show
#         frame_rgb_disp = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
#         img_pil = Image.fromarray(frame_rgb_disp)
#         imgtk = ImageTk.PhotoImage(image=img_pil)
#         self.video_label.imgtk = imgtk
#         self.video_label.configure(image=imgtk)

#         # Loop
#         self.root.after(10, self.update_frame)


# if __name__ == "__main__":
#     root = Tk()
#     app = TryOnApp(root)
#     root.mainloop()


















import os
import cv2
import time
import numpy as np
from PIL import Image, ImageTk
from tkinter import Tk, Label, Button, BooleanVar, Checkbutton, filedialog, messagebox
import mediapipe as mp

from utils.filter_utils import load_png_with_alpha, apply_filter

WINDOW_TITLE = "Virtual Try-On App (Multi-Filters)"
WINDOW_W, WINDOW_H = 1000, 720
CAM_INDEX = 0
OUTPUT_DIR = "outputs"
FILTERS_DIR = "filters"

# Map filters: Name -> (file_path, kind)
FILTER_MAP = {
    "Glasses": (os.path.join(FILTERS_DIR, "glasses.png"), "glasses"),
    "Moustache": (os.path.join(FILTERS_DIR, "moustache.png"), "moustache"),
    "Hat": (os.path.join(FILTERS_DIR, "hat.png"), "hat"),
}

# MediaPipe setup
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(refine_landmarks=True, max_num_faces=1)

class TryOnApp:
    def __init__(self, root):
        self.root = root
        self.root.title(WINDOW_TITLE)
        self.root.geometry(f"{WINDOW_W}x{WINDOW_H}")

        os.makedirs(OUTPUT_DIR, exist_ok=True)

        self.cap = cv2.VideoCapture(CAM_INDEX)
        if not self.cap.isOpened():
            messagebox.showerror("Camera Error", "Could not open the webcam.")
            raise SystemExit

        self.video_label = Label(self.root)
        self.video_label.pack(pady=10)

        # Multiple filter selections using Checkbuttons
        self.filter_vars = {}
        for name in FILTER_MAP.keys():
            var = BooleanVar(value=False)
            chk = Checkbutton(self.root, text=name, variable=var)
            chk.pack(anchor="w")
            self.filter_vars[name] = var

        self.capture_btn = Button(self.root, text="📸 Capture & Save", command=self.capture_frame, width=20)
        self.capture_btn.pack(pady=6)

        self.load_custom_btn = Button(self.root, text="➕ Load Custom PNG Filter", command=self.load_custom_filter)
        self.load_custom_btn.pack(pady=6)

        # Preload filters
        self.preloaded_filters = {}
        for name, (path, kind) in FILTER_MAP.items():
            img = load_png_with_alpha(path)
            self.preloaded_filters[name] = (img, kind)

        self.last_frame_bgr = None
        self.running = True
        self.update_frame()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def on_close(self):
        self.running = False
        self.cap.release()
        self.root.destroy()

    def load_custom_filter(self):
        file_path = filedialog.askopenfilename(title="Select PNG Filter", filetypes=[("PNG Images", "*.png")])
        if not file_path:
            return
        for name in FILTER_MAP.keys():
            if self.filter_vars[name].get():
                _, kind = FILTER_MAP[name]
                img = load_png_with_alpha(file_path)
                if img is None:
                    messagebox.showerror("Invalid File", "Could not load the PNG.")
                    return
                self.preloaded_filters[name] = (img, kind)
                messagebox.showinfo("Loaded", f"Custom filter loaded for '{name}'")
                return

    def capture_frame(self):
        if self.last_frame_bgr is None:
            messagebox.showwarning("No Frame", "No frame available to capture yet.")
            return
        ts = time.strftime("%Y%m%d_%H%M%S")
        out_path = os.path.join(OUTPUT_DIR, f"capture_{ts}.png")
        cv2.imwrite(out_path, self.last_frame_bgr)
        messagebox.showinfo("Saved", f"Saved: {out_path}")

    def update_frame(self):
        if not self.running:
            return

        ok, frame_bgr = self.cap.read()
        if not ok:
            self.root.after(10, self.update_frame)
            return

        self.last_frame_bgr = frame_bgr.copy()
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        results = face_mesh.process(frame_rgb)

        if results.multi_face_landmarks:
            landmarks = results.multi_face_landmarks[0].landmark
            # Apply all selected filters
            for name, var in self.filter_vars.items():
                if var.get():
                    filter_img, kind = self.preloaded_filters.get(name, (None, None))
                    if filter_img is not None:
                        frame_bgr = apply_filter(frame_bgr, landmarks, filter_img, kind)

        # Show in Tkinter
        frame_rgb_disp = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(frame_rgb_disp)
        imgtk = ImageTk.PhotoImage(image=img_pil)
        self.video_label.imgtk = imgtk
        self.video_label.configure(image=imgtk)

        self.root.after(10, self.update_frame)


if __name__ == "__main__":
    root = Tk()
    app = TryOnApp(root)
    root.mainloop()























# import cv2
# import mediapipe as mp
# import filter_utils
# import os

# # Load MediaPipe Face Mesh
# mp_face_mesh = mp.solutions.face_mesh
# face_mesh = mp_face_mesh.FaceMesh(static_image_mode=False, max_num_faces=1, refine_landmarks=True)

# # Load Filters
# filters_path = "filters"
# filters = {
#     "glasses": cv2.imread(os.path.join(filters_path, "glasses.png"), cv2.IMREAD_UNCHANGED),
#     "moustache": cv2.imread(os.path.join(filters_path, "moustache.png"), cv2.IMREAD_UNCHANGED),
#     "hat": cv2.imread(os.path.join(filters_path, "hat.png"), cv2.IMREAD_UNCHANGED),
#     "flower": cv2.imread(os.path.join(filters_path, "flower_crown.png"), cv2.IMREAD_UNCHANGED)
# }

# # Default filter
# current_filter = "glasses"

# # Start Webcam
# cap = cv2.VideoCapture(0)

# print("Press keys: 1=Glasses | 2=Moustache | 3=Hat | 4=Flower | 5=Lipstick | q=Quit")

# while cap.isOpened():
#     success, frame = cap.read()
#     if not success:
#         break

#     frame = cv2.flip(frame, 1)
#     rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#     result = face_mesh.process(rgb_frame)

#     if result.multi_face_landmarks:
#         for face_landmarks in result.multi_face_landmarks:
#             h, w, _ = frame.shape

#             if current_filter == "glasses":
#                 left_eye = face_landmarks.landmark[33]  # left eye
#                 right_eye = face_landmarks.landmark[263]  # right eye
#                 x1, y1 = int(left_eye.x * w), int(left_eye.y * h)
#                 x2, y2 = int(right_eye.x * w), int(right_eye.y * h)

#                 glasses_width = x2 - x1
#                 glasses_height = int(glasses_width * 0.4)
#                 x = x1
#                 y = int(y1 - glasses_height / 2)

#                 frame = filter_utils.overlay_transparent(frame, filters["glasses"], x, y, (glasses_width, glasses_height))

#             elif current_filter == "moustache":
#                 nose_bottom = face_landmarks.landmark[2]  # bottom of nose
#                 x = int(nose_bottom.x * w)
#                 y = int(nose_bottom.y * h)
#                 moustache_width = int(w * 0.25)
#                 moustache_height = int(moustache_width * 0.4)

#                 frame = filter_utils.overlay_transparent(frame, filters["moustache"], x - moustache_width // 2, y, (moustache_width, moustache_height))

#             elif current_filter == "hat":
#                 forehead = face_landmarks.landmark[10]
#                 x = int(forehead.x * w)
#                 y = int(forehead.y * h) - 100
#                 hat_width = int(w * 0.5)
#                 hat_height = int(hat_width * 0.6)

#                 frame = filter_utils.overlay_transparent(frame, filters["hat"], x - hat_width // 2, y, (hat_width, hat_height))

#             elif current_filter == "flower":
#                 forehead = face_landmarks.landmark[10]
#                 x = int(forehead.x * w)
#                 y = int(forehead.y * h) - 120
#                 flower_width = int(w * 0.6)
#                 flower_height = int(flower_width * 0.3)

#                 frame = filter_utils.overlay_transparent(frame, filters["flower"], x - flower_width // 2, y, (flower_width, flower_height))

#             elif current_filter == "lipstick":
#                 filter_utils.draw_lipstick(frame, face_landmarks.landmark, (0, 0, 255))

#     cv2.putText(frame, f"Filter: {current_filter}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
#     cv2.imshow("Virtual Try-On", frame)

#     key = cv2.waitKey(1)
#     if key == ord('q'):
#         break
#     elif key == ord('1'):
#         current_filter = "glasses"
#     elif key == ord('2'):
#         current_filter = "moustache"
#     elif key == ord('3'):
#         current_filter = "hat"
#     elif key == ord('4'):
#         current_filter = "flower"
#     elif key == ord('5'):
#         current_filter = "lipstick"

# cap.release()
# cv2.destroyAllWindows()
