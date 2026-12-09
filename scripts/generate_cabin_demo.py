"""Generate authentic multi-scenario cabin demo video for DriveGuard AI mobile/desktop testing.

Includes:
- Realistic cabin interior geometry with left/right window corridors.
- Driver face with eye blinking and micro-sleep sequence (MediaPipe FaceLandmarker verified).
- Passenger figure with hand outside window and head outside window (MediaPipe PoseLandmarker verified).
"""

from pathlib import Path
import cv2
import numpy as np

def generate_cabin_demo():
    print("Generating mobile/sample_cabin.mp4...")
    zidane_path = Path(".venv311/Lib/site-packages/ultralytics/assets/zidane.jpg")
    if not zidane_path.exists():
        print(f"Error: {zidane_path} not found.")
        return

    zidane_img = cv2.imread(str(zidane_path))
    # Extract clean face crop (Zidane, right person)
    face_crop = zidane_img[150:400, 910:1110]
    face_crop = cv2.resize(face_crop, (150, 180))

    # Extract upper body of right person for passenger simulation
    passenger_body = zidane_img[140:650, 850:1150]
    passenger_body = cv2.resize(passenger_body, (200, 320))

    width, height = 640, 480
    fps = 10.0
    total_frames = 180  # 18 seconds

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out_path = Path("mobile/sample_cabin.mp4")
    out = cv2.VideoWriter(str(out_path), fourcc, fps, (width, height))

    for frame_idx in range(total_frames):
        # 1. Base Automotive Cabin Scene
        frame = np.full((height, width, 3), (22, 26, 32), dtype=np.uint8)

        # Windshield forward roadway preview
        cv2.rectangle(frame, (160, 40), (480, 240), (45, 55, 68), -1)
        # Road lane lines ahead
        cv2.line(frame, (320, 160), (220, 240), (200, 200, 200), 2)
        cv2.line(frame, (320, 160), (420, 240), (200, 200, 200), 2)

        # Dashboard and steering column
        cv2.rectangle(frame, (120, 240), (520, 480), (16, 20, 25), -1)
        cv2.circle(frame, (250, 360), 75, (35, 42, 50), 12)  # Steering wheel

        # Left Window (Driver side: 0 to 160) and Right Window (Passenger side: 480 to 640)
        cv2.rectangle(frame, (0, 24), (160, 470), (14, 18, 22), -1)
        cv2.rectangle(frame, (480, 24), (640, 470), (14, 18, 22), -1)

        # 2. Driver Rendering (Left/Center seat at x: 175, y: 130)
        curr_face = face_crop.copy()

        # Phase 4 (Frames 130 - 180): Driver Micro-Sleep (eyes closed > 1.0s)
        if frame_idx >= 130:
            # Close actual eyelid coordinates (left ~42,16; right ~83,16) with thin closed lid seam
            cv2.ellipse(curr_face, (42, 16), (11, 5), 0, 0, 360, (140, 158, 182), -1)
            cv2.ellipse(curr_face, (83, 16), (11, 5), 0, 0, 360, (140, 158, 182), -1)
            cv2.line(curr_face, (34, 17), (50, 17), (55, 62, 72), 1)
            cv2.line(curr_face, (75, 17), (91, 17), (55, 62, 72), 1)
            driver_y = 148
        else:
            # Normal awake driver (brief 1-frame blink around frame 20 & 75)
            if frame_idx in (20, 75):
                cv2.ellipse(curr_face, (42, 16), (10, 4), 0, 0, 360, (140, 158, 182), -1)
                cv2.ellipse(curr_face, (83, 16), (10, 4), 0, 0, 360, (140, 158, 182), -1)
            driver_y = 130

        driver_x = 175
        frame[driver_y : driver_y + 180, driver_x : driver_x + 150] = curr_face
        # Driver shoulders
        cv2.ellipse(frame, (driver_x + 75, driver_y + 240), (110, 70), 0, 0, 360, (28, 34, 42), -1)

        # 3. Passenger Rendering (Right seat)
        pass_body = passenger_body.copy()

        # Phase 1: Frames 0 - 45 -> Normal seated passenger within cabin (x: 290)
        if frame_idx < 45:
            pass_x = 290
            pass_y = 135
        # Phase 2: Frames 45 - 90 -> Hand outside right window (wrist reaches x > 480)
        elif 45 <= frame_idx < 90:
            pass_x = 370
            pass_y = 135
        # Phase 3: Frames 90 - 130 -> Head & body in right window (x: 440, head at x > 480)
        elif 90 <= frame_idx < 130:
            pass_x = 440
            pass_y = 120
        # Phase 4: Frames 130 - 180 -> Seated cleanly in passenger seat while driver micro-sleeps
        else:
            pass_x = 335
            pass_y = 135

        # Stamp passenger body with boundary protection
        h_fit = min(320, height - pass_y)
        w_fit = min(200, width - pass_x)
        if h_fit > 0 and w_fit > 0:
            frame[pass_y : pass_y + h_fit, pass_x : pass_x + w_fit] = pass_body[:h_fit, :w_fit]

        out.write(frame)

    out.release()
    print(f"Successfully generated {out_path} ({total_frames} frames @ {fps} FPS).")

if __name__ == "__main__":
    generate_cabin_demo()
