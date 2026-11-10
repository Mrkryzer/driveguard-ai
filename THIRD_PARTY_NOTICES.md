# Third-party notices

DriveGuard AI is an original integration: vehicle profiles, configuration, alert policy, storage, and the dashboard are written for this project. The detectors below are libraries or published weights, not copied applications.

| Component | Use in DriveGuard | License | Source |
| --- | --- | --- | --- |
| Ultralytics YOLO | Surrounding-object detection and tracking, when that phase is enabled | AGPL-3.0 | https://github.com/ultralytics/ultralytics |
| YOLOv8n COCO weights | Pretrained road-object classes | AGPL-3.0 (Ultralytics) | Downloaded by Ultralytics on first use |
| MediaPipe Tasks | Face landmarks and pose landmarks | Apache-2.0 | https://github.com/google/mediapipe |
| Pothole YOLOv8s weights | Published road-distress model, pothole class only. Not downloaded in the foundation phase | Apache-2.0 | https://huggingface.co/vinothvikas1987/pothole-detection-yolov8 |
| RDD2022 | Training source cited by that pothole weight. Images are not vendored here | CC BY-SA 4.0 | https://github.com/sekilab/RoadDamageDetector |
| Eye Aspect Ratio | Soukupová and Čech, Real-Time Eye Blink Detection using Facial Landmarks, 2016 | Method citation | Landmark indices follow the published MediaPipe face mesh |
| EAR reference implementations | Algorithm references only. Their `mp.solutions` code is not copied | MIT | https://github.com/e-candeloro/Driver-State-Detection and https://github.com/MahdiHedayati01/drowsiness-detection |
| OpenCV, NumPy, PyYAML, Streamlit, Folium, pyttsx3, PyTorch | Runtime libraries | Their own licenses | Installed from PyPI |

This system is a student monitoring aid. It is not a certified advanced driver-assistance system and it does not claim to prevent collisions. Distances derived from box width are approximate.
