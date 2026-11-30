// Portfolio bench build: load commands are printed over serial.
// Physical load outputs remain inputs. Use an isolated low-voltage fixture.
// Keep the public build offline unless a local test configuration is supplied.
#ifndef PORTFOLIO_ENABLE_NETWORK
#define PORTFOLIO_ENABLE_NETWORK 0
#endif
// --- BLYNK CREDENTIALS ---
#define BLYNK_TEMPLATE_ID "YOUR_BLYNK_TEMPLATE_ID"
#define BLYNK_TEMPLATE_NAME "YOUR_BLYNK_TEMPLATE_NAME"
#define BLYNK_AUTH_TOKEN "YOUR_BLYNK_AUTH_TOKEN"

#include <WiFi.h>
#include <WiFiClient.h>
#include <BlynkSimpleEsp32.h>
#include <Arduino.h>

static void recordLoadCommand(uint8_t pin, uint8_t request) {
  static bool seen[64] = {};
  static uint8_t previous[64] = {};
  if (pin >= 64 || (seen[pin] && previous[pin] == request)) return;
  seen[pin] = true;
  previous[pin] = request;
  Serial.print("Load request on GPIO ");
  Serial.print(pin);
  Serial.print(": ");
  Serial.println(request);
}



// --- WiFi Credentials ---
char ssid[] = "YOUR_SSID";
char pass[] = "YOUR_PASS";

// --- ESP32 Pin Mapping ---
#define LIGHTS_PIN      14  
#define LEFT_FAN_PIN    26  
#define TEACHER_FAN_PIN 25  
#define RIGHT_FAN_PIN   27  
#define EXHAUST_FAN_PIN 32  
#define MQ135_PIN       33  

// --- Threshold & Timers ---
#define AIR_QUALITY_THRESHOLD 400 
BlynkTimer timer;

// --- Autonomous Sensor & App Sync Function ---
void updateSensorData() {
  int airQualityValue = analogRead(MQ135_PIN);
  
  // 1. Math: Raw value ko 0-100 percentage mein map karna
  int pollutionPercentage = map(airQualityValue, 0, 4095, 0, 100);
  
  // 2. Analytical Logic: Text status set karna
  String airStatus = "";
  if (airQualityValue < 150) {
    airStatus = "Clean";
  } 
  else if (airQualityValue <= 300) {
    airStatus = "Normal";
  } 
  else {
    airStatus = "Suffocation!";
  }

  // 3. Data Packaging: Percentage aur text ko mila kar V0 par bhejna
  String finalDisplay = "Pollution: " + String(pollutionPercentage) + "% | Status: " + airStatus;
  Blynk.virtualWrite(V0, finalDisplay);

  // Debugging output
  Serial.print("[SENSOR] ");
  Serial.println(finalDisplay);

  // 4. Autonomous Hardware Control (Exhaust)
  if (airQualityValue > AIR_QUALITY_THRESHOLD) {
    if (digitalRead(EXHAUST_FAN_PIN) == HIGH) { // Agar OFF tha to ON karo
        recordLoadCommand(EXHAUST_FAN_PIN, LOW); 
        Blynk.virtualWrite(V1, 1);
        Serial.println("[AUTO] Exhaust ON - Gas Detected!");
    }
  } else {
    if (digitalRead(EXHAUST_FAN_PIN) == LOW) { // Agar ON tha to OFF karo
        recordLoadCommand(EXHAUST_FAN_PIN, HIGH); 
        Blynk.virtualWrite(V1, 0);
        Serial.println("[AUTO] Exhaust OFF - Air Clean.");
    }
  }
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12); // ESP32 ADC 0-4095
  
  // Pin Modes
  pinMode(LIGHTS_PIN, INPUT);
  pinMode(LEFT_FAN_PIN, INPUT);
  pinMode(TEACHER_FAN_PIN, INPUT);
  pinMode(RIGHT_FAN_PIN, INPUT);
  pinMode(EXHAUST_FAN_PIN, INPUT);
  
  // Hardware Reset: Sab relays Active LOW hain (HIGH = OFF)
  recordLoadCommand(LIGHTS_PIN, HIGH);
  recordLoadCommand(LEFT_FAN_PIN, HIGH);
  recordLoadCommand(TEACHER_FAN_PIN, HIGH);
  recordLoadCommand(RIGHT_FAN_PIN, HIGH);
  recordLoadCommand(EXHAUST_FAN_PIN, HIGH);

  Serial.println("--- Booting Smart Classroom System ---");
  
  // Blynk & WiFi Init
  if (PORTFOLIO_ENABLE_NETWORK) { Blynk.begin(BLYNK_AUTH_TOKEN, ssid, pass); }
  
  // Timer setup (Har 2 second baad data update hoga)
  timer.setInterval(2000L, updateSensorData); 
  
  Serial.println("System Ready. Waiting for Python Commands...");
}

void loop() {
  if (PORTFOLIO_ENABLE_NETWORK) { Blynk.run(); }
  timer.run();

  // --- Python Command Parsing ---
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim(); 

    // --- Lights (V2) ---
    if (command == "LIGHTS_ON") { 
      recordLoadCommand(LIGHTS_PIN, LOW); 
      Blynk.virtualWrite(V2, 1); 
      Serial.println("Action: Lights ON"); 
    } 
    else if (command == "LIGHTS_OFF") { 
      recordLoadCommand(LIGHTS_PIN, HIGH); 
      Blynk.virtualWrite(V2, 0); 
      Serial.println("Action: Lights OFF"); 
    }
    
    // --- Left Fan (V3) ---
    else if (command == "LEFT_ON") { 
      recordLoadCommand(LEFT_FAN_PIN, LOW); 
      Blynk.virtualWrite(V3, 1); 
      Serial.println("Action: Left Fan ON"); 
    } 
    else if (command == "LEFT_OFF") { 
      recordLoadCommand(LEFT_FAN_PIN, HIGH); 
      Blynk.virtualWrite(V3, 0); 
      Serial.println("Action: Left Fan OFF"); 
    }

    // --- Teacher Fan (V4) ---
    else if (command == "TEACHER_ON") { 
      recordLoadCommand(TEACHER_FAN_PIN, LOW); 
      Blynk.virtualWrite(V4, 1); 
      Serial.println("Action: Teacher Fan ON"); 
    } 
    else if (command == "TEACHER_OFF") { 
      recordLoadCommand(TEACHER_FAN_PIN, HIGH); 
      Blynk.virtualWrite(V4, 0); 
      Serial.println("Action: Teacher Fan OFF"); 
    }

    // --- Right Fan (V5) ---
    else if (command == "RIGHT_ON") { 
      recordLoadCommand(RIGHT_FAN_PIN, LOW); 
      Blynk.virtualWrite(V5, 1); 
      Serial.println("Action: Right Fan ON"); 
    } 
    else if (command == "RIGHT_OFF") { 
      recordLoadCommand(RIGHT_FAN_PIN, HIGH); 
      Blynk.virtualWrite(V5, 0); 
      Serial.println("Action: Right Fan OFF"); 
    }
  }
}