# Vision-Based Classroom Energy Management

Camera-based classroom controller that detects occupied zones and uses an ESP32 relay board to switch lights and fans by zone.

![ESP32 and relay board for the classroom-control prototype](../assets/project.webp)

**Stage** · Hardware prototype

## System overview

```mermaid
flowchart TD
    n0["Classroom camera"] --> n1["YOLOv8 occupancy detection"]
    n1["YOLOv8 occupancy detection"] --> n2["Zone decisions over USB serial"]
    n2["Zone decisions over USB serial"] --> n3["ESP32 relay control"]
    n3["ESP32 relay control"] --> n4["Lights and fans"]
```

## Project notes

- Python and YOLOv8 handle the occupancy detection. The vision process sends zone decisions over USB serial.
- The ESP32 firmware applies the zone decisions at its relay outputs.

## Components

| Component | Use | Verified model or detail |
| --- | --- | --- |
| Host computer and camera | Run the occupancy detector | Python, OpenCV, and YOLOv8 |
| NodeMCU-32S | Receives the zone decisions | USB serial link to host |
| Relay board | Provides lighting and fan command outputs | Four zone commands and one exhaust command |
| MQ135 analog sensor | Provides the air-quality input | Conditioned analog reading |

## Pin assignments

| Board | Signal | Pin | Notes |
| --- | --- | --- | --- |
| NodeMCU-32S | Lighting relay command | GPIO14 | Controller logic output. |
| NodeMCU-32S | Left-zone fan command | GPIO26 | Controller logic output. |
| NodeMCU-32S | Teacher-zone fan command | GPIO25 | Controller logic output. |
| NodeMCU-32S | Right-zone fan command | GPIO27 | Controller logic output. |
| NodeMCU-32S | Exhaust fan command | GPIO32 | Controller logic output. |
| NodeMCU-32S | Air quality analog input | GPIO33 | MQ135 measurement channel. |

## Setup and verification

1. Run the vision process on a host with an authorized camera feed or a test clip.
2. Inspect occupancy by zone and compare the vision decision with the ESP32 serial output.
3. Use indicator-only loads with appliance wiring disconnected to check the four zone outputs and the separate exhaust command.

## Configuration notes

- Pin source: Hardware_ESP32/src/main.cpp, SHA-256 prefix 5e2e67cfb95f. The camera runs on a separate host and communicates over the board USB serial connection.

## Source files

- [source/AI_Vision_Python/brain_python.py](../source/AI_Vision_Python/brain_python.py)
- [source/firmware/bench/platformio.ini](../source/firmware/bench/platformio.ini)
- [source/firmware/bench/src/main.cpp](../source/firmware/bench/src/main.cpp)
- [source/vision/brain_python.py](../source/vision/brain_python.py)
- [source/vision/requirements.txt](../source/vision/requirements.txt)

## Release notes

- The released ESP32 bench firmware traces the zone outputs over serial with the appliance relays disconnected. Blynk settings are placeholders and network startup is disabled by default. The vision script expects the YOLOv8n model weights from Ultralytics.

## Project images

![ESP32 and relay hardware from the classroom controller.](../assets/images/classroom-relay-controller.webp)
*ESP32 and relay hardware from the classroom controller.*

![Interior of the classroom demonstrator used to show zone switching.](../assets/images/classroom-demonstrator.webp)
*Interior of the classroom demonstrator used to show zone switching.*

![Interior view of the classroom demonstrator and its actuator layout.](../assets/classroom-model.webp)
*Interior view of the classroom demonstrator and its actuator layout.*
