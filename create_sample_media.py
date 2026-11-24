"""Generate lightweight sample video clips for forward road and cabin safety demonstrations."""

from __future__ import annotations

from pathlib import Path
import cv2
import numpy as np


def generate_sample_road_video(output_path: Path, num_frames: int = 150) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 640, 480
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(str(output_path), fourcc, 25.0, (w, h))

    for i in range(num_frames):
        # Road asphalt background
        frame = np.ones((h, w, 3), dtype=np.uint8) * 45

        # Sky / Horizon
        frame[:180, :] = [180, 140, 100]

        # Road perspective trapezoid
        road_pts = np.array([[180, 180], [460, 180], [640, 480], [0, 480]], np.int32)
        cv2.fillPoly(frame, [road_pts], (60, 60, 60))

        # Lane markings moving downwards
        offset = (i * 12) % 60
        for y in range(190 + offset, 480, 60):
            cv2.line(frame, (320, y), (320, min(480, y + 30)), (255, 255, 255), 3)

        # Approaching vehicle (car) moving closer
        progress = (i % 75) / 75.0
        car_w = int(40 + progress * 140)
        car_h = int(25 + progress * 80)
        car_x = int(280 - progress * 40)
        car_y = int(210 + progress * 140)

        # Draw vehicle body (blue sedan)
        cv2.rectangle(frame, (car_x, car_y), (car_x + car_w, car_y + car_h), (180, 80, 40), -1)
        # Windshield
        cv2.rectangle(frame, (car_x + int(car_w * 0.15), car_y + int(car_h * 0.1)),
                      (car_x + int(car_w * 0.85), car_y + int(car_h * 0.45)), (220, 200, 180), -1)
        # Headlights
        cv2.circle(frame, (car_x + 8, car_y + car_h - 8), max(2, int(car_w * 0.06)), (0, 255, 255), -1)
        cv2.circle(frame, (car_x + car_w - 8, car_y + car_h - 8), max(2, int(car_w * 0.06)), (0, 255, 255), -1)

        # Draw pothole on right lane
        if i >= 40:
            p_prog = ((i - 40) % 60) / 60.0
            p_w = int(20 + p_prog * 70)
            p_h = int(10 + p_prog * 35)
            p_x = int(370 + p_prog * 80)
            p_y = int(220 + p_prog * 180)
            cv2.ellipse(frame, (p_x, p_y), (p_w // 2, p_h // 2), 0, 0, 360, (20, 20, 20), -1)
            cv2.ellipse(frame, (p_x, p_y), (p_w // 2, p_h // 2), 0, 0, 360, (10, 10, 10), 2)

        out.write(frame)

    out.release()
    print(f"Sample road video generated: {output_path} ({output_path.stat().st_size} bytes)")


if __name__ == "__main__":
    generate_sample_road_video(Path("data/sample_road.mp4"))

