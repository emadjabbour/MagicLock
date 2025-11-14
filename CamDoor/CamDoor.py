import cv2
import mediapipe as mp
import time
import serial
import serial.tools.list_ports
import tkinter as tk
from tkinter.scrolledtext import ScrolledText
from PIL import Image, ImageTk

# ===================== AUTO DETECT ARDUINO COM =====================
def find_arduino_com():
    ports = serial.tools.list_ports.comports()
    for port in ports:
        if "Arduino" in port.description or "USB Serial" in port.description:
            return port.device
    return None

arduino_com = find_arduino_com()
if arduino_com is None:
    print("Arduino UNO not found! Please connect and restart.")
    exit()

# ===================== SERIAL SETUP =====================
ser = serial.Serial(arduino_com, 115200, timeout=1)

# ===================== HAND SETUP =======================
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.5, min_tracking_confidence=0.5)

# ===================== LOGIC VARIABLES ==================
last_number = None
last_logged_number = None
last_time = 0
accept_delay = 1.0

sequence = []
target_combo = [5, 4, 2, 5]
sequence_reset_time = 5
last_sequence_update = time.time()

last_relay_state = None  # None: unknown, 0: OFF, 1: ON
camera_running = False
cap = None

# ===================== GUI ===============================
root = tk.Tk()
root.title("Hand Control + Relay Logger")
root.geometry("800x600")

# Author labels
author_label_ul = tk.Label(root, text="Written by Emad Jabbour", font=("Arial", 10), fg="gray")
author_label_ul.place(x=5, y=5)
author_label_lr = tk.Label(root, text="Emad Jabbour ©", font=("Arial", 10), fg="gray")
author_label_lr.place(relx=1.0, rely=1.0, anchor='se', x=-5, y=-5)

# Arduino COM label
com_label = tk.Label(root, text=f"Arduino COM Port: {arduino_com}", font=("Arial", 12))
com_label.pack(pady=30)

# Camera display
camera_label = tk.Label(root)
camera_label.pack(padx=10, pady=10)

# Text box for logging
log_box = ScrolledText(root, width=80, height=15)
log_box.pack(padx=10, pady=10)

# ===================== RELAY OFF FUNCTION =====================
def turn_relay_off():
    global last_relay_state
    ser.write(b'2')  # Turn relay OFF
    log_box.insert(tk.END, f"{time.strftime('%H:%M:%S')} → Relay OFF (auto after 10 sec)\n")
    log_box.see(tk.END)
    last_relay_state = 0

# ===================== START CAMERA =====================
def start_camera():
    global camera_running, cap
    if not camera_running:
        camera_running = True
        cap = cv2.VideoCapture("http://192.168.1.111:4747/video")
        log_box.insert(tk.END, f"{time.strftime('%H:%M:%S')} → Camera started\n")
        log_box.see(tk.END)
        root.after(0, update_camera)  # Start camera loop

start_btn = tk.Button(root, text="Start Camera", command=start_camera)
start_btn.pack(pady=5)

# ===================== HAND FUNCTIONS ===================
def count_fingers(hand_landmarks):
    tips = [4, 8, 12, 16, 20]
    fingers = []

    # Thumb
    if hand_landmarks.landmark[tips[0]].x < hand_landmarks.landmark[tips[0]-1].x:
        fingers.append(1)
    else:
        fingers.append(0)

    # Other 4 fingers
    for tip in tips[1:]:
        if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[tip-2].y:
            fingers.append(1)
        else:
            fingers.append(0)

    return sum(fingers)

# ===================== CAMERA UPDATE LOOP =====================
def update_camera():
    global last_number, last_logged_number, last_time, sequence, last_sequence_update, last_relay_state, camera_running

    if not camera_running or cap is None:
        return

    ret, frame = cap.read()
    if not ret:
        root.after(10, update_camera)
        return

    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb)

    finger_number = None
    current_time = time.time()

    if result.multi_hand_landmarks:
        hand = result.multi_hand_landmarks[0]
        mp_drawing.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
        finger_number = count_fingers(hand)

        # Accept only after 1 second
        if finger_number != last_number:
            last_number = finger_number
            last_time = current_time

        if current_time - last_time >= accept_delay:
            # Log accepted number
            if last_logged_number != finger_number:
                log_box.insert(tk.END, f"{time.strftime('%H:%M:%S')} → Accepted Number: {finger_number}\n")
                log_box.see(tk.END)
                last_logged_number = finger_number

            # Update sequence
            if len(sequence) == 0 or sequence[-1] != finger_number:
                sequence.append(finger_number)
                last_sequence_update = current_time

            # Relay control
            if finger_number == 0 and last_relay_state != 0:
                ser.write(b'2')
                log_box.insert(tk.END, f"{time.strftime('%H:%M:%S')} → Relay OFF\n")
                log_box.see(tk.END)
                last_relay_state = 0
            elif sequence[-4:] == target_combo and last_relay_state != 1:
                ser.write(b'1')  # Relay ON
                log_box.insert(tk.END, f"{time.strftime('%H:%M:%S')} → Relay ON\n")
                log_box.see(tk.END)
                last_relay_state = 1
                # Schedule automatic OFF after 10 seconds
                root.after(10000, turn_relay_off)

    # Reset sequence after 5 sec of inactivity
    if time.time() - last_sequence_update > sequence_reset_time and len(sequence) > 0:
        log_box.insert(tk.END, f"{time.strftime('%H:%M:%S')} → Sequence reset due to inactivity\n")
        log_box.see(tk.END)
        sequence.clear()
        last_sequence_update = time.time()

    # Display Tkinter camera feed
    img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    img = Image.fromarray(img)
    imgtk = ImageTk.PhotoImage(image=img)
    camera_label.imgtk = imgtk
    camera_label.configure(image=imgtk)

    # Schedule next frame (~100 FPS)
    root.after(10, update_camera)

# ===================== EXIT HANDLER =====================
def on_close():
    global camera_running
    camera_running = False
    if cap is not None:
        cap.release()
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_close)
root.mainloop()
