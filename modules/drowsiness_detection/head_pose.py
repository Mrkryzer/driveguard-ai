"""3D Head Pose Kinematics using Perspective-n-Point (solvePnP).

Tracks driver head pitch (nodding off / micro-sleep), yaw (distraction / looking away),
and roll (head tilt) from 3D facial landmark geometry.
"""

from __future__ import annotations

import cv2
import numpy as np

# Generic anthropometric 3D face model points (in millimeters)
# X: right, Y: down (matching image pixel coordinates), Z: forward (pointing out towards camera)
MODEL_POINTS_3D = np.array([
    (0.0, 0.0, 0.0),          # Nose tip (index 1)
    (0.0, 330.0, -65.0),      # Chin (index 152)
    (-225.0, -170.0, -135.0), # Left eye outer corner (index 33)
    (225.0, -170.0, -135.0),  # Right eye outer corner (index 263)
    (-150.0, 150.0, -125.0),  # Left mouth corner (index 61)
    (150.0, 150.0, -125.0),   # Right mouth corner (index 291)
], dtype=np.float64)

POSE_KEYPOINT_INDICES = [1, 152, 33, 263, 61, 291]


def estimate_head_pose(
    landmarks_2d: list[tuple[float, float]],
    image_shape: tuple[int, int],
) -> dict:
    """Solve Perspective-n-Point for 3D head pose orientation.

    Returns:
        pitch: degrees (- is nodding down / chin drop, + is looking up)
        yaw: degrees (- is looking right, + is looking left)
        roll: degrees (head tilt)
        nose_endpoint: (x, y) 2D projected point for visual gaze vector
        nod_detected: bool (pitch < -16 deg indicates head dropping)
        distracted: bool (|yaw| > 24 deg indicates driver looking away from road)
    """
    img_h, img_w = image_shape[:2]
    focal_length = float(img_w)
    center = (img_w / 2.0, img_h / 2.0)

    camera_matrix = np.array([
        [focal_length, 0.0, center[0]],
        [0.0, focal_length, center[1]],
        [0.0, 0.0, 1.0],
    ], dtype=np.float64)
    dist_coeffs = np.zeros((4, 1), dtype=np.float64)

    # Extract the 6 key facial landmarks
    try:
        image_points = np.array(
            [landmarks_2d[idx] for idx in POSE_KEYPOINT_INDICES],
            dtype=np.float64,
        )
    except IndexError:
        return {
            "success": False,
            "pitch": 0.0,
            "yaw": 0.0,
            "roll": 0.0,
            "nose_endpoint": None,
            "nod_detected": False,
            "distracted": False,
        }

    success, rvec, tvec = cv2.solvePnP(
        MODEL_POINTS_3D,
        image_points,
        camera_matrix,
        dist_coeffs,
        flags=cv2.SOLVEPNP_ITERATIVE,
    )

    if not success:
        return {
            "success": False,
            "pitch": 0.0,
            "yaw": 0.0,
            "roll": 0.0,
            "nose_endpoint": None,
            "nod_detected": False,
            "distracted": False,
        }

    # Convert rotation vector to rotation matrix
    rmat, _ = cv2.Rodrigues(rvec)

    # Compute Euler angles from rotation matrix
    sy = np.sqrt(rmat[0, 0] ** 2 + rmat[1, 0] ** 2)
    if sy >= 1e-6:
        pitch = float(np.degrees(np.arctan2(rmat[2, 1], rmat[2, 2])))
        yaw = float(np.degrees(np.arctan2(-rmat[2, 0], sy)))
        roll = float(np.degrees(np.arctan2(rmat[1, 0], rmat[0, 0])))
    else:
        pitch = float(np.degrees(np.arctan2(-rmat[1, 2], rmat[1, 1])))
        yaw = float(np.degrees(np.arctan2(-rmat[2, 0], sy)))
        roll = 0.0

    # Project a 120mm 3D line forward from the nose tip to visualize gaze direction
    nose_axis_3d = np.array([(0.0, 0.0, 120.0)], dtype=np.float64)
    projected_pts, _ = cv2.projectPoints(nose_axis_3d, rvec, tvec, camera_matrix, dist_coeffs)
    p2 = (int(projected_pts[0][0][0]), int(projected_pts[0][0][1]))

    # Automotive thresholds for DMS fatigue / distraction:
    # Pitch < -15.0 deg: head drooping / falling asleep
    # |Yaw| > 24.0 deg: turned away from forward driving corridor
    nod_detected = pitch < -15.0 or pitch > 28.0
    distracted = abs(yaw) > 24.0

    return {
        "success": True,
        "pitch": round(pitch, 1),
        "yaw": round(yaw, 1),
        "roll": round(roll, 1),
        "nose_endpoint": p2,
        "nod_detected": nod_detected,
        "distracted": distracted,
    }
