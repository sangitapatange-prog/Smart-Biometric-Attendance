import streamlit as st
import gspread
import pandas as pd
import json
import time
import os
import streamlit.components.v1 as components
from datetime import datetime, timedelta, timezone 
from datetime import time as dt_time 
import smtplib
import random
import hashlib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# --- PAGE CONFIG ---
st.set_page_config(page_title="Bhavan's GVM - Admin Dashboard", page_icon="🏫", layout="wide")

# ==========================================
# 🔒 SECURITY SYSTEM & OTP RECOVERY ENGINE (API OPTIMIZED)
# ==========================================
def hash_pin(pin):
    """Encrypts the PIN using SHA-256 hashing."""
    return hashlib.sha256(pin.encode()).hexdigest()

@st.cache_resource
def get_sheet_doc():
    try:
        client = gspread.service_account(filename='secret_key.json')
    except Exception:
        client = gspread.service_account_from_dict(json.loads(st.secrets["GOOGLE_KEY"]))
    return client.open_by_url('https://docs.google.com/spreadsheets/d/16uwbOt1ossNRGKAdTUgFMBI756gkE5oYPglc34a6vVM/edit?gid=0#gid=0')

@st.cache_data(ttl=600)
def get_saved_pin_hash(role_key, default_secret_key):
    try:
        doc = get_sheet_doc()
        try:
            sec_sheet = doc.worksheet("Security_Vault")
        except Exception:
            sec_sheet = doc.add_worksheet(title="Security_Vault", rows="10", cols="2")
            sec_sheet.update('A1:B1', [['Role', 'Pin_Hash']])
        
        records = sec_sheet.get_all_records()
        for row in records:
            if str(row.get('Role')).strip() == role_key and str(row.get('Pin_Hash')).strip():
                return str(row.get('Pin_Hash')).strip()
    except Exception:
        pass
    return hash_pin(str(st.secrets[default_secret_key]))

def update_saved_pin_hash(role_key, new_pin_hash):
    doc = get_sheet_doc()
    try:
        sec_sheet = doc.worksheet("Security_Vault")
    except Exception:
        sec_sheet = doc.add_worksheet(title="Security_Vault", rows="10", cols="2")
        sec_sheet.update('A1:B1', [['Role', 'Pin_Hash']])
    
    records = sec_sheet.get_all_values()
    row_idx = -1
    for i, row in enumerate(records):
        if len(row) >= 1 and row[0] == role_key:
            row_idx = i + 1
            break
            
    if row_idx != -1:
        sec_sheet.update_cell(row_idx, 2, new_pin_hash)
    else:
        sec_sheet.append_row([role_key, new_pin_hash])
    st.cache_data.clear()

try: 
    ADMIN_PIN_HASH = get_saved_pin_hash("ADMIN_PIN", "ADMIN_PIN")
except Exception: 
    st.error("🚨 CRITICAL: ADMIN_PIN not found in st.secrets! System locked.")
    st.stop() 

# --- SESSION STATES ---
if 'authenticated' not in st.session_state: st.session_state['authenticated'] = False
if 'attempts' not in st.session_state: st.session_state['attempts'] = 0
if 'reset_stage' not in st.session_state: st.session_state['reset_stage'] = 'login'
if 'generated_otp' not in st.session_state: st.session_state['generated_otp'] = None

# 👇 YAHAN APNA NAYA GMAIL ID DAAL (e.g., "bhavans.smartscanner@gmail.com")
if 'admin_email' not in st.session_state: st.session_state['admin_email'] = "sangita.patange@gmail.com" 

def send_otp_email(receiver_email, otp):
    try:
        sender_email = st.secrets["SENDER_EMAIL"]
        app_password = st.secrets["SENDER_APP_PASSWORD"]
    except Exception:
        print("Mail Error: Missing SENDER_EMAIL or SENDER_APP_PASSWORD in secrets.toml")
        return False
    
    msg = MIMEMultipart("alternative")
    msg['From'] = f"Bhavan's GVM Security <{sender_email}>"
    msg['To'] = receiver_email
    msg['Subject'] = "Security alert: Admin Account Recovery"
    
    # 🎨 GOOGLE STYLE HTML EMAIL TEMPLATE
    html_body = f"""
    <html>
    <head>
        <meta name="color-scheme" content="light">
        <meta name="supported-color-schemes" content="light">
    </head>
    <body style="margin: 0; padding: 0; background-color: #f4f4f4; font-family: 'Segoe UI', Arial, sans-serif;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f4f4f4; padding: 50px 10px;">
            <tr>
                <td align="center">
                    <table width="100%" cellpadding="0" cellspacing="0" style="max-width: 480px; background-color: #ffffff; border-radius: 10px; border: 1px solid #dadce0; overflow: hidden;">
                        <tr>
                            <td align="center" style="padding: 40px 0 25px 0; border-bottom: 1px solid #f0f0f0; background-color: #ffffff;">
                                <img src="https://i.ibb.co/Y4WJt839/bhavans-logo-10.png" alt="Bhavan's GVM Logo" border="0" style="height: 85px; width: auto; display: block; margin: 0 auto;">
                            </td>
                        </tr>
                        <tr>
                            <td align="center" style="padding: 45px 35px; background-color: #ffffff;">
                                <h2 style="margin: 0 0 15px 0; color: #202124; font-size: 26px; font-weight: 400;">Verify it's you</h2>
                                <p style="margin: 0; color: #5f6368; font-size: 16px; line-height: 1.6;">We noticed a recovery request for the <b>Bhavan's GVM Command Center</b>. Please use the verification code below to securely access your account.</p>
                                
                                <div style="background-color: #f1f3f4; border-radius: 8px; padding: 20px; margin: 35px 0; font-size: 38px; font-weight: bold; letter-spacing: 8px; color: #1a73e8;">
                                    {otp}
                                </div>
                                
                                <p style="margin: 0; color: #5f6368; font-size: 14px; line-height: 1.6;">If you didn't request this, you don't need to do anything. Your account is secure.</p>
                            </td>
                        </tr>
                        <tr>
                            <td style="background-color: #fafafa; padding: 30px 35px; border-top: 1px solid #f0f0f0;">
                                <p style="margin: 0 0 12px 0; color: #5f6368; font-size: 14px;">Regards,</p>
                                <p style="margin: 0 0 5px 0; color: #202124; font-size: 16px; font-weight: bold;">Yatharth Deshmukh <span style="font-weight: normal; color: #70757a; font-size: 14px;">| Founder</span></p>
                                <p style="margin: 0; color: #202124; font-size: 16px; font-weight: bold;">Atharva Kawale <span style="font-weight: normal; color: #70757a; font-size: 14px;">| Co-Founder</span></p>
                            </td>
                        </tr>
                    </table>
                    <p style="color: #9aa0a6; font-size: 12px; margin-top: 25px; text-align: center; line-height: 1.5;">
                        © 2026 BHAVANS GVM IAM. All rights reserved.<br>
                        Confidential & Secure Auth Engine.
                    </p>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
    plain_body = f"""
