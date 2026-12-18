# Smart Classroom Energy Management System 🏫

An intelligent, AI-powered system designed to automate classroom appliances and save energy. Instead of manually turning fans and lights on or off, this system uses a camera and a YOLOv8 AI model to figure out exactly where people are sitting. It then talks to an ESP32 microcontroller over USB serial to switch on the lights and only the specific fans needed (Left, Right, or Teacher's zone). 

**Full build guide:** wiring, parts list, firmware notes and bench photos are in the [complete Smart Classroom Energy Management System 🏫 guide on SMB Robotics](https://smbrobotic.com/robotics-build-guides/vision-based-classroom-energy-management/).

Plus, it keeps an eye on the air quality! An MQ135 sensor monitors the room's air pollution level. If it gets too stuffy, the ESP32 autonomously turns on the exhaust fan and pushes an update straight to your phone via the Blynk IoT app.

---

## Features

| Feature | Description |
|---------|-------------|
| **AI Vision Zones** | Divides the classroom into Left, Right, and Teacher zones using YOLOv8 |
| **Smart Hysteresis** | Built-in delays prevent fans and lights from flickering if someone moves around quickly |
| **Air Quality Monitoring** | MQ135 sensor tracks pollution levels and maps them to a 0-100% scale |
| **Autonomous Exhaust** | ESP32 automatically triggers the exhaust fan when the air gets too suffocating |
| **Blynk IoT Integration** | Monitor air quality and override appliances remotely from your smartphone |
| **Serial Communication** | Seamless bridging between the Python AI script on your PC and the ESP32 hardware |

---

## Components Required

| Component | Qty | Purpose |
|-----------|-----|---------|
| ESP32 DevKit V1 | 1 | The main hardware brain handling relays and WiFi |
| PC / Laptop | 1 | Runs the Python AI script and YOLOv8 model |
| USB Webcam | 1 | Captures the classroom feed for the AI |
| MQ135 Gas Sensor | 1 | Monitors air quality and pollution levels |
| 5-Channel Relay Module | 1 | Controls the high-voltage appliances |
| AC Fans & Lights | 5 | Left Fan, Right Fan, Teacher Fan, Exhaust Fan, Main Lights |
| Jumper Wires | ~20 | For connecting the ESP32, sensor, and relays |

---

## Circuit Diagram

### Zone 1: Sensors to ESP32

```mermaid
flowchart LR
    MQ["MQ135 Gas Sensor<br/>(Air Quality)"]
    ESP["ESP32<br/>DevKit V1"]

    MQ -->|"Analog Out → GPIO 33"| ESP
    MQ -..->|"VCC → 5V (VIN)"| ESP
    MQ -..->|"GND → GND"| ESP

    linkStyle 0 stroke:#00cc66,stroke-width:2px
    linkStyle 1 stroke:#ff8800,stroke-width:2px,stroke-dasharray: 5 5
    linkStyle 2 stroke:#555555,stroke-width:2px,stroke-dasharray: 5 5
```

### Zone 2: ESP32 to Relays (Active LOW)

```mermaid
flowchart LR
    ESP["ESP32<br/>DevKit V1"]
    R_LIGHTS["Relay 1<br/>(Lights)"]
    R_LEFT["Relay 2<br/>(Left Fan)"]
    R_RIGHT["Relay 3<br/>(Right Fan)"]
    R_TEACHER["Relay 4<br/>(Teacher Fan)"]
    R_EXHAUST["Relay 5<br/>(Exhaust Fan)"]

    ESP -->|"GPIO 14"| R_LIGHTS
    ESP -->|"GPIO 26"| R_LEFT
    ESP -->|"GPIO 27"| R_RIGHT
    ESP -->|"GPIO 25"| R_TEACHER
    ESP -->|"GPIO 32"| R_EXHAUST
    
    ESP -..->|"5V (VIN) → VCC"| R_LIGHTS
    ESP -..->|"GND → GND"| R_LIGHTS

    linkStyle 0 stroke:#2196F3,stroke-width:2px
    linkStyle 1 stroke:#aa44ff,stroke-width:2px
    linkStyle 2 stroke:#e60000,stroke-width:2px
    linkStyle 3 stroke:#ff6600,stroke-width:2px
    linkStyle 4 stroke:#00cc66,stroke-width:2px
    linkStyle 5 stroke:#ff8800,stroke-width:2px,stroke-dasharray: 5 5
    linkStyle 6 stroke:#555555,stroke-width:2px,stroke-dasharray: 5 5
```

### Full System Architecture

```mermaid
flowchart LR
    CAM["USB Camera"]
    PC["PC / Laptop<br/>(YOLOv8 AI)"]
    ESP["ESP32<br/>(Hardware Control)"]
    MQ["MQ135<br/>Sensor"]
    RELAYS["5x Relays<br/>(Appliances)"]
    BLYNK(("Blynk IoT<br/>Cloud"))

    CAM -->|"Video Feed"| PC
    PC -->|"Serial Commands<br/>(USB COM Port)"| ESP
    MQ -->|"Analog Data"| ESP
    ESP -->|"GPIO Signals"| RELAYS
    ESP -..->|"WiFi"| BLYNK

    linkStyle 0 stroke:#e60000,stroke-width:2px
    linkStyle 1 stroke:#2196F3,stroke-width:2px
    linkStyle 2 stroke:#00cc66,stroke-width:2px
    linkStyle 3 stroke:#aa44ff,stroke-width:2px
    linkStyle 4 stroke:#ff8800,stroke-width:3px,stroke-dasharray: 5 5
```

---

## Pin Connections

| Component | ESP32 Pin | Note |
|-----------|-----------|------|
| Main Lights Relay | GPIO 14 | Active LOW |
| Left Fan Relay | GPIO 26 | Active LOW |
| Right Fan Relay | GPIO 27 | Active LOW |
| Teacher Fan Relay | GPIO 25 | Active LOW |
| Exhaust Fan Relay | GPIO 32 | Active LOW |
| MQ135 Sensor (A0) | GPIO 33 | Analog Input |

---

## How It Works

### The AI Vision Brain
We run a Python script on a laptop connected to a webcam. It uses YOLOv8 to detect humans. We virtually split the camera feed into three columns:
- **Left Zone:** For students sitting on the left.
- **Right Zone:** For students sitting on the right.
- **Teacher Zone:** We look at the center column, but only the top 50% of the screen (around the teacher's desk). If someone is standing near the door at the back, it won't turn on the teacher's fan.

If a person is detected in a zone for more than 3 seconds (to avoid flickering), the script sends a serial command like `LEFT_ON` to the ESP32. When they leave, it waits a few seconds before sending `LEFT_OFF`. The main lights turn on instantly if *anyone* is in the room.

### The ESP32 Hardware Control
The ESP32 acts as the physical bridge. It listens to the USB serial port for commands from Python and toggles the relays. 
Independently, it reads the MQ135 air quality sensor every 2 seconds. If the pollution score crosses a threshold (like `400`), it autonomously turns on the Exhaust fan and shoots an update to your Blynk app!

---

## Blynk IoT Dashboard Setup

If you want to monitor the classroom from your phone, set up your Blynk project like this:

1. Create a new Template named **Smart Classroom**.
2. Set up these **Datastreams**:
   - `V0` (String): Air Quality Status and Percentage display.
   - `V1` (Integer, 0-1): Exhaust Fan status.
   - `V2` (Integer, 0-1): Main Lights status.
   - `V3` (Integer, 0-1): Left Fan status.
   - `V4` (Integer, 0-1): Teacher Fan status.
   - `V5` (Integer, 0-1): Right Fan status.
3. Drop some Value Displays and LED widgets on your dashboard and link them to these virtual pins.

---

## Setup & Installation

### What You'll Need
1. **For the Hardware:** [PlatformIO IDE](https://platformio.org/install/ide?install=vscode) (Recommended) or Arduino IDE (v2.x with ESP32 support).
2. **For the AI Brain:** Python 3.8+ installed on your PC/Laptop.

### Part 1: ESP32 Hardware Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/shahidrafiq407/smart-classroom-energy-management.git
   cd smart-classroom-energy-management
   ```

2. **Open the Hardware Project**
   - Open the `Hardware_ESP32` folder in **VS Code** (with the PlatformIO extension installed).

3. **Update Your Credentials**
   Open `src/main.cpp` and update these lines with your actual WiFi details and Blynk Auth Token:
   ```cpp
   #define BLYNK_AUTH_TOKEN "your_blynk_auth_token_here"
   char ssid[] = "your_wifi_name";
   char pass[] = "your_wifi_password";
   ```

4. **Build & Upload**
   - Connect your ESP32 via USB.
   - Click the PlatformIO **Upload** button (the right arrow `→` at the bottom).
   - *If using Arduino IDE instead:* Make sure you install the **Blynk** library via the Library Manager, select "DOIT ESP32 DEVKIT V1", and hit upload.

### Part 2: Python AI Vision Setup

1. **Open your terminal or command prompt**
   Navigate to the Python folder:
   ```bash
   cd AI_Vision_Python
   ```

2. **Install the required AI libraries**
   It's highly recommended to use a virtual environment, but you can also install them globally:
   ```bash
   pip install opencv-python ultralytics pyserial
   ```

3. **Configure the Script**
   Open `brain_python.py` and double-check these two settings at the top:
   ```python
   COM_PORT = 'COM3'  # Update this to your ESP32's actual COM port!
   CAMERA_INDEX = 1   # Use 0 for built-in webcam, 1 for external USB cam
   ```

4. **Run the AI System!**
   Start the script. Note: The first time you run it, it will automatically download the YOLOv8 model weights (~3MB), so make sure you have internet.
   ```bash
   python brain_python.py
   ```
   > **Tip:** A window will pop up showing the camera feed, detection boxes, and zones. To stop the system safely, simply click on the video window and press the `q` key on your keyboard.

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

<div align="center">

### Built by SMB Robotics

Passionate about building smart embedded systems, IoT, and robotics solutions.

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/shahid407)
[![Facebook](https://img.shields.io/badge/Facebook-1877F2?style=for-the-badge&logo=facebook&logoColor=white)](https://web.facebook.com/smbrobotics)
[![Instagram](https://img.shields.io/badge/Instagram-E4405F?style=for-the-badge&logo=instagram&logoColor=white)](https://www.instagram.com/smbrobotics)

[![Reddit](https://img.shields.io/badge/Reddit-FF4500?style=for-the-badge&logo=reddit&logoColor=white)](https://www.reddit.com/user/SMB_ROBOTICS)
[![YouTube](https://img.shields.io/badge/YouTube-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://youtube.com/shahidrafiq407)
[![Website](https://img.shields.io/badge/Website-00C853?style=for-the-badge&logo=google-chrome&logoColor=white)](https://smbrobotic.com)

If this project helped you, consider giving it a ⭐

</div>

[Project overview, pin assignments and setup notes](docs/project-overview.md)

## Built by SMB Robotics

This project was built and tested by [SMB Robotics](https://smbrobotic.com/), an engineering team in Pakistan. Browse more open builds in our [ESP32 project ideas we have actually built](https://smbrobotic.com/esp32-project-ideas/). Need a custom version? See our [custom robotics services](https://smbrobotic.com/custom-robotics-services/) and [custom PCB design services](https://smbrobotic.com/custom-pcb-design-services/).
