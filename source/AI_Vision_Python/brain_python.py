import cv2
from ultralytics import YOLO
import serial
import time

# ================= CONFIGURATION =================
# YAHAN APNA ACTUAL COM PORT LIKHO (Device Manager se dekh kar)
COM_PORT = 'COM3' 
BAUD_RATE = 115200
CAMERA_INDEX = 1  # 0 laptop ke apne camera ke liye, 1 external USB camera ke liye

# Set True to test camera WITHOUT needing ESP32 connected
TEST_MODE = False  

# --- AI Model Config ---
MODEL_NAME = 'yolov8n.pt' 
CONFIDENCE_THRESHOLD = 0.35  # Standard Human (Person) Detection

# --- ROI (Region of Interest) / Crop Settings ---
# Area ab poora frame cover karega (0% crop taake table aur chairs cut na hon)
IGNORE_TOP_PCT = 0      # Top se % ignore
IGNORE_BOTTOM_PCT = 0   # Bottom se % ignore
IGNORE_LEFT_PCT = 0     # Left se % ignore
IGNORE_RIGHT_PCT = 0    # Right se % ignore

# --- Zone Configuration ---
TEACHER_Y_LIMIT_PCT = 50 # Sirf top 50% area (Table area) ko teacher zone consider karega. 
# Agar koi center column mein neeche (door ke paas) hoga, toh fan on nahi hoga.

# --- Stability Timers (Debouncing) ---
FAN_ON_DELAY = 3.0     # 3 second baad fan ON hoga agar banda stable hai
FAN_OFF_DELAY = 3.0    # 2 second delay before turning OFF (prevents flickering)
LIGHTS_OFF_DELAY = 5.0 # Lights OFF: jab tak object completely camera se bahar (exit) na ho jaye, tab tak ON rahega

# ================= HYSTERESIS / DEBOUNCING LOGIC =================
class RelayController:
    """ 
    Mathematical Hysteresis Filter:
    Flickering ko roknay k liye ON delay aur OFF delay ko manage karta hai.
    """
    def __init__(self, name, on_delay, off_delay):
        self.name = name
        self.on_delay = on_delay
        self.off_delay = off_delay
        self.first_seen = 0.0
        self.last_seen = 0.0
        self.is_on = False

    def update(self, is_present, current_time):
        action = None
        if is_present:
            self.last_seen = current_time
            if self.first_seen == 0.0:
                self.first_seen = current_time
        else:
            # Flicker filter: Allow ~1.5 sec of missing detection without resetting ON timer
            if current_time - self.last_seen > 1.5:
                self.first_seen = 0.0

        # Turn ON condition (Stable presence)
        if not self.is_on and self.first_seen != 0.0 and (current_time - self.first_seen >= self.on_delay):
            self.is_on = True
            action = "ON"
            
        # Turn OFF condition (Stable absence)
        if self.is_on and (current_time - self.last_seen >= self.off_delay):
            self.is_on = False
            self.first_seen = 0.0
            action = "OFF"
            
        return action

class LightController:
    """ Lights k liye instantly ON aur slightly delayed OFF logic """
    def __init__(self, off_delay):
        self.off_delay = off_delay
        self.last_seen = 0.0
        self.is_on = False

    def update(self, anyone_present, current_time):
        if anyone_present:
            self.last_seen = current_time
            if not self.is_on:
                self.is_on = True
                return "ON"
        else:
            if self.is_on and (current_time - self.last_seen >= self.off_delay):
                self.is_on = False
                return "OFF"
        return None

# ================= INITIALIZATION =================
print("=" * 50)
print("  Smart Classroom AI Vision System (Stable Mode)")
print("=" * 50)

esp32 = None
if not TEST_MODE:
    try:
        esp32 = serial.Serial(COM_PORT, BAUD_RATE, timeout=1)
        time.sleep(2)
        print(f"[OK] Connected to ESP32 on {COM_PORT}")
    except Exception as e:
        print(f"[ERROR] Serial port {COM_PORT} connect nahi ho raha.")
        print(f"  -> Error: {e}")
        exit()

print(f"[INFO] Loading YOLO model: {MODEL_NAME}...")
model = YOLO(MODEL_NAME) 

cap = cv2.VideoCapture(CAMERA_INDEX)
# Force camera to use 1080p (16:9) aspect ratio so sides are not cropped
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)

if not cap.isOpened():
    print(f"[ERROR] Camera index {CAMERA_INDEX} se open nahi hua.")
    exit()

ret_test, frame_test = cap.read()
if not ret_test:
    print("[ERROR] Camera opened but no frames. Exiting.")
    exit()

print(f"[OK] Camera {CAMERA_INDEX} running properly.")

# Initialize Relay Controllers
lights_ctrl = LightController(off_delay=LIGHTS_OFF_DELAY)
fan_ctrl_left = RelayController("LEFT", on_delay=FAN_ON_DELAY, off_delay=FAN_OFF_DELAY)
fan_ctrl_right = RelayController("RIGHT", on_delay=FAN_ON_DELAY, off_delay=FAN_OFF_DELAY)
fan_ctrl_teacher = RelayController("TEACHER", on_delay=FAN_ON_DELAY, off_delay=FAN_OFF_DELAY)