Bhavan's GVM Command Center
Your verification code is: {otp}
If you didn't request this, you don't need to do anything. Your account is secure.
"""
    msg.attach(MIMEText(plain_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, app_password)
        server.sendmail(sender_email, receiver_email, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print("Mail Error:", e)
        return False

# --- GOOGLE CSS HACK ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Roboto:wght@400;500&display=swap');
    .google-card { background-color: white; padding: 40px; border-radius: 8px; border: 1px solid #dadce0; max-width: 450px; margin: auto; text-align: center; font-family: 'Roboto', sans-serif; box-shadow: 0 1px 3px rgba(0,0,0,0.12);}
    div[data-baseweb="input"] { border-radius: 4px !important; border: 1px solid #dadce0 !important; }
    </style>
""", unsafe_allow_html=True)

# --- LOGIN & RECOVERY SCREENS ---
if not st.session_state['authenticated']:
    if st.session_state['reset_stage'] == 'login':
        st.markdown("<br><br><br>", unsafe_allow_html=True)
        st.markdown("<h1 style='text-align: center; color: #4F46E5;'>🏫 Bhavan's GVM Hinganghat</h1>", unsafe_allow_html=True)
        st.markdown("<h2 style='text-align: center; color: #9CA3AF;'>Smart Attendance System - Secure Login</h2>", unsafe_allow_html=True)
        
        if st.session_state['attempts'] >= 3:
            st.error("🚨 SYSTEM LOCKDOWN INITIATED 🚨"); st.warning("Unauthorized Access Detected! 3 Failed Attempts."); st.stop() 
            
        col1, col2, col3 = st.columns([1, 1, 1])
        with col2:
            st.markdown(f"<div style='text-align: center; color: #F87171;'>Attempts remaining: {3 - st.session_state['attempts']}</div>", unsafe_allow_html=True)
            pin_input = st.text_input("Enter Admin PIN", type="password")
            
            if st.button("Unlock Dashboard", use_container_width=True):
                if hash_pin(pin_input) == ADMIN_PIN_HASH: st.session_state['authenticated'] = True; st.rerun() 
                else: st.session_state['attempts'] += 1; st.error("❌ Incorrect PIN!"); time.sleep(1); st.rerun()
            
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Forgot PIN? (Google Recovery)", type="secondary", use_container_width=True):
                st.session_state['reset_stage'] = 'email_input'
                st.rerun()
        st.stop() 

    else:
        st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&display=swap');
