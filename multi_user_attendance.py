import cv2
import os
import numpy as np
import subprocess
import qrcode
import json
import time
from deepface import DeepFace

# ==========================================
# 📂 ENTERPRISE FOLDERS SETUP
# ==========================================
if not os.path.exists('Teacher_QRs'): os.makedirs('Teacher_QRs')
if not os.path.exists('Face_Vault'): os.makedirs('Face_Vault')

DATABASE_FILE = "database.json"
NAMES_FILE = "names_mapping.txt"

# ==========================================
# ☁️ CLOUD SYNC
# ==========================================
def sync_to_cloud():
    print("\n[NETWORK] Pushing changes to Cloud/GitHub...")
    try:
        subprocess.run(["git", "add", DATABASE_FILE, NAMES_FILE, "Teacher_QRs/", "Face_Vault/"], check=True)
        subprocess.run(["git", "commit", "-m", "Auto-Sync: Enterprise Database Updated"], check=True)
        subprocess.run(["git", "push"], check=True)
        print("✅ [SUCCESS] Cloud updated! Streamlit will now reflect changes.")
    except Exception as e:
        print(f"❌ GitHub Push Error: {e}")

def rebuild_names_mapping(names_list):
    """Keeps names_mapping.txt 100% synced with database.json"""
    with open(NAMES_FILE, 'w') as f:
        for idx, n in enumerate(names_list):
            f.write(f"{idx+1},{n}\n")

# ==========================================
# 🗑️ ENTERPRISE DELETE SYSTEM (JSON + VAULT + QR)
# ==========================================
def delete_user():
    if not os.path.exists(DATABASE_FILE):
        print("⚠️ No JSON database found!")
        return
        
    with open(DATABASE_FILE, "r") as f:
        data = json.load(f)
        
    if len(data["names"]) == 0:
        print("⚠️ Database is empty!")
        return

    print("\n--- 📋 REGISTERED STAFF LIST ---")
    for i, name in enumerate(data["names"]):
        print(f"[{i}] {name}")
        
    try:
        del_idx = int(input("\nEnter the [Number] of the person to delete (or -1 to cancel): "))
        if del_idx == -1: return
        
        deleted_name = data["names"][del_idx]
        
        # 1. Remove from JSON Database
        data["names"].pop(del_idx)
        data["encodings"].pop(del_idx)
        with open(DATABASE_FILE, "w") as f:
            json.dump(data, f)
            
        # 2. Rebuild names_mapping.txt
        rebuild_names_mapping(data["names"])
                
        # 3. Destroy Physical Photo from Vault (Check all common extensions)
        for ext in [".jpg", ".jpeg", ".png", ".jfif"]:
            vault_path = f"Face_Vault/{deleted_name}{ext}"
            if os.path.exists(vault_path):
                os.remove(vault_path)
        
        # 4. Destroy QR Code
        qr_path = f"Teacher_QRs/{deleted_name}_QR.png"
        if os.path.exists(qr_path): os.remove(qr_path)
                
        print(f"✅ [SUCCESS] {deleted_name}'s AI Data, Photo, and QR have been permanently destroyed!")
        sync_to_cloud()
        
    except (ValueError, IndexError):
        print("❌ Invalid input! Deletion cancelled.")