def send_command(device, action):
    command = f"{device}_{action}\n"
    if esp32 is not None:
        esp32.write(command.encode())
    print(f"  >> Command: {command.strip()}")

# ================= MAIN AI LOOP =================
print("\n[INFO] AI System Running... Press 'q' to stop.\n")

while True:
    ret, frame = cap.read()
    if not ret: continue

    # Resize the frame so it fits on standard laptop screens
    # (Keeps the 16:9 aspect ratio so no chairs are cropped)
    frame = cv2.resize(frame, (1280, 720))
    
    current_time = time.time()
    height, width, _ = frame.shape

    # -- Calculate ROI Boundaries mathematically --
    min_x = int(width * (IGNORE_LEFT_PCT / 100.0))
    max_x = int(width * (1.0 - IGNORE_RIGHT_PCT / 100.0))
    min_y = int(height * (IGNORE_TOP_PCT / 100.0))
    max_y = int(height * (1.0 - IGNORE_BOTTOM_PCT / 100.0))

    # Calculate the 3 vertical zones within the specific ROI
    roi_width = max_x - min_x
    zone_w = roi_width // 3
    line1_x = min_x + zone_w
    line2_x = min_x + 2 * zone_w
    table_y_limit = int(min_y + (max_y - min_y) * (TEACHER_Y_LIMIT_PCT / 100.0))

    # AI Detection
    results = model.predict(frame, conf=CONFIDENCE_THRESHOLD, verbose=False)

    person_left = False
    person_teacher = False
    person_right = False
    anyone_in_room = False

    for r in results:
        boxes = r.boxes
        for box in boxes:
            cls_id = int(box.cls[0])
            # Standard YOLOv8 mein human (person) ki class id 0 hoti hai
            if cls_id != 0: 
                continue

            x1, y1, x2, y2 = map(int, box.xyxy[0])
            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2

            # Check if detection is inside the ROI (Ignoring walls)
            if (min_x <= center_x <= max_x) and (min_y <= center_y <= max_y):
                anyone_in_room = True
                
                label = "Human "
                # Box width and overlap calculation for strict zone assignment
                box_width = x2 - x1
                overlap_left = max(0, min(x2, line1_x) - max(x1, min_x))
                overlap_center = max(0, min(x2, line2_x) - max(x1, line1_x))
                overlap_right = max(0, min(x2, max_x) - max(x1, line2_x))

                # Body ka >55% hissa jis zone mein hoga, sirf usi zone mein consider kiya jayega
                pct_left = overlap_left / box_width if box_width > 0 else 0
                pct_center = overlap_center / box_width if box_width > 0 else 0
                pct_right = overlap_right / box_width if box_width > 0 else 0

                if pct_left > 0.55:
                    person_left = True
                    label += "(Left)"
                elif pct_right > 0.55:
                    person_right = True
                    label += "(Right)"
                elif pct_center > 0.55:
                    # Teacher Fan condition: Must be near the table (Top Y limit)
                    if center_y < table_y_limit:
                        person_teacher = True
                        label += "(Teacher)"
                    else:
                        label += "(Door Area)"
                else:
                    label += "(On Border)"

                # Draw Visuals
                cv2.putText(frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.circle(frame, (center_x, center_y), 5, (0, 0, 255), -1)

    # ================= COMMAND LOGIC =================
    
    # 1. Lights Logic
    light_action = lights_ctrl.update(anyone_in_room, current_time)
    if light_action:
        send_command("LIGHTS", light_action)

    # 2. Fans Logic
    left_action = fan_ctrl_left.update(person_left, current_time)
    if left_action:
        send_command("LEFT", left_action)

    right_action = fan_ctrl_right.update(person_right, current_time)
    if right_action:
        send_command("RIGHT", right_action)

    teacher_action = fan_ctrl_teacher.update(person_teacher, current_time)
    if teacher_action:
        send_command("TEACHER", teacher_action)

    # ================= VISUAL GUI =================
    # Draw ROI Box (Blue Box)
    cv2.rectangle(frame, (min_x, min_y), (max_x, max_y), (255, 0, 0), 2)
    cv2.putText(frame, "ROI (Surface)", (min_x + 5, min_y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)

    # Draw Zone Split Lines
    cv2.line(frame, (line1_x, min_y), (line1_x, max_y), (255, 255, 255), 2)
    cv2.line(frame, (line2_x, min_y), (line2_x, max_y), (255, 255, 255), 2)
    # Draw Teacher Area Line (Red horizontal line)
    cv2.line(frame, (line1_x, table_y_limit), (line2_x, table_y_limit), (0, 0, 255), 2)

    cv2.imshow("Smart Classroom AI Vision", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
if esp32 is not None:
    esp32.close()
print("\n[OK] System Shutdown Successfully.")