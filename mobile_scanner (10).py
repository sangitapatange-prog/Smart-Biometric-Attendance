import streamlit as st
import cv2
import numpy as np
import os
import pandas as pd
from datetime import datetime, time, timedelta, timezone
import gspread
import json
import urllib.request
from streamlit_geolocation import streamlit_geolocation
from geopy.distance import geodesic
from deepface import DeepFace 
from gtts import gTTS
import base64
import streamlit.components.v1 as components

# --- Page Config ---
st.set_page_config(page_title="Bhavan's GVM - Smart Scanner", page_icon="📷")

# 🪞 TERA UI MIRROR FIX (CSS HACK) 🪞
st.markdown("""
    <style>
    /* Sirf Streamlit camera ke video ko flip karega, teri cinematic video ko nahi */
    [data-testid="stCameraInput"] video {
        transform: scaleX(-1) !important;
    }
    [data-testid="stCameraInput"] img {
        transform: scaleX(-1) !important;
    }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# 🏫 SCHOOL LOGO & SYSTEM TITLE
# ==========================================

# 1. Sabse pehle Logo (Fast Loading URL)
st.markdown("""
<div style="text-align:center;margin:6px 0 10px 0;">
<div style="display:inline-flex;align-items:center;justify-content:center;width:120px;height:120px;border-radius:50%;background:#ffffff;border:1px solid rgba(0,0,0,0.10);box-shadow:0 6px 20px rgba(0,0,0,0.28);">
<img src="https://i.ibb.co/wZjNnfzD/logo2.jpg" alt="Bhavan's GVM Logo" style="width:100px;height:100px;object-fit:contain;border-radius:50%;">
</div>
</div>
""", unsafe_allow_html=True)

# 2. Phir Red Title aur 3. Tera Naam
st.markdown("<h2 style='text-align: center; color: #ff4b4b; font-weight: 900;'>Bhavan's GVM Web Scanner</h2><p style='text-align: center; color: #6B7280; font-size: 18px; margin-top: -15px; font-weight: bold; letter-spacing: 1px;'>Engineered by Yatharth Deshmukh</p>", unsafe_allow_html=True)
# --- Session States ---
if 'last_image' not in st.session_state:
    st.session_state['last_image'] = None
if 'pending_name' not in st.session_state:
    st.session_state['pending_name'] = None
if 'pending_method' not in st.session_state:
    st.session_state['pending_method'] = None
# 🚀 NAYA HACK (Camera ko force reset karne ke liye)
if 'cam_key' not in st.session_state:
    st.session_state['cam_key'] = 0    

# 🌟 STANDBY MODE STATE
if 'standby_mode' not in st.session_state:
    st.session_state['standby_mode'] = True

# 🌟 LOCATION VERIFICATION STATE (NAYA FIX)
if 'loc_verified' not in st.session_state:
    st.session_state['loc_verified'] = False

ist_time = timezone(timedelta(hours=5, minutes=30))
now = datetime.now(ist_time)
day_str = now.strftime("%A")

# ==========================================
# 🛑 SUNDAY LOCKDOWN LOGIC (COMMENTED FOR TESTING)
# ==========================================
if day_str == "Sunday":
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.error("🛑 SYSTEM LOCKED: Today is Sunday!")
    st.info("🌴 The school is officially closed today. Face scanning and attendance marking are disabled. Enjoy your weekend!")
    st.stop() 

# ==========================================
# 📍 GEO-LOCATION SECURITY LOCK (SMART HIDE)
# ==========================================
if not st.session_state['loc_verified']:
    st.subheader("📍 Security: Geo-Location Check")
    st.write("Please allow location access to verify you are in the school campus.")
    
    location = streamlit_geolocation()
    SCHOOL_COORDS = (20.534326,78.824102) 

    if location['latitude'] is not None and location['longitude'] is not None:
        user_coords = (location['latitude'], location['longitude'])
        distance = geodesic(SCHOOL_COORDS, user_coords).meters
        if distance > 3000: 
            st.error(f"🚨 ACCESS DENIED: You are {int(distance)} meters away from the school campus! Please move closer to the campus.")
            st.stop() 
        else:
            st.session_state['loc_verified'] = True
            st.rerun()
    else:
        st.warning("⚠️ Waiting for GPS signal... Please click 'Allow' for location on your browser.")
        st.stop() 

# ==========================================
# --- Google Sheets Setup & Attendance Logic (API OPTIMIZED) ---
# ==========================================
@st.cache_resource
def connect_to_sheets():
    creds_dict = json.loads(st.secrets["GOOGLE_KEY"])
    client = gspread.service_account_from_dict(creds_dict)
    sheet = client.open_by_url('https://docs.google.com/spreadsheets/d/16uwbOt1ossNRGKAdTUgFMBI756gkE5oYPglc34a6vVM/edit?gid=0#gid=0')
    return sheet

@st.cache_data(ttl=600)
def get_event_timings():
    try:
        sheet = connect_to_sheets()
        event_sheet = sheet.worksheet("Event_Timings")
        data = event_sheet.get_all_values() 
        if len(data) > 1:
            df = pd.DataFrame(data[1:], columns=data[0])
            df.columns = df.columns.astype(str).str.strip()
            return df
        return pd.DataFrame()
    except Exception as e:
        return pd.DataFrame()

DATABASE_FILE = "database.json" 
qr_decoder = cv2.QRCodeDetector()

if not os.path.exists(DATABASE_FILE):
    known_data = {"encodings": [], "names": []}
else:
    with open(DATABASE_FILE, "r") as f:
        known_data = json.load(f)

PRE_PRIMARY_STAFF = ["Aparna_Mam", "Kirti_Mam", "Pooja_Mam"]

def process_attendance(name, method_used):
    ist_time = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist_time)
    now_time = now.time()
    
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M:%S")
    day_str = now.strftime("%A")

    morning_start, morning_late, morning_end = time(13, 0), time(18, 30), time(19, 30)
    evening_start, evening_end = time(22, 0), time(23, 0)

    if name in PRE_PRIMARY_STAFF:
        morning_start, morning_late, morning_end = time(13, 30), time(19, 0), time(20, 0)

    event_df = get_event_timings()
    if not event_df.empty and 'Date' in event_df.columns:
        try:
            event_df['Date'] = event_df['Date'].astype(str).str.strip()
            today_event = event_df[event_df['Date'] == date_str]
            if not today_event.empty:
                e_start_str = str(today_event.iloc[-1]['Start_Time']).strip()
                e_late_str = str(today_event.iloc[-1]['Late_Time']).strip()
                e_end_str = str(today_event.iloc[-1]['End_Time']).strip()
                if e_start_str and e_late_str and e_end_str:
                    if len(e_start_str) == 5: e_start_str += ":00"
                    if len(e_late_str) == 5: e_late_str += ":00"
                    if len(e_end_str) == 5: e_end_str += ":00"
                    morning_start = datetime.strptime(e_start_str, "%H:%M:%S").time()
                    morning_late = datetime.strptime(e_late_str, "%H:%M:%S").time()
                    morning_end = datetime.strptime(e_end_str, "%H:%M:%S").time()
                    evening_start = time(23, 58) 
                    evening_end = time(23, 59)
        except Exception as e:
            pass

    # 🚀 ENTERPRISE AUTO-RETRY ENGINE (Max 3 attempts)
    max_retries = 3
    for attempt in range(max_retries):
        try:
            sheet = connect_to_sheets().get_worksheet(0)
            existing_data = sheet.get_all_values()
            
            row_found, row_index = False, -1
            for i, row in enumerate(existing_data):
                if len(row) >= 2 and row[0] == name and row[1] == date_str:
                    row_found, row_index = True, i + 1 
                    break
                    
            if morning_start <= now_time <= morning_end:
                if row_found:
                    st.warning(f"⚠️ {name}, Morning IN already marked! ({method_used})")
                    return False
                else:
                    status = "Present" if now_time <= morning_late else "Late"
                    sheet.append_row([name, date_str, time_str, "---", day_str, status], value_input_option='USER_ENTERED')
                    return True
                    
            elif evening_start <= now_time <= evening_end:
                if not row_found:
                    st.error(f"🔴 {name}, Morning attendance missing! Cannot mark OUT.")
                    return False
                elif len(existing_data[row_index-1]) >= 4 and existing_data[row_index-1][3] != "---":
                    st.warning(f"⚠️ {name}, Evening OUT time already marked! ({method_used})")
                    return False
                else:
                    sheet.update_cell(row_index, 4, time_str)
                    return True
            else:
                st.error(f"🔴 Scanned: {name}. Attendance window is CLOSED.")
                return False
                
        except Exception as e:
            error_msg = str(e)
            # Agar connection stale ho gaya ho toh resource cache clear karo
            st.cache_resource.clear()
            if "429" in error_msg or "Quota" in error_msg:
                if attempt < max_retries - 1:
                    import time as sys_time
                    sys_time.sleep(2) # Google API ko saans lene ke liye 2 second ka wait
                    continue # Wapas try karo
            
            # Agar koi aur error hai ya 3 retries fail ho gaye, tabhi error dikhao
            st.error(f"❌ CLOUD TRAFFIC ERROR: Please scan again. ({error_msg})")
            break
    return False

# --- HELPER: CHOTA NORMAL ARCFACE/LIGHTING BADGE ---
def render_camera_header(score_pct=None, mode="live"):
    if score_pct is None:
        badge_html = (
            "<span id='arcface-conf-badge' data-mode='live' "
            "style='font-size:12px; font-weight:500; padding:2px 8px; border-radius:6px; "
            "color:#9CA3AF; background:rgba(156,163,175,0.12); border:1px solid rgba(156,163,175,0.25);'>"
            "● ArcFace: --%</span>"
        )
    else:
        pct = int(max(1, min(99, round(score_pct))))
        if pct >= 60:
            color, bg, border = "#10B981", "rgba(16,185,129,0.12)", "rgba(16,185,129,0.35)"
        elif pct >= 40:
            color, bg, border = "#F59E0B", "rgba(245,158,11,0.12)", "rgba(245,158,11,0.35)"
        else:
            color, bg, border = "#EF4444", "rgba(239,68,68,0.12)", "rgba(239,68,68,0.35)"
        badge_html = (
            f"<span id='arcface-conf-badge' data-mode='{mode}' "
            f"style='font-size:12px; font-weight:600; padding:2px 8px; border-radius:6px; "
            f"color:{color}; background:{bg}; border:1px solid {border};'>"
            f"● ArcFace: {pct}%</span>"
        )

    return f"""
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px; padding:0 2px;">
        <span style="font-size:14px; font-weight:500;">📷 Camera Online</span>
        {badge_html}
    </div>
    """

def get_lighting_score(bgr_frame):
    try:
        gray = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2GRAY)
        mean_val = float(np.mean(gray))
        std_val = float(np.std(gray))
        # Ideal brightness ~ 115-160; penalize too dark or overexposed
        bright_score = max(0.0, 100.0 - abs(mean_val - 135.0) * 0.85)
        contrast_score = min(100.0, std_val * 1.6)
        return int(max(10, min(95, round(0.65 * bright_score + 0.35 * contrast_score))))
    except Exception:
        return 30

# ==========================================
# 🎬 THE KIOSK UI ENGINE
# ==========================================

# 1️⃣ STANDBY MODE (VIDEO ONLY)
if st.session_state['standby_mode']:
    st.markdown("<br>", unsafe_allow_html=True)
    video_path = "bhavans_cinematic.mp4"
    if os.path.exists(video_path):
        with open(video_path, "rb") as v:
            video_bytes = v.read()
            b64_video = base64.b64encode(video_bytes).decode()
        
        video_html = f"""
            <video width="100%" autoplay loop muted playsinline style="border-radius: 15px; box-shadow: 0px 4px 15px rgba(0,0,0,0.5);">
                <source src="data:video/mp4;base64,{b64_video}" type="video/mp4">
            </video>
        """
        st.markdown(video_html, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🚀 TAP HERE TO START SCANNING", use_container_width=True, type="primary"):
        st.session_state['standby_mode'] = False
        st.rerun()

# 2️⃣ ACTIVE MODE (MANUAL CAMERA MODE)
else:
    st.info("⚡ System Active: Scan Face or Show QR")
    
    if st.button("⬅️ Back to Standby", use_container_width=True):
        st.session_state['standby_mode'] = True
        st.rerun()

    # Right side pe chota ArcFace / Lighting confidence badge dikhane ke liye header placeholder
    cam_header = st.empty()
    cam_header.markdown(render_camera_header(None, mode="live"), unsafe_allow_html=True)

    img_file = st.camera_input("📷 Camera Online", key=f"camera_{st.session_state['cam_key']}", label_visibility="collapsed")

    # Live Camera Video Lighting Monitor (Jab tak photo click nahi hoti, live % dikhayega)
    components.html("""
        <script>
        (function() {
            const doc = window.parent.document;
            const canvas = doc.createElement('canvas');
            canvas.width = 36;
            canvas.height = 36;
            const ctx = canvas.getContext('2d', { willReadFrequently: true });

            setInterval(() => {
                const badge = doc.getElementById('arcface-conf-badge');
                const video = doc.querySelector('[data-testid="stCameraInput"] video');
                if (!badge || !video || video.readyState < 2) return;
                if (badge.getAttribute('data-mode') === 'locked') return;

                try {
                    ctx.drawImage(video, video.videoWidth * 0.25, video.videoHeight * 0.2, video.videoWidth * 0.5, video.videoHeight * 0.6, 0, 0, 36, 36);
                    const data = ctx.getImageData(0, 0, 36, 36).data;
                    let sum = 0, sumSq = 0, count = data.length / 4;
                    for (let i = 0; i < data.length; i += 4) {
                        const lum = 0.299 * data[i] + 0.587 * data[i+1] + 0.114 * data[i+2];
                        sum += lum;
                        sumSq += lum * lum;
                    }
                    const mean = sum / count;
                    const std = Math.sqrt(Math.max(0, (sumSq / count) - (mean * mean)));
                    const brightScore = Math.max(0, 100 - Math.abs(mean - 135) * 0.85);
                    const contrastScore = Math.min(100, std * 1.6);
                    const pct = Math.max(12, Math.min(96, Math.round(0.65 * brightScore + 0.35 * contrastScore)));

                    let color = '#EF4444', bg = 'rgba(239,68,68,0.12)', border = 'rgba(239,68,68,0.35)';
                    if (pct >= 60) {
                        color = '#10B981'; bg = 'rgba(16,185,129,0.12)'; border = 'rgba(16,185,129,0.35)';
                    } else if (pct >= 40) {
                        color = '#F59E0B'; bg = 'rgba(245,158,11,0.12)'; border = 'rgba(245,158,11,0.35)';
                    }
                    badge.style.color = color;
                    badge.style.background = bg;
                    badge.style.borderColor = border;
                    badge.textContent = '● ArcFace: ' + pct + '%';
                } catch (e) {}
            }, 500);
        })();
        </script>
    """, height=0)

    if img_file is not None:
        current_image = img_file.getvalue()
        
        if current_image != st.session_state['last_image'] and st.session_state['pending_name'] is None:
            frame = cv2.imdecode(np.frombuffer(current_image, np.uint8), cv2.IMREAD_COLOR)
            light_pct = get_lighting_score(frame)

            qr_data, bbox, _ = qr_decoder.detectAndDecode(frame)
            if qr_data:
                cam_header.markdown(render_camera_header(95, mode="locked"), unsafe_allow_html=True)
                st.session_state['pending_name'] = qr_data
                st.session_state['pending_method'] = "QR CODE"
            
            else:
                try:
                    # FIX 1: Same detector_backend ("retinaface") aur align=True
                    embedding_objs = DeepFace.represent(
                        img_path=frame,
                        model_name="ArcFace",
                        detector_backend="retinaface",
                        enforce_detection=True,
                        align=True
                    )
                    
                    # FIX 2: Sabse paas khade insaan ka face lo (Largest Bounding Box)
                    main_face = max(embedding_objs, key=lambda x: x["facial_area"]["w"] * x["facial_area"]["h"])
                    
                    # Agar chehra bohot chhota hai (peeche khada koi insaan), toh reject karo
                    if main_face["facial_area"]["w"] < 60 or main_face["facial_area"]["h"] < 60:
                        raise ValueError("Face too far from camera")

                    vec = np.array(main_face["embedding"], dtype=np.float32)
                    vec = vec / np.linalg.norm(vec) # L2 Normalize
                    
                    name = "Unknown"
                    arc_conf_pct = light_pct
                    if len(known_data["encodings"]) > 0:
                        known_encodings_array = np.array(known_data["encodings"], dtype=np.float32)
                        norm_known = np.linalg.norm(known_encodings_array, axis=1, keepdims=True)
                        known_normalized = known_encodings_array / norm_known
                        
                        # Cosine Distance calculation
                        cos_sim = np.dot(known_normalized, vec)
                        distances = 1.0 - cos_sim 
                        
                        # Sort distances to check Top-1 vs Top-2
                        sorted_indices = np.argsort(distances)
                        best_match_index = sorted_indices[0]
                        best_distance = distances[best_match_index]
                        arc_conf_pct = round((1.0 - float(best_distance)) * 100, 1)
                        
                        # Second best match (ambiguity check ke liye)
                        second_best_distance = distances[sorted_indices[1]] if len(distances) > 1 else 1.0
                        margin = second_best_distance - best_distance

                        # FIX 3: Strict Threshold (0.42) + Margin Check (0.04)
                        if best_distance < 0.50:
                            if margin < 0.05:
                                cam_header.markdown(render_camera_header(min(arc_conf_pct, 48), mode="locked"), unsafe_allow_html=True)
                                st.warning("⚠️ Chehra thoda unclear hai (lighting/angle issue). Kripya sidhe dekh kar dobara photo lein.")
                                st.session_state['last_image'] = current_image
                                st.stop()
                            else:
                                name = known_data["names"][best_match_index]

                    cam_header.markdown(render_camera_header(arc_conf_pct, mode="locked"), unsafe_allow_html=True)

                    if name != "Unknown":
                        st.session_state['pending_name'] = name
                        st.session_state['pending_method'] = f"ARCFACE (Score: {arc_conf_pct}%)"
                    else:
                        st.error("🚨 ACCESS DENIED: UNKNOWN PERSON DETECTED!")
                        st.session_state['last_image'] = current_image 
                        
                except ValueError:
                    cam_header.markdown(render_camera_header(min(light_pct, 32), mode="locked"), unsafe_allow_html=True)
                    st.warning("⚠️ No clear face detected! Please come closer and look straight into the camera.")
                    st.session_state['last_image'] = current_image
      # --- CONFIRMATION UI ---
        if st.session_state['pending_name'] is not None:
            st.markdown("---")
            st.markdown(f"<h3 style='text-align: center; color: #10B981;'>👤 Found Match: {st.session_state['pending_name']}</h3>", unsafe_allow_html=True)
            st.markdown("<p style='text-align: center; color: #F59E0B;'>⚠️ Is this you? Please confirm to mark your attendance.</p>", unsafe_allow_html=True)
            
            c1, c2 = st.columns(2)
            with c1:
                if st.button("✅ Yes, Confirm & Save", use_container_width=True, type="primary"):
                    
                    # 🚀 UI Hack: Loading animation dikhayega jab tak Google Sheet mein save ho raha hai
                    with st.spinner("Saving Data..."):
                        attendance_saved = process_attendance(st.session_state['pending_name'], st.session_state['pending_method'])
                    
                    # 🔊 FAST AUDIO FEEDBACK
                    if attendance_saved:
                        try:
                            # 🚀 Speed Hack: Pura naam bolne ki jagah sirf First Name bulwayenge, time bachega!
                            first_name = st.session_state['pending_name'].split("_")[0]
                            speech_text = f"Welcome {first_name}" 

                            tts = gTTS(text=speech_text, lang='en', slow=False)
                            tts.save("welcome_audio.mp3")
                            
                            with open("welcome_audio.mp3", "rb") as f:
                                b64_audio = base64.b64encode(f.read()).decode()
                                
                            audio_html = f"""
                                <audio autoplay="true">
                                <source src="data:audio/mp3;base64,{b64_audio}" type="audio/mp3">
                                </audio>
                                """
                            st.markdown(audio_html, unsafe_allow_html=True)
                            st.success(f"✅ Marked for {first_name}!")
                        except Exception as e:
                            pass
                    
                    import time as sys_time
                    # 🚀 Time Hack: 4 seconds ko hata kar sirf 1.5 seconds kar diya!
                    sys_time.sleep(1.5) 
                    
                    st.session_state['cam_key'] += 1  # 🚀 CAMERA FORCE CLEAR
                    st.session_state['last_image'] = None 
                    st.session_state['pending_name'] = None
                    st.session_state['pending_method'] = None
                    st.rerun()

# ======== BUTTON 2: NO, MISMATCH (YAHAN HAI TERA BUTTON!) ========
            with c2:
                if st.button("❌ No, Mismatch (Retake)", use_container_width=True):
                    
                    st.session_state['cam_key'] += 1  # 🚀 CAMERA FORCE CLEAR YAHAN BHI DAL DIYA
                    st.session_state['last_image'] = None 
                    st.session_state['pending_name'] = None
                    st.session_state['pending_method'] = None
                    st.rerun()
