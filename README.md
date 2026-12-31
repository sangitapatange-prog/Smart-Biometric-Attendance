# Smart-Biometric-Attendance
🎯 Open-Source Smart Biometric Attendance System
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Cloud%20Ready-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![DeepFace](https://img.shields.io/badge/AI-DeepFace%20(ArcFace%20%2B%20RetinaFace)-00A67E?style=for-the-badge)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)
[![Status](https://img.shields.io/badge/Deployment-Live%20in%20Production-brightgreen?style=for-the-badge)]()
A zero-cost, hardware-free biometric attendance framework engineered for schools, colleges, and small institutions that cannot afford proprietary biometric terminals or recurring SaaS subscriptions.
Built, maintained, and actively deployed in production at Bhavan's GVM (Girdhardas Mohota Vidya Mandir), Hinganghat, Maharashtra, India, managing daily attendance for 46 faculty and staff members—and officially felicitated by the school administration.
---
💡 The Problem & Why This Exists
Thousands of schools and non-profits in Tier-2 and Tier-3 towns still rely on manual paper registers because:
Dedicated biometric fingerprint/face terminals are expensive to purchase and maintain.
Commercial SaaS attendance platforms charge recurring per-user monthly fees.
Paper registers are prone to proxy attendance, human error, and hours of manual monthly compilation.
The Solution: Turn any standard smartphone, tablet, or laptop webcam into a secure, real-time biometric attendance kiosk—running completely on open-source AI models and free-tier cloud infrastructure, with zero vendor lock-in.
---
🏗️ System Architecture
```text
┌─────────────────────────────────────────────────────────────────────────┐
│                     1. LOCAL REGISTRATION ENGINE                        │
│              (multi_user_attendance.py — Windows/Desktop)               │
│  [Webcam (CAP_DSHOW)] ─▶ [Background Thread: RetinaFace + ArcFace]      │
│                       ─▶ [512-D L2-Normalized Vector] ─▶ [Git Auto-Sync]│
└────────────────────────────────────┬────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                  2. MOBILE / KIOSK ATTENDANCE SCANNER                   │
│                  (mobile_scanner.py — Streamlit Cloud)                  │
│  [GPS Geo-Fence Check] ─▶ [Live Camera Capture] ─▶ [Cosine Distance +   │
│   Ambiguity Margin Check] ─▶ [User Confirmation UI] ─▶ [gTTS Voice]     │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │ (3-Attempt Auto-Retry Engine)
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                     3. CLOUD STORAGE & COMMAND CENTER                   │
│           [Google Sheets API (gspread)] ◀──▶ [Dashboard.py]             │
│  • Real-Time Live Tracking & Absentee List                              │
│  • Principal Command Center (SHA-256 PIN + 3-Step Email OTP Recovery)   │
│  • Manual Override Controls & Print-Ready Official Reports              │
└─────────────────────────────────────────────────────────────────────────┘
```
---
🧠 Deep-Dive: AI & Verification Pipeline
To ensure high accuracy under real-world school lighting (classrooms, corridors, and varying camera angles), the recognition engine uses a multi-stage verification pipeline:
Face Detection & 5-Point Alignment (`RetinaFace`): Detects the largest face in the frame, rejects faces that are too far (`w < 60px` or `h < 60px`), and aligns facial landmarks before feature extraction.
512-D Feature Extraction (`ArcFace`): Generates a 512-dimensional facial embedding and applies L2 Normalization so every vector lies on a unit hypersphere.
Cosine-Distance Thresholding: Compares the live vector against stored staff vectors using cosine distance.
Ambiguity Margin Guard (`margin < 0.05`): Even if a face passes the distance threshold, the system compares the top-1 match against the top-2 closest match. If the gap is too narrow, it blocks the match and prompts a retake—drastically reducing false positives between similar-looking staff.
Human-in-the-Loop Confirmation: Displays the matched identity on screen and requires explicit confirmation ("Yes, Confirm & Save" / "No, Mismatch") before writing to the attendance ledger, paired with `gTTS` audio confirmation.
---
✨ Key Features & Production Engineering
📍 Security & Anti-Proxy Controls
Campus GPS Geo-Fencing: Uses `streamlit-geolocation` and `geopy` geodesic distance calculations to verify that every scan originates strictly inside the configured campus perimeter.
Shift Window Enforcement: Configurable morning `Time IN` and afternoon `Time OUT` windows prevent out-of-hours or duplicate logging.
Principal Command Center Security: Protected by SHA-256 PIN hashing with a built-in 3-step Email OTP recovery flow for zero-lockout administration.
⚡ Reliability & Performance
3-Attempt API Auto-Retry Engine: Handles Google Sheets API rate limits and transient network spikes during peak morning arrival rush without dropping attendance records.
Non-Blocking Desktop Registration: `multi_user_attendance.py` runs `DeepFace.represent()` on a background `threading.Thread` so the OpenCV UI never triggers Windows "Not Responding" freezes.
Cross-Camera & Focus Handling: Uses `cv2.CAP_DSHOW` for fast Windows camera initialization, live camera switching (`C` key), mirror preview, and `ctypes` foreground window focus.
Smart Dashboard Caching: Minimizes API quota usage while keeping live tracking responsive.
📊 Admin & Reporting Suite (`Dashboard.py`)
Live staff attendance table with filters by Teacher Name, Date, and Status.
Automated Today's Live Absentee List cross-referenced against the master staff roster.
Direct manual override controls for Principal/Admin emergencies.
Print-ready official attendance reports.
---
🛠️ Tech Stack
Layer	Technologies Used
Frontend & Kiosk UI	Streamlit, `streamlit-geolocation`, `gTTS` (Text-to-Speech)
Computer Vision & AI	DeepFace (`RetinaFace` + `ArcFace`), OpenCV (`opencv-python-headless`), NumPy
Cloud Backend & Sync	Google Sheets API (`gspread`, `oauth2client`), JSON Vector Store
Geo-Fencing & Security	Geopy, `hashlib` (SHA-256), `werkzeug`, SMTP Email OTP
Desktop Capture Utility	OpenCV (`CAP_DSHOW`), Python `threading`, `ctypes`, `qrcode`
---
📂 Repository Structure
```text
├── mobile_scanner.py          # Mobile/Kiosk face scanner with GPS geo-fencing & voice feedback
├── Dashboard.py               # Real-time Admin Dashboard & Principal Command Center
├── multi_user_attendance.py   # Multi-threaded desktop AI registration & staff management engine
├── requirements.txt           # Production Python dependencies
├── .gitignore                 # Blocks private biometric data, photos & API credentials
└── LICENSE                    # MIT License
```
> **🔒 Privacy & Data Protection Notice:**  
> To strictly protect staff privacy, **no real biometric data or credentials are stored in this public repository**. All production face embeddings (`database.json`), staff photographs (`Face_Vault/`), name mappings (`names_mapping.txt`), backup QR codes (`Teacher_QRs/`), and Google Cloud service keys are excluded via `.gitignore`.
---
🚀 Quick Start (Self-Hosting Guide)
1. Clone the Repository
```bash
git clone https://github.com/sangitapatange-prog/<your-repo-name>.git
cd <your-repo-name>
```
2. Install Dependencies
```bash
pip install -r requirements.txt
```
3. Configure Secrets (`.streamlit/secrets.toml`)
Create a `.streamlit/secrets.toml` file in the project root with your Google Cloud Service Account credentials and Admin settings:
```toml
[gcp_service_account]
type = "service_account"
project_id = "your-gcp-project-id"
private_key_id = "your-private-key-id"
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "your-service-account@your-project.iam.gserviceaccount.com"
client_id = "your-client-id"
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"

[admin]
sheet_name = "School_Attendance_Sheet"
sender_email = "your-admin-email@gmail.com"
sender_app_password = "your-16-char-app-password"
```
4. Configure Campus Coordinates & Shift Timings
Update the campus latitude, longitude, geo-fence radius (recommended: `150`–`250` meters for production), and school shift timings in `mobile_scanner.py`.
5. Register Staff Profiles Locally
Run the desktop registration engine to capture clean, aligned 512-D facial embeddings:
```bash
python multi_user_attendance.py
```
Press `C` to switch between front/rear cameras.
Press `S` to save the locked face vector, `R` to retake, or `Q` to cancel.
6. Launch the Scanner & Dashboard
```bash
# Run the Mobile/Kiosk Scanner
streamlit run mobile_scanner.py

# Run the Real-Time Admin Dashboard
streamlit run Dashboard.py
```
---
🗺️ Open-Source Roadmap
[ ] Config-Driven Multi-Institution Setup: Decouple all school-specific parameters (GPS coordinates, shift rules, branding, and thresholds) into a single `config.yaml` file so any school can deploy without editing Python code.
[ ] Anti-Spoofing / Liveness Detection: Integrate lightweight blink/head-pose liveness checks to block photo or phone-screen spoofing.
[ ] Modular Database Backends: Add local-first SQLite and PostgreSQL support alongside Google Sheets.
[ ] One-Command Docker Deployment: Provide `Dockerfile` and `docker-compose.yml` for effortless on-premise school server hosting.
[ ] Automated Test Suite (`pytest`): Add unit tests for geo-fencing boundaries, API retry logic, and cosine-distance edge cases.
---
🤝 Contributing
Contributions, issues, and feature requests are welcome! If you'd like to help make zero-cost biometric attendance accessible to more schools:
Fork the repository.
Create your feature branch (`git checkout -b feature/liveness-detection`).
Commit your changes (`git commit -m "Add lightweight liveness check"`).
Push to the branch (`git push origin feature/liveness-detection`) and open a Pull Request.
---
👤 Author & Recognition
Yatharth Deshmukh  
Student & Independent Open-Source Developer — Hinganghat, Maharashtra, India  
Officially felicitated by Bhavan's GVM for engineering and deploying the institution's Smart Biometric Attendance System.
---
📄 License
Distributed under the MIT License. See `LICENSE` for more information.