# ==========================================
# 📸 SMART CAPTURE ENGINE (RETINAFACE + ARCFACE + VAULT)
# ==========================================
def register_face():
    name = input("\nEnter the Teacher/Staff Name (e.g., Firstname_Lastname): ").strip()
    if not name:
        print("❌ Name cannot be empty!")
        return
    
    # 1. BRAHMASTRA QR GENERATOR
    print(f"[SYSTEM] Generating Backup QR Code for {name}...")
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(name)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    qr_filename = f"Teacher_QRs/{name}_QR.png"
    img.save(qr_filename)
    
    # 2. LOAD EXISTING JSON ENCODINGS
    data = {"encodings": [], "names": []}
    if os.path.exists(DATABASE_FILE):
        with open(DATABASE_FILE, "r") as f:
            data = json.load(f)

    # 3. CAMERA SETUP
    cap = cv2.VideoCapture(0)
    cv2.namedWindow("Bhavan's GVM - AI Registration", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("Bhavan's GVM - AI Registration", 800, 600)
    
    while True: # 🔁 RETAKE LOOP
        start_time = time.time()
        timer_duration = 5 
        clean_captured_frame = None
        display_captured_frame = None
        
        print("📸 Camera opening! Get ready...")
        
        while True:
            ret, frame = cap.read()
            if not ret: break
            
            # ⚡ FIX 1: Save untouched HD frame before resizing or drawing text/boxes
            raw_frame = frame.copy()
            
            # Display frame only for UI preview
            display_frame = cv2.resize(frame, (800, 600))
            cv2.rectangle(display_frame, (250, 100), (550, 450), (255, 255, 0), 2)
            cv2.putText(display_frame, "KEEP FACE INSIDE BOX", (270, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            
            elapsed_time = time.time() - start_time
            remaining_time = int(timer_duration - elapsed_time)
            
            if remaining_time > 0:
                cv2.putText(display_frame, f"Capturing in: {remaining_time}s", (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 165, 255), 3)
                cv2.imshow("Bhavan's GVM - AI Registration", display_frame)
                cv2.waitKey(1)
            else:
                cv2.putText(display_frame, "SCANNING... HOLD STILL!", (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)
                cv2.imshow("Bhavan's GVM - AI Registration", display_frame)
                cv2.waitKey(1)
                clean_captured_frame = raw_frame
                display_captured_frame = display_frame.copy()
                break 
                
        if clean_captured_frame is None:
            print("❌ Camera capture failed!")
            break

        try:
            # ⚡ FIX 2: RetinaFace + 5-Point Alignment on Clean Untouched Frame
            embedding_objs = DeepFace.represent(
                img_path=clean_captured_frame,
                model_name="ArcFace",
                detector_backend="retinaface",
                enforce_detection=True,
                align=True
            )
            
            # ⚡ FIX 3: Pick Largest Face & Apply L2 Normalization
            main_face = max(embedding_objs, key=lambda x: x["facial_area"]["w"] * x["facial_area"]["h"])
            if main_face["facial_area"]["w"] < 60 or main_face["facial_area"]["h"] < 60:
                raise ValueError("Face too far from camera")

            vec = np.array(main_face["embedding"], dtype=np.float32)
            vec = (vec / np.linalg.norm(vec)).tolist()
            
            # Draw confirmation instructions ONLY on display_captured_frame
            cv2.putText(display_captured_frame, "FACE LOCKED!", (250, 490), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
            cv2.putText(display_captured_frame, "Press 'S' to SAVE", (250, 530), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            cv2.putText(display_captured_frame, "Press 'R' to RETAKE", (250, 570), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            cv2.imshow("Bhavan's GVM - AI Registration", display_captured_frame)
            
            print("\n[ACTION REQUIRED] Press 'S' on the camera window to SAVE, or 'R' to RETAKE.")
            
            while True:
                key = cv2.waitKey(0) & 0xFF
                if key == ord('s') or key == ord('S'):
                    # ⚡ FIX 4: Update if name already exists, else append
                    if name in data["names"]:
                        idx = data["names"].index(name)
                        data["encodings"][idx] = vec
                        print(f"\n🔄 Updated existing record for {name}!")
                    else:
                        data["names"].append(name)
                        data["encodings"].append(vec)
                        
                    with open(DATABASE_FILE, "w") as f:
                        json.dump(data, f)
                    
                    # ⚡ Save Clean Physical Photo (without boxes/text) to Vault
                    cv2.imwrite(f"Face_Vault/{name}.jpg", clean_captured_frame)
                    
                    # Sync names_mapping.txt
                    rebuild_names_mapping(data["names"])
                    print(f"\n✅ [SUCCESS] Aligned 512-D ArcFace Blueprint & Clean Photo locked for {name}!")
                    
                    cap.release()
                    cv2.destroyAllWindows()
                    sync_to_cloud()
                    return 
                    
                elif key == ord('r') or key == ord('R'):
                    print("\n🔄 Retaking photo...")
                    break 
                    
        except ValueError:
            cv2.putText(display_captured_frame, "NO CLEAR FACE! Retaking in 2s...", (100, 500), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
            cv2.imshow("Bhavan's GVM - AI Registration", display_captured_frame)
            cv2.waitKey(2000) 

if __name__ == "__main__":
    while True:
        print("\n======================================================")
        print("   BHAVAN'S GVM - AUTO AI REGISTRATION ENGINE         ")
        print("      Engineered by: YATHARTH DESHMUKH                ")
        print("======================================================")
        print("1. Register New Staff (Face + QR)")
        print("2. Delete / Remove Staff Record")
        print("3. Exit System")
        choice = input("Enter choice (1/2/3): ")
        
        if choice == '1': 
            register_face()
        elif choice == '2':
            delete_user()
        elif choice == '3':
            print("System shutting down...")
            break
        else:
            print("❌ Invalid choice!")
