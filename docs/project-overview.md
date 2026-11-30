# Vision-Based Classroom Energy Management

Camera-based classroom controller that detects occupied zones and uses an ESP32 relay board to switch lights and fans by zone.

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
