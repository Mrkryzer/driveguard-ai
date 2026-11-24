# DriveGuard AI — Production & Competition Deployment Guide

DriveGuard AI supports 5 distinct deployment pathways tailored for competitions, vehicle edge installations, local network demonstrations, and public cloud evaluation.

---

## 🚀 Deployment Mode Matrix

| Deployment Target | Best Suited For | Cloud / Internet Needed? | Hardware Needed | Setup Time |
|---|---|:---:|---|:---:|
| **1. Streamlit Community Cloud** | Public submission link, remote jury access | Yes | Any web browser / phone | ~2 mins |
| **2. Local Network (In-Vehicle Wi-Fi)** | Vehicle tablet, judge's phone on local hotspot | No (Offline) | Laptop + Wi-Fi / Hotspot | Instant |
| **3. Instant Public HTTPS Tunnel** | Sharing live local session globally right now | Yes (Temporary) | Existing Laptop | 30 secs |
| **4. Docker Containerization** | Linux edge boxes, Intel NUC, Raspberry Pi 5 | Optional | Docker engine | ~3 mins |
| **5. 1-Click Desktop Kiosk** | Vehicle boot auto-start, field presentation | No (100% Offline) | Windows laptop / PC | Instant |

---

## Mode 1: Free Streamlit Community Cloud Deployment (Worldwide Access)

Deploying to **Streamlit Community Cloud** allows anyone (judges, professors, attendees) to open the interactive dashboard from their smartphone or computer worldwide.

### Prerequisites
- A free [GitHub](https://github.com/) account
- A free [Streamlit Cloud](https://share.streamlit.io/) account

### Step 1: Create a GitHub Repository & Push Code
In your PowerShell terminal:
```powershell
# 1. Initialize remote origin (replace YOUR_USERNAME and YOUR_REPO)
git remote add origin https://github.com/YOUR_USERNAME/driveguard-ai.git
git branch -M main
git push -u origin main
```

### Step 2: Deploy on Streamlit Community Cloud
1. Go to **[share.streamlit.io](https://share.streamlit.io)** and sign in with GitHub.
2. Click **"New app"**.
3. Select your repository: `YOUR_USERNAME/driveguard-ai`.
4. Branch: `main`.
5. Main file path: `app.py`.
6. Click **"Deploy!"**.
7. Streamlit Cloud will read `requirements.txt` and `packages.txt`, install dependencies, and launch your live public web app with a custom URL (e.g., `https://driveguard-ai.streamlit.app`).

*Note on Cloud Cameras:* In the cloud, physical USB webcams are not attached. The app automatically utilizes `data/sample_road.mp4` for continuous road simulation, and `st.camera_input` in the Module Workbench for browser/phone camera testing!

---

## Mode 2: Local Network Deployment (In-Vehicle Hotspot / Wi-Fi)

Run DriveGuard AI on your laptop, and view/interact with the dashboard from an **iPad, Android tablet mounted on the dashboard, or a judge's phone**.

### Step 1: Connect Devices to the Same Wi-Fi / Phone Hotspot
Connect your laptop and mobile device to the same Wi-Fi network or mobile hotspot.

### Step 2: Start the DriveGuard Server
Run in PowerShell:
```powershell
& C:\Users\abhin\Downloads\miniprjrct\.venv311\Scripts\streamlit.exe run app.py --server.port 8501 --server.address 0.0.0.0
```

### Step 3: Open on Any Mobile Device / Tablet
Your machine's current local IP address is:  
👉 **`http://10.165.224.122:8501`**

*(If connection is blocked by Windows Firewall, run once in Admin PowerShell: `New-NetFirewallRule -DisplayName "DriveGuard AI" -Direction Inbound -LocalPort 8501 -Protocol TCP -Action Allow`)*

---

## Mode 3: Instant Public HTTPS Tunnel (Zero Setup)

If you want to immediately generate a temporary public HTTPS link pointing directly to your running laptop:

### Option A: Via Cloudflare Quick Tunnel (Recommended, No Account Needed)
1. Download `cloudflared.exe` from Cloudflare:
   ```powershell
   winget install --id Cloudflare.cloudflared
   ```
2. Start the tunnel to port 8501:
   ```powershell
   cloudflared tunnel --url http://localhost:8501
   ```
3. Cloudflare will output an instant, secure HTTPS link (e.g., `https://random-subdomain.trycloudflare.com`) that you can share with anyone immediately!

### Option B: Via LocalTunnel (Node.js)
```powershell
npx localtunnel --port 8501
```

---

## Mode 4: Docker Container Deployment

For industrial vehicular installations running Linux (Ubuntu, Debian, Raspberry Pi OS, or AWS EC2 edge instances):

```bash
# 1. Build the production container image
docker build -t driveguard-ai:latest .

# 2. Run the container detached with volume mounts
docker run -d \
  --name driveguard \
  -p 8501:8501 \
  --restart unless-stopped \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/snapshots:/app/snapshots \
  driveguard-ai:latest

# Or using docker-compose
docker compose up -d
```
Access at: `http://localhost:8501`

---

## Mode 5: 1-Click Desktop Kiosk (`run_driveguard.bat`)

For in-vehicle computers booting automatically on vehicle start:
1. Double-click **`run_driveguard.bat`** in the project root.
2. The batch script automatically activates the Python 3.11 environment, isolates the YOLO directory, starts the server, and opens the default browser directly to the dashboard.
3. To start automatically on Windows boot: create a shortcut to `run_driveguard.bat` and place it in the Windows Startup folder (`shell:startup`).