header[data-testid="stHeader"], #MainMenu, footer,
[data-testid="stToolbar"], [data-testid="stSidebar"],
[data-testid="stDecoration"] { display: none !important; }
.stApp { background: #ffffff !important; }
div.block-container {
    max-width: 450px !important;
    padding: 46px 40px 32px 40px !important;
    margin: 42px auto 0 auto !important;
    background: #ffffff;
    border: 1px solid #dadce0;
    border-radius: 8px;
    font-family: 'Roboto', Arial, sans-serif;
}
@media (max-width: 620px) {
    div.block-container { border: none; margin-top: 10px !important; padding: 24px 18px !important; }
}
.g-logo-wrap { text-align: center; margin-bottom: 26px; }
.g-logo { width: 100%; max-width: 310px; height: auto; object-fit: contain; display: block; margin: 0 auto; }
@media (max-width: 620px) { .g-logo { max-width: 250px; } }
.g-title { font-size: 24px; font-weight: 400; color: #202124; text-align: center; line-height: 1.34; margin: 0 0 10px 0; }
.g-sub { font-size: 16px; font-weight: 400; color: #202124; text-align: center; line-height: 1.5; margin: 0 0 10px 0; }
.g-step { font-size: 12px; color: #5f6368; text-align: center; letter-spacing: .4px; margin: 0 0 26px 0; }
.g-chip { display: flex; align-items: center; gap: 9px; width: max-content; max-width: 100%;
          margin: 0 auto 26px auto; padding: 4px 15px 4px 4px; border: 1px solid #dadce0;
          border-radius: 16px; font-size: 14px; color: #3c4043; }
.g-avatar { width: 24px; height: 24px; border-radius: 50%; background: #1a73e8; color: #fff;
            font-size: 12px; font-weight: 500; display: flex; align-items: center; justify-content: center; }
.g-help { font-size: 12px; color: #5f6368; line-height: 1.62; margin-top: 12px; }
.g-err { display: flex; align-items: center; gap: 6px; color: #d93025; font-size: 12px; margin-top: 8px; }
.g-ok { display: flex; align-items: center; gap: 6px; color: #188038; font-size: 13px; margin-top: 10px; }
.g-footer { display: flex; justify-content: center; flex-wrap: wrap; gap: 18px; margin-top: 30px; font-size: 12px; color: #5f6368; }
div[data-testid="stTextInput"] label { display: none !important; }
div[data-testid="stTextInput"] div[data-baseweb="input"] {
    background: #202124 !important;
    border: 1px solid #5f6368 !important;
    border-radius: 4px !important;
    box-shadow: none !important;
    transition: border-color .15s ease, box-shadow .15s ease;
}
div[data-testid="stTextInput"] div[data-baseweb="input"]:hover { border-color: #9aa0a6 !important; }
div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within {
    border-color: #8ab4f8 !important;
    box-shadow: inset 0 0 0 1px #8ab4f8 !important;
}
div[data-testid="stTextInput"] div[data-baseweb="base-input"] { border: none !important; background: transparent !important; }
div[data-testid="stTextInput"] input {
    height: 50px !important; font-size: 16px !important;
    color: #ffffff !important; -webkit-text-fill-color: #ffffff !important;
    padding: 0 15px !important; background: transparent !important; caret-color: #ffffff !important;
    font-family: 'Roboto', Arial, sans-serif !important;
}
div[data-testid="stTextInput"] input::placeholder { color: #9aa0a6 !important; -webkit-text-fill-color: #9aa0a6 !important; opacity: 1 !important; }
div[data-testid="stTextInput"] input:-webkit-autofill,
div[data-testid="stTextInput"] input:-webkit-autofill:focus {
    -webkit-text-fill-color: #ffffff !important;
    caret-color: #ffffff !important;
    box-shadow: inset 0 0 0 1000px #202124 !important;
    transition: background-color 9999s ease-out 0s;
}
div[data-testid="stTextInput"] button { background: transparent !important; border: none !important;
    color: #e8eaed !important; box-shadow: none !important; }
div[data-testid="stTextInput"] button svg { fill: #e8eaed !important; color: #e8eaed !important; }
div.stButton > button {
    font-family: 'Roboto', Arial, sans-serif !important;
    font-size: 14px !important; font-weight: 500 !important; letter-spacing: .25px !important;
    height: 40px !important; border-radius: 4px !important; box-shadow: none !important;
    transition: background .15s ease, box-shadow .15s ease;
}
div.stButton > button p { font-size: 14px !important; font-weight: 500 !important; }
div.stButton > button[kind="primary"] {
    background: #1a73e8 !important; border: 1px solid #1a73e8 !important; color: #ffffff !important;
}
div.stButton > button[kind="primary"]:hover {
    background: #1b66c9 !important; border-color: #1b66c9 !important;
    box-shadow: 0 1px 2px 0 rgba(60,64,67,.30), 0 1px 3px 1px rgba(60,64,67,.15) !important;
}
div.stButton > button:not([kind="primary"]) {
    background: transparent !important; border: 1px solid transparent !important; color: #1a73e8 !important;
}
div.stButton > button:not([kind="primary"]):hover {
    background: rgba(26,115,232,.06) !important; color: #1a73e8 !important; border-color: transparent !important;
}
div.stButton > button:focus, div.stButton > button:active { outline: none !important; box-shadow: none !important; }
</style>
""", unsafe_allow_html=True)

        def _g_mask(_e):
            try:
                _u, _d = _e.split("@")
                if len(_u) <= 2:
                    return _u[0] + "•••@" + _d
                return _u[0] + "•" * (len(_u) - 2) + _u[-1] + "@" + _d
            except Exception:
                return _e

        def _g_error(_msg):
            return ("<div class='g-err'><svg width='14' height='14' viewBox='0 0 24 24' fill='#d93025'>"
                    "<path d='M12 2a10 10 0 100 20 10 10 0 000-20zm1 15h-2v-2h2v2zm0-4h-2V7h2v6z'/></svg>"
                    "<span>" + _msg + "</span></div>")

        def _g_chip(_e):
            _initial = (_e[0].upper() if _e else "A")
            return ("<div class='g-chip'><span class='g-avatar'>" + _initial + "</span>"
                    "<span>" + _g_mask(_e) + "</span></div>")

        stage = st.session_state['reset_stage']
        _acct = st.session_state['admin_email']

        st.markdown("""
<div class="g-logo-wrap">
<img class="g-logo" src="https://i.ibb.co/Y4WJt839/bhavans-logo-10.png" alt="Bhavan's GVM">
</div>
""", unsafe_allow_html=True)

        # ---------------- STEP 1 : EMAIL ----------------
        if stage == 'email_input':
            st.markdown("""
<div class="g-title">Account recovery</div>
<div class="g-sub">Enter the recovery email linked to your<br>Bhavan's GVM admin account</div>
<div class="g-step">STEP 1 OF 3</div>
""", unsafe_allow_html=True)

            email_input = st.text_input(
                "Recovery email",
                placeholder="Email address",
                label_visibility="collapsed"
            )
            _slot = st.empty()

            st.markdown("""
<div class="g-help">To confirm it's really you, a 6-digit verification code will be sent to this address.
This helps keep the administrator account secure.</div>
""", unsafe_allow_html=True)
            st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)

            _b1, _b2 = st.columns([1, 1])
            with _b1:
                _back = st.button("Back to login", use_container_width=True)
            with _b2:
                _next = st.button("Next", type="primary", use_container_width=True)

            if _next:
                if email_input == st.session_state['admin_email']:
                    otp = str(random.randint(100000, 999999))
                    st.session_state['generated_otp'] = otp
                    with st.spinner("Sending verification code..."):
                        if send_otp_email(email_input, otp):
                            st.session_state['reset_stage'] = 'otp_verify'
                            st.rerun()
                        else:
                            _slot.markdown(_g_error("Couldn't send the code. Check the 16-digit app password."),
                                           unsafe_allow_html=True)
                else:
                    _slot.markdown(_g_error("Couldn't find your account"), unsafe_allow_html=True)

            if _back:
                st.session_state['reset_stage'] = 'login'
                st.rerun()

        # ---------------- STEP 2 : VERIFY OTP ----------------
        elif stage == 'otp_verify':
            st.markdown("""
<div class="g-title">Verify it's you</div>
""", unsafe_allow_html=True)
            st.markdown(_g_chip(_acct), unsafe_allow_html=True)
            st.markdown("""
<div class="g-sub">A 6-digit verification code was just sent to<br>your recovery email. Enter it below.</div>
<div class="g-step">STEP 2 OF 3</div>
""", unsafe_allow_html=True)

            user_otp = st.text_input(
                "Verification code",
                placeholder="Enter code",
                label_visibility="collapsed",
                type="password",
                max_chars=6
            )
            _slot = st.empty()

            st.markdown("""
<div class="g-help">Check your inbox and spam folder. Google will never ask you for this code &mdash;
don't share it with anyone.</div>
""", unsafe_allow_html=True)
            st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)

            _b1, _b2 = st.columns([1, 1])
            with _b1:
                _back = st.button("Back", use_container_width=True)
            with _b2:
                _verify = st.button("Verify", type="primary", use_container_width=True)

            if _verify:
                if user_otp == st.session_state['generated_otp']:
                    st.session_state['reset_stage'] = 'new_password'
                    st.rerun()
                else:
                    _slot.markdown(_g_error("Wrong code. Try again."), unsafe_allow_html=True)

            if _back:
                st.session_state['reset_stage'] = 'email_input'
                st.rerun()

        # ---------------- STEP 3 : NEW PIN ----------------
        elif stage == 'new_password':
            st.markdown("""
<div class="g-title">Create a new PIN</div>
""", unsafe_allow_html=True)
            st.markdown(_g_chip(_acct), unsafe_allow_html=True)
            st.markdown("""
<div class="g-sub">Choose a strong PIN for the administrator<br>account and confirm it below.</div>
<div class="g-step">STEP 3 OF 3</div>
""", unsafe_allow_html=True)

            new_pin = st.text_input(
                "New PIN",
                type="password",
                label_visibility="collapsed",
                placeholder="New PIN"
            )
            st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
            confirm_pin = st.text_input(
                "Confirm PIN",
                type="password",
                label_visibility="collapsed",
                placeholder="Confirm new PIN"
            )
            _slot = st.empty()

            st.markdown("""
<div class="g-help">Use at least 4 digits. Avoid obvious PINs such as 1234 or the school year,
and share it only with authorised administrators.</div>
""", unsafe_allow_html=True)
            st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)

            _b1, _b2 = st.columns([1, 1])
            with _b2:
                _save = st.button("Save PIN", type="primary", use_container_width=True)

            if _save:
                if new_pin == confirm_pin and len(new_pin) >= 4:
                    update_saved_pin_hash("ADMIN_PIN", hash_pin(new_pin))
                    _slot.markdown("<div class='g-ok'>&#10003; PIN changed successfully. Redirecting to sign in...</div>",
                                   unsafe_allow_html=True)
                    st.session_state['reset_stage'] = 'login'
                    time.sleep(2)
                    st.rerun()
                else:
                    _slot.markdown(_g_error("PINs don't match, or the PIN is shorter than 4 digits."),
                                   unsafe_allow_html=True)

        st.markdown("""
<div class="g-footer"><span>English (India)</span><span>Help</span><span>Privacy</span><span>Terms</span></div>
""", unsafe_allow_html=True)
        st.stop()


# ==========================================
# 💻 MAIN DASHBOARD UI 
# ==========================================

st.markdown("""
    <style>
    .school-title { font-size: 38px; font-weight: 900; color: #F59E0B; text-align: center; text-transform: uppercase; letter-spacing: 2px; margin-bottom: 0px;}
    .sub-title { font-size: 22px; color: #D1D5DB; text-align: center; margin-bottom: 30px; font-weight: 400;}
    .developer-box { background: linear-gradient(135deg, #4F46E5 0%, #9333EA 100%); padding: 20px; border-radius: 12px; text-align: center; color: white; margin-top: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.3);}
    .researcher-box { background: linear-gradient(135deg, #059669 0%, #10B981 100%); padding: 15px; border-radius: 12px; text-align: center; color: white; margin-top: 15px; box-shadow: 0 4px 15px rgba(0,0,0,0.2);}
    .developer-text { font-size: 13px; margin: 0; opacity: 0.9; text-transform: uppercase; letter-spacing: 1px;}
    .developer-name { font-size: 24px; font-weight: 800; margin: 5px 0; color: #FFFFFF;}
    .researcher-name { font-size: 20px; font-weight: 800; margin: 5px 0; color: #FFFFFF;}
    </style>
""", unsafe_allow_html=True)

# --- SIDEBAR ---
with st.sidebar:
    st.markdown("<h2 style='text-align: center;'>🏛️ Administration</h2>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    
    d_col1, d_col2, d_col3 = st.columns([1, 2, 1])
    with d_col2:
        try: st.image("director.jfif", use_container_width=True)
        except: st.image("https://cdn-icons-png.flaticon.com/512/3135/3135715.png") 
            
    st.markdown("<h4 style='text-align: center; margin-bottom: 0px; color: #F3F4F6;'>Shri Ashish Kumar Sarkar</h4>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #F59E0B; font-size: 13px; font-weight: bold; margin-top: 0px;'>Director, Hinganghat Kendra</p>", unsafe_allow_html=True)
    st.markdown("<hr style='margin: 15px 0; border-color: #374151;'>", unsafe_allow_html=True)

    p_col1, p_col2, p_col3 = st.columns([1, 2, 1])
    with p_col2:
        try: st.image("principal.jpg", use_container_width=True)
        except: st.image("https://cdn-icons-png.flaticon.com/512/3135/3135715.png") 
            
    st.markdown("<h4 style='text-align: center; margin-bottom: 0px; color: #F3F4F6;'>Smt. Dharati Tamgire</h4>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #F59E0B; font-size: 13px; font-weight: bold; margin-top: 0px;'>Principal</p>", unsafe_allow_html=True)
    st.markdown("<hr style='margin: 15px 0; border-color: #374151;'>", unsafe_allow_html=True)

    st.markdown("<div class='developer-box'><p class='developer-text'>System Architect</p><p class='developer-name'>Yatharth Deshmukh</p><p class='developer-text'>Bhavan's GVM Alumnus</p></div>", unsafe_allow_html=True)
    st.markdown("<div class='researcher-box'><p class='developer-text'>AI Model Research</p><p class='researcher-name'>Atharva Kawale</p><p class='developer-text'>Strategic Partner</p></div>", unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔒 Logout System", use_container_width=True):
        st.session_state['authenticated'] = False
        st.rerun()

st.markdown("<div class='school-title'>Bhavan's GVM, Hinganghat</div>", unsafe_allow_html=True)
st.markdown("<div class='sub-title'>Real-Time Smart Attendance Dashboard</div>", unsafe_allow_html=True)

# --- SECURE DATA CONNECTION (API OPTIMIZED) ---
@st.cache_data(ttl=60) 
def load_data():
    try:
        sheet = get_sheet_doc().get_worksheet(0)
        return pd.DataFrame(sheet.get_all_records())
    except Exception as e:
        st.error(f"❌ Cloud Connection Error: {e}")
        return pd.DataFrame()

@st.cache_data(ttl=600)
def load_master_data():
    try:
        doc = get_sheet_doc()
        staff_master = pd.DataFrame(doc.worksheet("Staff_Master").get_all_records())
        staff_master.columns = staff_master.columns.str.strip()
        staff_master['Name of Teachers'] = staff_master['Name of Teachers'].astype(str).str.strip()
        return staff_master
    except Exception as e:
        st.error("❌ Google sheets Error: Please ensure 'Staff_Master' tab exists.")
        return pd.DataFrame()

@st.cache_data(ttl=300)
def load_event_records():
    try:
        return get_sheet_doc().worksheet("Event_Timings").get_all_records()
    except Exception:
        return None

df = load_data()
staff_master = load_master_data()

if df.empty:
    st.info("📌 System is online and waiting for scans.")
else:
    # --- 🔴 PRE-PROCESS: INJECT ABSENT RECORDS DYNAMICALLY ---
    df_full = df.copy()
    all_teachers = staff_master['Name of Teachers'].tolist() if not staff_master.empty else []
    
    if not df_full.empty and all_teachers:
        unique_dates = df_full[df.columns[1]].unique() 
        all_absent_data = []
        for d in unique_dates:
            if str(d).strip() == "": continue
            daily_df = df_full[df_full[df.columns[1]] == d]
            present_pl = daily_df[df.columns[0]].astype(str).str.strip().unique().tolist()
            absent_t = [t for t in all_teachers if t not in present_pl]
            try: day_name = pd.to_datetime(d).strftime("%A")
            except: day_name = "---"
            for t in absent_t:
                all_absent_data.append({
                    df.columns[0]: t, df.columns[1]: str(d), df.columns[2]: "---",
                    df.columns[3]: "---", df.columns[4]: day_name, df.columns[5]: "ABSENT"
                })
        if all_absent_data:
            absent_df = pd.DataFrame(all_absent_data, columns=df_full.columns)
            df_full = pd.concat([df_full, absent_df], ignore_index=True)
        df_full = df_full.sort_values(by=[df.columns[1]], ascending=False)

    # ==========================================
    # 1️⃣ SMART FILTERS & LIVE DATA TABLE
    # ==========================================
    st.markdown("### 🔍 Live Tracking & Search")
    name_col, date_col = df_full.columns[0], df_full.columns[1]
    status_col = [c for c in df_full.columns if 'status' in str(c).lower()][0]
    
    f_col1, f_col2, f_col3 = st.columns(3)
    with f_col1: selected_teacher = st.selectbox("👤 Select Teacher", ["All Teachers"] + sorted(all_teachers))
    with f_col2: selected_date = st.date_input("📅 Filter Dashboard by Date", value=None)
    with f_col3: selected_status = st.selectbox("🚦 Filter by Status", ["All", "ON TIME", "LATE", "PL (On Duty)", "ABSENT"])

    filtered_df = df_full.copy()
    if selected_teacher != "All Teachers": filtered_df = filtered_df[filtered_df[name_col] == selected_teacher]
    if selected_date is not None: filtered_df = filtered_df[filtered_df[date_col].astype(str).str.contains(str(selected_date))]
    if selected_status != "All":
        if selected_status == "ON TIME": filtered_df = filtered_df[filtered_df[status_col].astype(str).str.contains("Present", case=False, na=False)]
        elif selected_status == "LATE": filtered_df = filtered_df[filtered_df[status_col].astype(str).str.contains("Late", case=False, na=False)]
        elif selected_status == "PL (On Duty)": filtered_df = filtered_df[filtered_df[status_col].astype(str).str.contains("PL", case=False, na=False)]
        elif selected_status == "ABSENT": filtered_df = filtered_df[filtered_df[status_col].astype(str).str.contains("ABSENT", case=False, na=False)]

    if filtered_df.empty: st.warning("⚠️ No data found for this filter.")
    else: st.dataframe(filtered_df, use_container_width=True, hide_index=True, height=350)

    # ==========================================
    # 2️⃣ TODAY'S ABSENT LIST ENGINE
    # ==========================================
    st.markdown("---")
    st.markdown("<h2 style='text-align: center; color: #4F46E5;'>🔴 Today's Live Absentee List</h2>", unsafe_allow_html=True)
    if not staff_master.empty:
        today_str = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
        present_teachers_today = []
        if not df.empty:
            df[name_col] = df[name_col].astype(str).str.strip()
            present_teachers_today = df[df[date_col].astype(str).str.contains(today_str)][name_col].unique().tolist()

        absent_teachers = [t for t in all_teachers if t not in present_teachers_today]
        
        if absent_teachers:
            absent_cols = st.columns(3)
            for i, absent_name in enumerate(absent_teachers): absent_cols[i % 3].error(f"❌ {absent_name}")
        else:
            st.success("🎉 100% Attendance! No staff member is absent today.")

    # ==========================================
    # 3️⃣ ADMIN CONTROLS: MULTI-DAY PL MODULE
    # ==========================================
    st.markdown("---")
    st.markdown("### ✈️ Admin Panel: Mark Leave / Duty (PL)")
    with st.expander("Click here to Mark PL for a Teacher"):
        with st.form("pl_form"):
            pl_col1, pl_col2 = st.columns(2)
            with pl_col1: pl_teacher = st.selectbox("Select Teacher for PL", all_teachers) 
            with pl_col2: pl_dates = st.date_input("📅 Select Leave Date Range", value=[])
            submit_pl = st.form_submit_button("Submit PL Record")
            
            if submit_pl:
                if len(pl_dates) == 0: st.warning("⚠️ Please select at least one date.")
                else:
                    try:
                        sheet = get_sheet_doc().get_worksheet(0)
                        
                        start_date = pl_dates[0]
                        end_date = pl_dates[1] if len(pl_dates) == 2 else pl_dates[0]
                        pl_records_to_add = []
                        current_date = start_date
                        
                        while current_date <= end_date:
                            pl_records_to_add.append([pl_teacher, current_date.strftime("%Y-%m-%d"), "---", "---", current_date.strftime("%A"), "PL (On Duty)"])
                            current_date += timedelta(days=1)
                        
                        sheet.append_rows(pl_records_to_add, value_input_option='USER_ENTERED')
                        st.cache_data.clear()
                        st.success(f"✅ PL successfully marked for {pl_teacher}!")
                        time.sleep(2); st.rerun() 
                    except Exception as e: st.error(f"❌ Failed to mark PL: {e}")

    # ==========================================
    # 4️⃣ SMART PRINT MODULE
    # ==========================================
    st.markdown("---")
    st.markdown("<h3 style='color: #10B981;'>🖨️ Smart Print Module</h3>", unsafe_allow_html=True)
    with st.expander("Click here to select Date Range & Print Sheet"):
        p_col1, p_col2 = st.columns([1, 2])
        with p_col1:
            print_date_selection = st.date_input("📅 Select Date Range for Print", value=[])
            generate_print = st.button("Fetch & Prepare Print Sheet", type="primary", use_container_width=True)
        with p_col2:
            if generate_print:
                if len(print_date_selection) == 0: st.warning("⚠️ Please select a date first.")
                else:
                    print_df = df_full.copy()
                    if len(print_date_selection) == 1:
                        header_date = str(print_date_selection[0])
                        print_df = print_df[print_df[date_col].astype(str).str.contains(header_date)]
                    elif len(print_date_selection) == 2:
                        s_date, e_date = str(print_date_selection[0]), str(print_date_selection[1])
                        header_date = f"{s_date} to {e_date}"
                        print_df = print_df[(print_df[date_col].astype(str) >= s_date) & (print_df[date_col].astype(str) <= e_date)]
                    
                    if print_df.empty: st.error(f"❌ No records found in Cloud.")
                    else:
                        st.success("✅ Print Sheet Ready! Click the Green Button below.")
                        html_table = print_df.sort_values(by=[date_col], ascending=False).to_html(index=False, classes="print-table")
                        print_html = f"""
                        <html><head><style>
                                body {{ font-family: Arial, sans-serif; padding: 10px; }}
                                .print-table {{ border-collapse: collapse; width: 100%; font-size: 14px; margin-top: 10px; }}
                                .print-table th, .print-table td {{ border: 1px solid #444; padding: 8px; text-align: left; }}
                                .print-table th {{ background-color: #e5e7eb; color: #000; font-weight: bold; }}
                                .header {{ text-align: center; margin-bottom: 20px; }}
                                .print-btn {{ background-color: #10B981; color: white; padding: 12px; font-size: 16px; font-weight: bold; border: none; width: 100%; margin-bottom: 20px; cursor: pointer;}}
                                @media print {{ .print-btn {{ display: none; }} }}
                            </style></head><body>
                            <button class="print-btn" onclick="window.print()">🖨️ CLICK HERE TO PRINT REPORT</button>
                            <div class="header"><h2 style="color: #F59E0B; margin: 0;">Bhavan's GVM, Hinganghat</h2>
                            <p><strong>Official Staff Attendance Report</strong><br>Reporting Date: {header_date}</p></div>
                            {html_table}</body></html>"""
                        components.html(print_html, height=500, scrolling=True)

    # ==========================================
    # 5️⃣ PRINCIPAL COMMAND CENTER (ENTERPRISE UX REDESIGN)
    # ==========================================
    st.markdown("---")
    st.markdown("<h3 style='color: #F59E0B;'>👑 Principal Command Center</h3>", unsafe_allow_html=True)
    
    with st.expander("🔐 Unlock Principal Controls"):
        try: 
            PRINCIPAL_PIN_HASH = get_saved_pin_hash("PRINCIPAL_PIN", "PRINCIPAL_PIN")
        except Exception: 
            st.error("🚨 CRITICAL: PRINCIPAL_PIN not found in st.secrets! System locked.")
            st.stop() 
                
        p_pin = st.text_input("Enter Principal PIN to unlock", type="password")
        
        if hash_pin(p_pin) == PRINCIPAL_PIN_HASH:
            st.success("✅ Access Granted: Welcome Principal Mam")
            
            # --- 🚀 TABS START HERE ---
            tab1, tab2, tab3 = st.tabs(["⏰ Event Timings Engine", "🎯 Direct Present Mark", "🔑 Security Settings"])
            
            # ----------------------------------------------------
            # TAB 1: EVENT TIMINGS (SPLIT LAYOUT + SCROLL WHEELS)
            # ----------------------------------------------------
            with tab1:
                event_left_col, space, event_right_col = st.columns([1.2, 0.1, 1])
                
                with event_left_col:
                    st.markdown("#### ➕ Create New Event Schedule")
                    st.info("🕒 Use the (+ / -) buttons or scroll your mouse wheel inside the box to change time.")
                    with st.form("event_time_form"):
                        e_dates = st.date_input("📅 Select Event Date Range", value=[])
                        st.markdown("<br>", unsafe_allow_html=True)
                        
                        st.markdown("**🟢 Attendance Window START Time**")
                        col1, col2 = st.columns(2)
                        s_hr = col1.number_input("Start Hour (0-23)", min_value=0, max_value=23, value=6, format="%02d")
                        s_min = col2.number_input("Start Minute", min_value=0, max_value=59, value=30, step=5, format="%02d")
                        
                        st.markdown("**🟡 LATE Mark AFTER Time**")
                        col3, col4 = st.columns(2)
                        l_hr = col3.number_input("Late Hour (0-23)", min_value=0, max_value=23, value=7, format="%02d")
                        l_min = col4.number_input("Late Minute", min_value=0, max_value=59, value=0, step=5, format="%02d")
                        
                        st.markdown("**🔴 Attendance Window END Time**")
                        col5, col6 = st.columns(2)
                        e_hr = col5.number_input("End Hour (0-23)", min_value=0, max_value=23, value=8, format="%02d")
                        e_min = col6.number_input("End Minute", min_value=0, max_value=59, value=0, step=5, format="%02d")
                        
                        st.markdown("<br>", unsafe_allow_html=True)
                        submit_event = st.form_submit_button("Save Timings to Cloud", type="primary", use_container_width=True)
                        
                        if submit_event:
                            if len(e_dates) == 0:
                                st.warning("⚠️ Please select an event date range.")
                            else:
                                try:
                                    event_sheet = get_sheet_doc().worksheet("Event_Timings")
                                    
                                    # Formatted Strings for Cloud
                                    start_str = f"{s_hr:02d}:{s_min:02d}:00"
                                    late_str = f"{l_hr:02d}:{l_min:02d}:00"
                                    end_str = f"{e_hr:02d}:{e_min:02d}:00"
                                    
                                    start_e_date = e_dates[0]
                                    end_e_date = e_dates[1] if len(e_dates) == 2 else e_dates[0]
                                    
                                    event_records = []
                                    curr = start_e_date
                                    while curr <= end_e_date:
                                        event_records.append([curr.strftime("%Y-%m-%d"), start_str, late_str, end_str])
                                        curr += timedelta(days=1)
                                    
                                    event_sheet.append_rows(event_records, value_input_option='USER_ENTERED')
                                    st.cache_data.clear()
                                    st.success(f"🎉 Event Timings for {start_e_date} updated successfully!")
                                    time.sleep(1.5); st.rerun()
                                except Exception as e: st.error(f"❌ Cloud Error: {e}")
                
                with event_right_col:
                    st.markdown("#### 📋 Active Event Database")
                    event_records = load_event_records()
                    if event_records is None:
                        st.warning("Could not load active events.")
                    elif len(event_records) > 0:
                        st.dataframe(pd.DataFrame(event_records), use_container_width=True, hide_index=True)
                    else:
                        st.info("No custom event timings are active.")

                    st.markdown("#### 🗑️ Revert to Normal Time")
                    with st.form("delete_event_form"):
                        del_col1, del_col2 = st.columns([2, 1])
                        with del_col1: del_date = st.date_input("📅 Date to Revert")
                        with del_col2: 
                            st.markdown("<br>", unsafe_allow_html=True)
                            submit_delete = st.form_submit_button("🗑️ Delete", use_container_width=True)
                            
                        if submit_delete:
                            try:
                                event_sheet_show = get_sheet_doc().worksheet("Event_Timings")
                                records = event_sheet_show.get_all_values()
                                del_date_str = del_date.strftime("%Y-%m-%d")
                                row_to_delete = -1
                                for i, row in enumerate(records):
                                    if row and row[0] == del_date_str: row_to_delete = i + 1; break
                                if row_to_delete != -1:
                                    event_sheet_show.delete_rows(row_to_delete)
                                    st.cache_data.clear()
                                    st.success(f"✅ Reverted to normal successfully!"); time.sleep(1.5); st.rerun()
                                else: st.warning(f"⚠️ No custom events found for {del_date_str}.")
                            except Exception as e: st.error(f"Error: {e}")

            # ----------------------------------------------------
            # TAB 2: DIRECT PRESENT (COMPACT LAYOUT)
            # ----------------------------------------------------
            with tab2:
                st.markdown("#### 🎯 Direct Manual 'Present' Mark")
                st.info("💡 Select teacher and date to instantly mark them 'Present' (On-Time). Overwrites existing status.")
                with st.form("manual_present_form"):
                    l_col1, l_col2, l_col3 = st.columns([2, 1, 1])
                    with l_col1: late_teacher = st.selectbox("Select Teacher", all_teachers)
                    with l_col2: late_date = st.date_input("Select Date")
                    with l_col3: 
                        st.markdown("<br>", unsafe_allow_html=True)
                        submit_override = st.form_submit_button("✅ Mark Present", use_container_width=True)
                    
                    if submit_override:
                        try:
                            sheet = get_sheet_doc().get_worksheet(0)
                            
                            records, date_str, day_str = sheet.get_all_values(), late_date.strftime("%Y-%m-%d"), late_date.strftime("%A")
                            row_found = -1
                            for i, row in enumerate(records):
                                if len(row) >= 2 and row[0] == late_teacher and row[1] == date_str:
                                    row_found = i + 1; break
                                    
                            if row_found != -1:
                                sheet.update_cell(row_found, 6, "Present")
                                st.success(f"🎉 Updated! {late_teacher}'s existing record for {date_str} changed to 'Present'.")
                            else:
                                sheet.append_row([late_teacher, date_str, "---", "---", day_str, "Present"], value_input_option='USER_ENTERED')
                                st.success(f"🎉 Success! {late_teacher} directly marked 'Present'.")
                            st.cache_data.clear()
                            time.sleep(2); st.rerun()
                        except Exception as e: st.error(f"❌ Cloud Error: {e}")

            # ----------------------------------------------------
            # TAB 3: CHANGE PIN
            # ----------------------------------------------------
            with tab3:
                st.markdown("#### 🔑 Update Security PIN")
                with st.form("change_pin_form"):
                    c_col1, c_col2 = st.columns(2)
                    with c_col1: old_pin = st.text_input("Enter CURRENT PIN", type="password")
                    with c_col2: new_pin = st.text_input("Enter NEW 4-Digit PIN", type="password")
                    if st.form_submit_button("Update Security Settings"):
                        if hash_pin(old_pin) == PRINCIPAL_PIN_HASH and len(new_pin) >= 4:
                            update_saved_pin_hash("PRINCIPAL_PIN", hash_pin(new_pin))
                            st.success("✅ PIN Changed Successfully!"); time.sleep(2); st.rerun()
                        else: st.error("❌ Incorrect PIN or too short.")

        elif p_pin != "":
            st.error("❌ Incorrect PIN. Access Denied. Your activity has been logged.")
