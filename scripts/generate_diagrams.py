"""Generate publication-ready 300 DPI diagrams for DriveGuard AI.

Creates 7 PNG diagrams in the diagrams/ folder:
1. 3_proposed_model.png
2. 4_system_architecture.png
3. 5_use_case_diagram.png
4. 6_dfd_level_0.png
5. 6_dfd_level_1.png
6. 7_code_architecture.png
7. 8_expected_outcome.png
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

OUT_DIR = Path(__file__).resolve().parents[1] / "diagrams"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Styling palette
BG_COLOR = "#0D1117"
CARD_BG = "#161B22"
BORDER = "#30363D"
TEXT_MAIN = "#F0F6FC"
TEXT_MUTED = "#8B949E"
ACCENT_BLUE = "#58A6FF"
ACCENT_GREEN = "#3FB950"
ACCENT_ORANGE = "#D29922"
ACCENT_RED = "#F85149"
ACCENT_PURPLE = "#BC8CFF"
ACCENT_CYAN = "#39C5CF"


def draw_box(ax, x, y, w, h, title, subtitle="", bg="#161B22", border="#30363D", title_color="#58A6FF", rad=0.03):
    box = FancyBboxPatch(
        (x - w / 2, y - h / 2),
        w,
        h,
        boxstyle=f"round,pad=0.02,rounding_size={rad}",
        ec=border,
        fc=bg,
        lw=1.5,
        zorder=2,
    )
    ax.add_patch(box)
    if subtitle:
        ax.text(x, y + h * 0.15, title, ha="center", va="center", color=title_color, fontsize=9.5, fontweight="bold", zorder=3)
        ax.text(x, y - h * 0.18, subtitle, ha="center", va="center", color=TEXT_MUTED, fontsize=8, zorder=3)
    else:
        ax.text(x, y, title, ha="center", va="center", color=title_color, fontsize=9.5, fontweight="bold", zorder=3)


def draw_arrow(ax, x1, y1, x2, y2, label="", color="#58A6FF"):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(arrowstyle="->", color=color, lw=1.6, mutation_scale=14),
        zorder=2,
    )
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(mx, my + 0.02, label, ha="center", va="bottom", color=TEXT_MUTED, fontsize=7.5, zorder=3)


# ==========================================
# 1. PROPOSED MODEL
# ==========================================
def render_proposed_model():
    fig, ax = plt.subplots(figsize=(12, 7.5), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "3. DriveGuard AI — Proposed Model Architecture", ha="center", va="center", color=TEXT_MAIN, fontsize=14, fontweight="bold")
    ax.text(0.5, 0.92, "Edge-Resident Synchronized Dual-Pipeline Safety Engine", ha="center", va="center", color=ACCENT_CYAN, fontsize=9.5)

    # 1. Inputs
    draw_box(ax, 0.12, 0.78, 0.18, 0.09, "Forward Road Feed", "Webcam / 1080p MP4 Loop", title_color=ACCENT_BLUE)
    draw_box(ax, 0.12, 0.58, 0.18, 0.09, "Cabin Interior Feed", "IR / USB Camera Stream", title_color=ACCENT_PURPLE)
    draw_box(ax, 0.12, 0.38, 0.18, 0.09, "GPS Telemetry", "Speed & NMEA Kinematics", title_color=ACCENT_GREEN)
    draw_box(ax, 0.12, 0.18, 0.18, 0.09, "Vehicle Profiles", "Bus, Car, Truck Calibration", title_color=ACCENT_ORANGE)

    # 2. SafetyEngine
    draw_box(ax, 0.35, 0.5, 0.16, 0.65, "Central SafetyEngine", "Frame Sync & Geometry Bus", title_color=ACCENT_CYAN, border=ACCENT_CYAN)

    draw_arrow(ax, 0.21, 0.78, 0.27, 0.65)
    draw_arrow(ax, 0.21, 0.58, 0.27, 0.52)
    draw_arrow(ax, 0.21, 0.38, 0.27, 0.42)
    draw_arrow(ax, 0.21, 0.18, 0.27, 0.32)

    # 3. Vision Subsystems
    draw_box(ax, 0.62, 0.82, 0.26, 0.10, "1. Forward Obstacles & TTC", "YOLOv8n + ByteTrack + Pinhole Dist", title_color=ACCENT_BLUE)
    draw_box(ax, 0.62, 0.63, 0.26, 0.10, "2. Road Distress & Potholes", "Fine-tuned YOLOv8s + Speed TTC", title_color=ACCENT_ORANGE)
    draw_box(ax, 0.62, 0.44, 0.26, 0.10, "3. Driver Fatigue (DMS)", "MediaPipe 478-pt Mesh (EAR & MAR)", title_color=ACCENT_RED)
    draw_box(ax, 0.62, 0.25, 0.26, 0.10, "4. Window Intrusion Guard", "PoseLandmarker + Ray-Casting Polygon", title_color=ACCENT_GREEN)

    draw_arrow(ax, 0.43, 0.65, 0.49, 0.82)
    draw_arrow(ax, 0.43, 0.55, 0.49, 0.63)
    draw_arrow(ax, 0.43, 0.45, 0.49, 0.44)
    draw_arrow(ax, 0.43, 0.35, 0.49, 0.25)

    # 4. Outputs
    draw_box(ax, 0.89, 0.82, 0.18, 0.09, "Voice Synthesizer", "SAPI5 Non-blocking Speech", title_color=ACCENT_RED)
    draw_box(ax, 0.89, 0.63, 0.18, 0.09, "SQLite Database", "WAL-Mode Incident Storage", title_color=ACCENT_CYAN)
    draw_box(ax, 0.89, 0.44, 0.18, 0.09, "Desktop Streamlit", "Full 7-Page Command Center", title_color=ACCENT_PURPLE)
    draw_box(ax, 0.89, 0.25, 0.18, 0.09, "Mobile Cockpit PWA", "Touchscreen WebSocket HUD", title_color=ACCENT_GREEN)

    draw_arrow(ax, 0.75, 0.82, 0.80, 0.82)
    draw_arrow(ax, 0.75, 0.63, 0.80, 0.63)
    draw_arrow(ax, 0.75, 0.44, 0.80, 0.44)
    draw_arrow(ax, 0.75, 0.25, 0.80, 0.25)

    plt.tight_layout()
    plt.savefig(OUT_DIR / "3_proposed_model.png", dpi=300, bbox_inches="tight", facecolor=BG_COLOR)
    plt.close()


# ==========================================
# 2. SYSTEM ARCHITECTURE
# ==========================================
def render_system_architecture():
    fig, ax = plt.subplots(figsize=(12, 8), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "4. DriveGuard AI — System Architecture (3-Tier Edge Layer)", ha="center", va="center", color=TEXT_MAIN, fontsize=14, fontweight="bold")

    # Layer 1: Hardware & Ingestion
    ax.text(0.16, 0.90, "LAYER 1: SENSOR & TELEMETRY INGESTION", color=ACCENT_BLUE, fontsize=9, fontweight="bold")
    draw_box(ax, 0.16, 0.77, 0.24, 0.11, "Forward Road Camera", "USB / RTSP / Video Replay Loop", title_color=ACCENT_BLUE)
    draw_box(ax, 0.16, 0.55, 0.24, 0.11, "Cabin Interior Camera", "IR Night Vision / 720p Webcam", title_color=ACCENT_PURPLE)
    draw_box(ax, 0.16, 0.33, 0.24, 0.11, "GPS Telemetry Dongle", "USB NMEA Serial / Kinematic Sim", title_color=ACCENT_GREEN)
    draw_box(ax, 0.16, 0.15, 0.24, 0.08, "Vehicle Calibration Config", "config.yaml / Dynamic Profiles", title_color=ACCENT_ORANGE)

    # Layer 2: Core Safety Engine
    ax.text(0.50, 0.90, "LAYER 2: EDGE SAFETY ENGINE & VISION CORE", color=ACCENT_CYAN, fontsize=9, fontweight="bold")
    draw_box(ax, 0.50, 0.80, 0.32, 0.09, "YOLOv8n Forward Obstacles", "COCO 80-Class + Distance Pinhole", title_color=ACCENT_BLUE)
    draw_box(ax, 0.50, 0.65, 0.32, 0.09, "YOLOv8s Pothole & Distress", "Fine-tuned RDD2022 + Speed TTC", title_color=ACCENT_ORANGE)
    draw_box(ax, 0.50, 0.50, 0.32, 0.09, "MediaPipe Driver Fatigue (DMS)", "478 3D Mesh + EAR/MAR Temporal Accum.", title_color=ACCENT_RED)
    draw_box(ax, 0.50, 0.35, 0.32, 0.09, "MediaPipe Window Intrusion", "33-Joint Pose + Ray-Casting Polygon", title_color=ACCENT_GREEN)
    draw_box(ax, 0.50, 0.17, 0.32, 0.11, "Priority Arbiter & Event Bus", "De-bouncing, Cooldown & Dispatch", title_color=ACCENT_CYAN, border=ACCENT_CYAN)

    draw_arrow(ax, 0.28, 0.77, 0.34, 0.80)
    draw_arrow(ax, 0.28, 0.77, 0.34, 0.65)
    draw_arrow(ax, 0.28, 0.55, 0.34, 0.50)
    draw_arrow(ax, 0.28, 0.55, 0.34, 0.35)
    draw_arrow(ax, 0.28, 0.33, 0.34, 0.65)

    draw_arrow(ax, 0.50, 0.75, 0.50, 0.23)
    draw_arrow(ax, 0.50, 0.60, 0.50, 0.23)
    draw_arrow(ax, 0.50, 0.45, 0.50, 0.23)
    draw_arrow(ax, 0.50, 0.30, 0.50, 0.23)

    # Layer 3: Presentation & Storage
    ax.text(0.84, 0.90, "LAYER 3: DISPATCH & CLIENTS", color=ACCENT_GREEN, fontsize=9, fontweight="bold")
    draw_box(ax, 0.84, 0.78, 0.24, 0.10, "Voice Alert Synthesizer", "SAPI5 COM Isolated Thread", title_color=ACCENT_RED)
    draw_box(ax, 0.84, 0.60, 0.24, 0.10, "SQLite WAL Database", "Local driveguard.db Telemetry", title_color=ACCENT_CYAN)
    draw_box(ax, 0.84, 0.42, 0.24, 0.10, "Streamlit Desktop HUD", "Port 8501 Multi-View Console", title_color=ACCENT_PURPLE)
    draw_box(ax, 0.84, 0.24, 0.24, 0.10, "Mobile PWA Cockpit", "Port 8000 Starlette ASGI Stream", title_color=ACCENT_GREEN)
    draw_box(ax, 0.84, 0.10, 0.24, 0.08, "Evidence Snapshot Store", "snapshots/*.jpg Incident Frames", title_color=ACCENT_ORANGE)

    draw_arrow(ax, 0.66, 0.20, 0.72, 0.78)
    draw_arrow(ax, 0.66, 0.18, 0.72, 0.60)
    draw_arrow(ax, 0.66, 0.16, 0.72, 0.42)
    draw_arrow(ax, 0.66, 0.14, 0.72, 0.24)
    draw_arrow(ax, 0.66, 0.12, 0.72, 0.10)

    plt.tight_layout()
    plt.savefig(OUT_DIR / "4_system_architecture.png", dpi=300, bbox_inches="tight", facecolor=BG_COLOR)
    plt.close()


# ==========================================
# 3. USE CASE DIAGRAM
# ==========================================
def render_use_case_diagram():
    fig, ax = plt.subplots(figsize=(12, 8), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "5. DriveGuard AI — Use Case Diagram", ha="center", va="center", color=TEXT_MAIN, fontsize=14, fontweight="bold")

    # Actors
    def draw_actor(x, y, name):
        circle = Circle((x, y + 0.03), 0.025, fc=CARD_BG, ec=ACCENT_CYAN, lw=2, zorder=3)
        ax.add_patch(circle)
        ax.plot([x, x], [y + 0.005, y - 0.03], color=ACCENT_CYAN, lw=2, zorder=3)
        ax.plot([x - 0.02, x + 0.02], [y - 0.01, y - 0.01], color=ACCENT_CYAN, lw=2, zorder=3)
        ax.plot([x, x - 0.015], [y - 0.03, y - 0.055], color=ACCENT_CYAN, lw=2, zorder=3)
        ax.plot([x, x + 0.015], [y - 0.03, y - 0.055], color=ACCENT_CYAN, lw=2, zorder=3)
        ax.text(x, y - 0.075, name, ha="center", va="top", color=TEXT_MAIN, fontsize=8.5, fontweight="bold", zorder=3)

    draw_actor(0.10, 0.72, "Vehicle Driver\n/ Operator")
    draw_actor(0.10, 0.32, "Passenger\n/ Co-Driver")
    draw_actor(0.90, 0.72, "Fleet Auditor\n/ Admin")
    draw_actor(0.90, 0.32, "Edge Sensor\nHardware")

    # System Boundary Box
    system_box = FancyBboxPatch((0.23, 0.05), 0.54, 0.85, boxstyle="round,pad=0.02,rounding_size=0.03", ec=BORDER, fc="#0F141C", lw=2, zorder=1)
    ax.add_patch(system_box)
    ax.text(0.50, 0.88, "DriveGuard AI System Boundary", ha="center", va="center", color=ACCENT_CYAN, fontsize=10, fontweight="bold")

    # Use Cases (Ovals)
    ucs = [
        (0.50, 0.80, "Select Vehicle Profile (Bus/Car/Truck)"),
        (0.50, 0.70, "View Real-Time Dual HUD Streams"),
        (0.50, 0.60, "Receive Forward Collision Warning (FCW)"),
        (0.50, 0.50, "Receive Speed-Aware Pothole Alert (RHW)"),
        (0.50, 0.40, "Receive Drowsiness & Fatigue Warning (DMS)"),
        (0.50, 0.30, "Receive Window Intrusion Alert (Head/Hand)"),
        (0.50, 0.20, "Access Touchscreen Mobile Cockpit PWA"),
        (0.50, 0.10, "Review Incident Evidence & GPS Hazard Heatmap"),
    ]

    for (ux, uy, utext) in ucs:
        uc_box = FancyBboxPatch((ux - 0.20, uy - 0.032), 0.40, 0.064, boxstyle="round,pad=0.01,rounding_size=0.03", ec=ACCENT_BLUE, fc=CARD_BG, lw=1.2, zorder=2)
        ax.add_patch(uc_box)
        ax.text(ux, uy, utext, ha="center", va="center", color=TEXT_MAIN, fontsize=8, fontweight="bold", zorder=3)

    # Actor connections
    for uy in [0.80, 0.70, 0.60, 0.50, 0.40]:
        ax.plot([0.13, 0.30], [0.72, uy], color=BORDER, lw=1.2, ls="--", zorder=2)

    for uy in [0.30, 0.20]:
        ax.plot([0.13, 0.30], [0.32, uy], color=BORDER, lw=1.2, ls="--", zorder=2)

    for uy in [0.80, 0.10]:
        ax.plot([0.87, 0.70], [0.72, uy], color=BORDER, lw=1.2, ls="--", zorder=2)

    for uy in [0.60, 0.50, 0.40, 0.30]:
        ax.plot([0.87, 0.70], [0.32, uy], color=BORDER, lw=1.2, ls="--", zorder=2)

    plt.tight_layout()
    plt.savefig(OUT_DIR / "5_use_case_diagram.png", dpi=300, bbox_inches="tight", facecolor=BG_COLOR)
    plt.close()


# ==========================================
# 4. DFD LEVEL 0 (CONTEXT DIAGRAM)
# ==========================================
def render_dfd_level_0():
    fig, ax = plt.subplots(figsize=(11, 7), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.95, "6.1 Data Flow Diagram (DFD) — Level 0 Context Diagram", ha="center", va="center", color=TEXT_MAIN, fontsize=13, fontweight="bold")

    # Center Process Circle
    center_circle = Circle((0.5, 0.5), 0.16, fc=CARD_BG, ec=ACCENT_CYAN, lw=2.5, zorder=2)
    ax.add_patch(center_circle)
    ax.text(0.5, 0.53, "0.0\nDriveGuard AI", ha="center", va="center", color=TEXT_MAIN, fontsize=11, fontweight="bold", zorder=3)
    ax.text(0.5, 0.44, "Edge Safety\nPlatform", ha="center", va="center", color=ACCENT_CYAN, fontsize=8.5, zorder=3)

    # External Entities
    draw_box(ax, 0.15, 0.78, 0.22, 0.10, "Optical Cameras", "Forward Road & Cabin Streams", title_color=ACCENT_BLUE)
    draw_box(ax, 0.15, 0.22, 0.22, 0.10, "GPS Sensor Suite", "NMEA Telemetry & Kinematics", title_color=ACCENT_GREEN)
    draw_box(ax, 0.85, 0.78, 0.22, 0.10, "Vehicle Operator / Driver", "Auditory Warnings & Cockpit HUD", title_color=ACCENT_RED)
    draw_box(ax, 0.85, 0.22, 0.22, 0.10, "Fleet Auditor / Storage", "SQLite Records & JPEG Snapshots", title_color=ACCENT_ORANGE)

    # Flows
    draw_arrow(ax, 0.26, 0.75, 0.37, 0.60, label="Raw Video Frames")
    draw_arrow(ax, 0.26, 0.25, 0.37, 0.40, label="Velocity & Heading")
    draw_arrow(ax, 0.63, 0.60, 0.74, 0.75, label="Voice Alerts & Visual HUD")
    draw_arrow(ax, 0.63, 0.40, 0.74, 0.25, label="Persisted Incident Data")

    plt.tight_layout()
    plt.savefig(OUT_DIR / "6_dfd_level_0.png", dpi=300, bbox_inches="tight", facecolor=BG_COLOR)
    plt.close()


# ==========================================
# 5. DFD LEVEL 1
# ==========================================
def render_dfd_level_1():
    fig, ax = plt.subplots(figsize=(12, 8), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "6.2 Data Flow Diagram (DFD) — Level 1 Decomposed Processes", ha="center", va="center", color=TEXT_MAIN, fontsize=13, fontweight="bold")

    # Processes
    draw_box(ax, 0.18, 0.78, 0.24, 0.11, "1.0 Frame Acquisition", "Multi-Threaded Video Grabber", title_color=ACCENT_CYAN)
    draw_box(ax, 0.50, 0.85, 0.24, 0.10, "2.0 Forward Threat Engine", "YOLOv8 + ByteTrack + Pinhole", title_color=ACCENT_BLUE)
    draw_box(ax, 0.50, 0.68, 0.24, 0.10, "3.0 Road Distress Engine", "YOLOv8s Pothole + Speed TTC", title_color=ACCENT_ORANGE)
    draw_box(ax, 0.50, 0.51, 0.24, 0.10, "4.0 Driver DMS Engine", "MediaPipe 478 Mesh (EAR/MAR)", title_color=ACCENT_RED)
    draw_box(ax, 0.50, 0.34, 0.24, 0.10, "5.0 Window Intrusion Engine", "33-Point Pose + Ray-Casting", title_color=ACCENT_GREEN)
    draw_box(ax, 0.82, 0.60, 0.24, 0.12, "6.0 Priority Arbiter", "De-bouncing & Alert Dispatch", title_color=ACCENT_PURPLE, border=ACCENT_PURPLE)

    # Data Stores
    draw_box(ax, 0.82, 0.25, 0.24, 0.09, "D1: SQLite Database", "driveguard.db (WAL Mode)", title_color=ACCENT_CYAN)
    draw_box(ax, 0.50, 0.15, 0.24, 0.09, "D2: Evidence Storage", "snapshots/*.jpg Files", title_color=ACCENT_ORANGE)

    # Arrows
    draw_arrow(ax, 0.30, 0.80, 0.38, 0.85)
    draw_arrow(ax, 0.30, 0.78, 0.38, 0.68)
    draw_arrow(ax, 0.30, 0.76, 0.38, 0.51)
    draw_arrow(ax, 0.30, 0.74, 0.38, 0.34)

    draw_arrow(ax, 0.62, 0.85, 0.70, 0.65)
    draw_arrow(ax, 0.62, 0.68, 0.70, 0.62)
    draw_arrow(ax, 0.62, 0.51, 0.70, 0.58)
    draw_arrow(ax, 0.62, 0.34, 0.70, 0.55)

    draw_arrow(ax, 0.82, 0.54, 0.82, 0.30, label="Write Records")
    draw_arrow(ax, 0.75, 0.54, 0.58, 0.20, label="Save JPEGs")

    plt.tight_layout()
    plt.savefig(OUT_DIR / "6_dfd_level_1.png", dpi=300, bbox_inches="tight", facecolor=BG_COLOR)
    plt.close()


# ==========================================
# 6. CODE ARCHITECTURE
# ==========================================
def render_code_architecture():
    fig, ax = plt.subplots(figsize=(12, 8), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "7. DriveGuard AI — Up-to-Date Codebase & Module Linkage", ha="center", va="center", color=TEXT_MAIN, fontsize=13, fontweight="bold")

    draw_box(ax, 0.16, 0.75, 0.22, 0.12, "app.py", "Streamlit Desktop Entry Point", title_color=ACCENT_PURPLE, border=ACCENT_PURPLE)
    draw_box(ax, 0.16, 0.40, 0.22, 0.12, "server.py", "Starlette / Uvicorn ASGI Server", title_color=ACCENT_GREEN, border=ACCENT_GREEN)

    draw_box(ax, 0.50, 0.75, 0.26, 0.14, "core/engine.py", "Central SafetyEngine\nSynchronizes Road + Cabin Feeds", title_color=ACCENT_CYAN, border=ACCENT_CYAN)
    draw_box(ax, 0.50, 0.40, 0.26, 0.12, "core/event_manager.py", "Central Event Bus\nRoutes Alerts to Audio & DB", title_color=ACCENT_ORANGE)

    draw_box(ax, 0.84, 0.85, 0.24, 0.09, "modules/object_detection/", "YOLOv8n + ByteTrack", title_color=ACCENT_BLUE)
    draw_box(ax, 0.84, 0.70, 0.24, 0.09, "modules/pothole_detection/", "YOLOv8s + Speed TTC", title_color=ACCENT_ORANGE)
    draw_box(ax, 0.84, 0.55, 0.24, 0.09, "modules/drowsiness_detection/", "FaceLandmarker EAR & MAR", title_color=ACCENT_RED)
    draw_box(ax, 0.84, 0.40, 0.24, 0.09, "modules/window_monitoring/", "PoseLandmarker + Raycast", title_color=ACCENT_GREEN)
    draw_box(ax, 0.84, 0.22, 0.24, 0.09, "mobile/app.js & index.html", "Mobile PWA Client HUD", title_color=ACCENT_CYAN)

    draw_arrow(ax, 0.27, 0.75, 0.37, 0.75)
    draw_arrow(ax, 0.27, 0.40, 0.37, 0.70)
    draw_arrow(ax, 0.50, 0.68, 0.50, 0.46)

    draw_arrow(ax, 0.63, 0.78, 0.72, 0.85)
    draw_arrow(ax, 0.63, 0.75, 0.72, 0.70)
    draw_arrow(ax, 0.63, 0.72, 0.72, 0.55)
    draw_arrow(ax, 0.63, 0.69, 0.72, 0.40)
    draw_arrow(ax, 0.27, 0.38, 0.72, 0.22)

    plt.tight_layout()
    plt.savefig(OUT_DIR / "7_code_architecture.png", dpi=300, bbox_inches="tight", facecolor=BG_COLOR)
    plt.close()


# ==========================================
# 7. EXPECTED OUTCOME
# ==========================================
def render_expected_outcome():
    fig, ax = plt.subplots(figsize=(12, 7.5), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "8. DriveGuard AI — Expected Outcome & Live HUD Display", ha="center", va="center", color=TEXT_MAIN, fontsize=13, fontweight="bold")

    # HUD Outer Container
    hud = FancyBboxPatch((0.08, 0.08), 0.84, 0.82, boxstyle="round,pad=0.02,rounding_size=0.03", ec="#1F2839", fc="#111622", lw=2, zorder=1)
    ax.add_patch(hud)

    # Top Status Bar
    draw_box(ax, 0.20, 0.84, 0.18, 0.06, "STATUS: ACTIVE", "Latency: 42ms (23.8 FPS)", title_color=ACCENT_GREEN)
    draw_box(ax, 0.42, 0.84, 0.18, 0.06, "PROFILE: PASSENGER CAR", "Calibrated Pinhole Offsets", title_color=ACCENT_BLUE)
    draw_box(ax, 0.64, 0.84, 0.18, 0.06, "GPS SPEED: 54 KM/H", "Smooth Kinematics Stream", title_color=ACCENT_ORANGE)
    draw_box(ax, 0.83, 0.84, 0.14, 0.06, "SAFETY: 98/100", "0 Accidents Logged", title_color=ACCENT_CYAN)

    # Dual Video Screens
    # Screen 1: Road
    draw_box(ax, 0.30, 0.52, 0.38, 0.46, "FORWARD ROAD CAMERA FEED", "", title_color=ACCENT_BLUE, bg="#0A0E17", border="#2A3448")
    draw_box(ax, 0.30, 0.60, 0.28, 0.08, "[Car Ahead] Dist: 12.4m", "TTC: 2.1s (Warning: Close)", title_color=ACCENT_ORANGE, bg="#2D2214", border=ACCENT_ORANGE)
    draw_box(ax, 0.30, 0.44, 0.28, 0.08, "[Pothole Detected]", "Severity: HIGH | Action: Avoid", title_color=ACCENT_RED, bg="#331414", border=ACCENT_RED)
    draw_box(ax, 0.30, 0.33, 0.32, 0.05, "-- Dynamic Green Driving Corridor --", "", title_color=ACCENT_GREEN, bg="#0A1E14")

    # Screen 2: Cabin
    draw_box(ax, 0.70, 0.52, 0.38, 0.46, "INTERIOR CABIN CAMERA FEED", "", title_color=ACCENT_PURPLE, bg="#0A0E17", border="#2A3448")
    draw_box(ax, 0.70, 0.60, 0.28, 0.08, "[Driver DMS Alert]", "EAR: 0.18 (MICRO-SLEEP ALARM)", title_color=ACCENT_RED, bg="#331414", border=ACCENT_RED)
    draw_box(ax, 0.70, 0.44, 0.28, 0.08, "[Window Intrusion Alert]", "Hand Breaching Window Zone!", title_color=ACCENT_RED, bg="#331414", border=ACCENT_RED)
    draw_box(ax, 0.70, 0.33, 0.32, 0.05, "-- 33-Joint Pose Skeleton: Tracked --", "", title_color=ACCENT_CYAN, bg="#0C1B26")

    # Bottom Banner
    draw_box(ax, 0.50, 0.15, 0.78, 0.08, "VOICE WARNING DISPATCH: 'Warning! Passenger hand outside window. Please keep arms inside.'", "Logged into SQLite Database • Snapshot Captured: snapshots/20261128_0206_window.jpg", title_color=ACCENT_RED, bg="#211015", border=ACCENT_RED)

    plt.tight_layout()
    plt.savefig(OUT_DIR / "8_expected_outcome.png", dpi=300, bbox_inches="tight", facecolor=BG_COLOR)
    plt.close()


def main():
    print("Generating 7 high-resolution diagrams in diagrams/ ...")
    render_proposed_model()
    print("✓ 1/7: 3_proposed_model.png")
    render_system_architecture()
    print("✓ 2/7: 4_system_architecture.png")
    render_use_case_diagram()
    print("✓ 3/7: 5_use_case_diagram.png")
    render_dfd_level_0()
    print("✓ 4/7: 6_dfd_level_0.png")
    render_dfd_level_1()
    print("✓ 5/7: 6_dfd_level_1.png")
    render_code_architecture()
    print("✓ 6/7: 7_code_architecture.png")
    render_expected_outcome()
    print("✓ 7/7: 8_expected_outcome.png")
    print("\nAll 7 diagrams successfully saved to:", OUT_DIR)


if __name__ == "__main__":
    main()
