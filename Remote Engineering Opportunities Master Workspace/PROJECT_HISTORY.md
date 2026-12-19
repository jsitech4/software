# Engineering project history

Source: saved 30 Nov 2026 portfolio PDF. Records 1–19 are listed as completed. Records 20–22 were concepts in that PDF; user subsequently confirmed all three built and successfully tested. Preserve the original feature descriptions as source-reported/planned for those three; independently confirm final implementation, exact dates, metrics, contribution and public disclosure rights before claiming them. 22 completed records overall (document/user-reported, not independently tested).

## 01 — Hot & Cold Liquid Monitoring and Control System
- Domain: AUTOMATION
- Year: 2026
- Status: Completed (portfolio)

Monitors temperature and tank level, operates a water valve according to configurable limits, and retains event and configuration data.
Hardware: ESP32, temperature and ultrasonic sensors, relays, LCD, buzzer and indicators.
Firmware / software: Sensor and device management, safety latches, LittleFS, event logs and local browser dashboard.
Contribution: Embedded firmware, electronics, sensing and automation.

## 02 — ESP32-Based Wireless Mesh Intrusion Detection System
- Domain: SECURITY
- Year: 2026
- Status: Completed (portfolio)

Distributed motion-sensing nodes monitor independent zones and communicate events across a wireless network with local alarms and remote notification.
Hardware: ESP32 nodes, motion detectors, alarm hardware and node power supplies.
Firmware / software: Node firmware, wireless event propagation, alarm handling and notification.
Contribution: Embedded systems, wireless communications and sensing.

## 03 — AI Intrusion Detection System
- Domain: EMBEDDED AI
- Year: 2026
- Status: Completed (portfolio)

Local surveillance processing detects activity in configured zones and triggers capture, recording, alarms and remote visibility.
Hardware: Raspberry Pi, camera, motion-detection hardware and alarm interface.
Firmware / software: Motion processing, image capture, event recording and remote monitoring.
Contribution: Embedded computing and intelligent monitoring software.

## 04 — Smart Irrigation & Water Management System
- Domain: AUTOMATION
- Year: 2026
- Status: Completed (portfolio)

Two pump-control paths manage reservoir replenishment and irrigation from soil and tank measurements, with protection against dry running.
Hardware: ESP32, capacitive soil sensor, ultrasonic level sensor, environmental sensor, two DC pumps, OLED, encoder and battery sensing.
Firmware / software: Sensor processing, automatic pump management, environmental monitoring and persistent settings.
Contribution: Embedded firmware, sensing and water-management control.

## 05 — RFID & Fingerprint Attendance System
- Domain: IOT
- Year: 2026
- Status: Completed (portfolio)

Combines RFID identification and biometric verification with locally retained attendance records and a browser interface.
Hardware: ESP32-S3, RFID reader, fingerprint module, SD storage and OLED.
Firmware / software: Identity verification, event logging, local data management and web administration.
Contribution: Biometric integration, embedded systems and web interface.

## 06 — Smart Transformer Health Monitoring System
- Domain: CONDITION MONITORING
- Year: 2026
- Status: Completed (portfolio)

Combines electrical and physical measurements into rule-based risk and health scores, fault indicators and maintenance history.
Hardware: ESP32, AC voltage and current sensing, AHT20 temperature sensor, vibration sensing and protective relay circuitry.
Firmware / software: Severity and trend analysis, risk scoring, fault detection, historical logging and embedded dashboard.
Contribution: Embedded firmware, sensing, predictive maintenance and protection.

## 07 — Predictive Industrial Motor Health Monitoring System
- Domain: CONDITION MONITORING
- Year: 2026
- Status: Completed (portfolio)

Evaluates temperature, current and vibration against operating limits, identifies the dominant abnormal parameter and supports protective intervention.
Hardware: ESP32-S3, temperature, current and vibration sensors, relays, display and protection circuits.
Firmware / software: Condition assessment, health/risk scoring, fault-state tracking, logging and web dashboard.
Contribution: Embedded firmware, predictive maintenance and protection.

## 08 — Smart Home Energy Management System
- Domain: ENERGY MANAGEMENT
- Year: 2026
- Status: Completed (portfolio)

Coordinates grid and inverter/solar sources across six load channels. Fuzzy control supports immediate decisions; genetic optimization supports scheduling.
Hardware: ESP32, PCA9555, ULN2803A, six relay pairs, PZEM metering, ST7920 LCD, encoder and four-layer PCB.
Firmware / software: Source management, fuzzy logic, genetic algorithm, priority control, protection and web dashboard.
Contribution: Embedded control, electronics, PCB design and optimization.

## 09 — NFC Contactless Payment Prototype
- Domain: SECURITY
- Year: 2026
- Status: Completed (portfolio)

Closed-loop demonstration of card identification, simulated balances, transaction logging and local account administration; not a commercial payment network.
Hardware: ESP32-S3, PN532 NFC, OLED, SD card, buzzer, buttons and battery sensing.
Firmware / software: NFC identification, account records, balance processing, persistent logs and embedded web administration.
Contribution: Embedded firmware, NFC integration and data management.

## 10 — IoT Smart Adaptor
- Domain: IOT & ENERGY
- Year: 2025
- Status: Completed (portfolio)

Multi-socket connected adaptor combining load switching, consumption tracking and overcurrent protection with remote supervision.
Hardware: ESP32, current sensing, relays, protection circuitry and power supply.
Firmware / software: Energy tracking, manual/automatic switching, protection logic and Blynk.
Contribution: Embedded systems, electrical monitoring and IoT.

## 11 — Load Demand Response Management System
- Domain: ENERGY MANAGEMENT
- Year: 2025
- Status: Completed (portfolio)

Automatically sheds lower-priority electrical loads when demand exceeds configured limits, preserving critical circuits where possible.
Hardware: Embedded controller, electrical measurement hardware, relay switching and protection.
Firmware / software: Demand evaluation, prioritization, load shedding, restoration and protection.
Contribution: Embedded control, energy monitoring and automation.

## 12 — Barrier Gate System with Plate Number Recognition
- Domain: COMPUTER VISION
- Year: 2025
- Status: Completed (portfolio)

Separates camera acquisition from gate control to coordinate vehicle identification, authorization and physical barrier actuation.
Hardware: ATmega328, ESP32-CAM, barrier actuator and motor-control electronics.
Firmware / software: Plate-image acquisition, access decisions, device communication and gate-control firmware.
Contribution: Embedded systems, imaging and actuator integration.

## 13 — ESP32-Based Smart Energy Monitoring System
- Domain: ENERGY MONITORING
- Year: 2025
- Status: Completed (portfolio)

Multi-channel metering of voltage, current, power and energy, with remote load control and local overcurrent protection.
Hardware: ESP32, PZEM measurement modules, relay outputs, protection circuits and power supply.
Firmware / software: Measurement processing, energy tracking, relay control, protection and Blynk.
Contribution: Embedded systems, electrical monitoring and IoT.

## 14 — Driver Drowsiness Detection System
- Domain: COMPUTER VISION
- Year: 2025
- Status: Completed (portfolio)

Detects sustained eye closure with local vision processing and escalates alerts to simulated vehicle-speed reduction.
Hardware: Raspberry Pi, camera, RGB indicators, buzzer, PWM-driven motor and drive circuitry.
Firmware / software: Eye-state processing, timing, alert management and PWM motor-speed control.
Contribution: Embedded computing, computer vision and safety logic.

## 15 — Smart Electricity Prepaid Meter
- Domain: EMBEDDED ENERGY
- Year: 2025
- Status: Completed (portfolio)

Demonstrates prepaid energy credits, measured consumption and automatic relay disconnection when credit is depleted.
Hardware: ESP32, PZEM meter, relay, LCD, keypad, buzzer and power circuitry.
Firmware / software: Energy measurement, token validation, balance management, EEPROM and local interface.
Contribution: Embedded firmware, electronics, metering and integration.

## 16 — Dual-Axis Solar Tracker
- Domain: EMBEDDED ENERGY
- Year: 2026
- Status: Completed (portfolio)

Adjusts solar-panel orientation on two axes using directional light-sensor feedback and modular motion and power electronics.
Hardware: Regulated supply, embedded controller, sun sensors, motor drivers, motors, user input and indicators.
Firmware / software: Tracking logic, sensor evaluation, motor direction control, calibration and testing.

## 17 — Smart Hybrid IoT Energy Management System
- Domain: IOT & ENERGY
- Year: not listed
- Status: Completed (portfolio)

Integrates electrical sensing and scalable relay-based multi-load control, with local input and IoT-oriented supervision.
Hardware: Power sensing and regulation, controller, LCD, rotary encoder, GPIO expansion and relay drivers.
Firmware / software: Energy monitoring, load control, command handling and IoT data/control workflow.

## 18 — Smart Posture Corrector
- Domain: EMBEDDED IOT
- Year: 2026
- Status: Completed (portfolio)

Wearable-oriented inertial monitoring with immediate haptic and audible feedback and portable power supervision.
Hardware: Gyroscope, controller, vibration motor, buzzer, SD interface, battery sensing and LED indicators.
Firmware / software: Posture-state evaluation, feedback and alerts, logging and battery monitoring.

## 19 — Smart Robotic Car with PID Control
- Domain: ROBOTICS
- Year: not listed
- Status: Completed (portfolio)

Modular motion-control platform with PID-oriented correction, dedicated drive electronics, inertial feedback and ranging.
Hardware: Command controller, motor drivers, motors, gyroscope, ultrasonic sensor, battery monitoring and indicators.
Firmware / software: PID motion control, motor commands, sensor processing and operating-state management.

## 20 — Solar-Powered Egg Incubator
- Domain: AUTOMATION
- Year: not listed
- Status: Built and successfully tested (user-confirmed; PDF lists concept)

Concept for closed-loop incubation using environmental sensing, coordinated heating and ventilation and solar-backed operation.
Hardware: Temperature/humidity sensor, heater and fan circuits, solar interface, battery sensing, RTC and local interface.
Firmware / software: Planned environmental control, incubation timing, power supervision and alarms.

## 21 — Vibration and Temperature Monitoring System
- Domain: EMBEDDED IOT
- Year: not listed
- Status: Built and successfully tested (user-confirmed; PDF lists concept)

Concept for equipment condition evaluation using vibration and thermocouple sensing, with local alarms and load switching.
Hardware: Vibration sensor, MAX31855 interface, thermocouple, controller, display, switching circuitry and buzzer.
Firmware / software: Planned acquisition, condition evaluation, alarm handling, display and load-control logic.

## 22 — Water Level Monitor and Control System
- Domain: AUTOMATION
- Year: not listed
- Status: Built and successfully tested (user-confirmed; PDF lists concept)

Concept for water-level-driven pump switching with expandable embedded I/O and Wi-Fi supervision.
Hardware: Level sensors, Wi-Fi controller, GPIO expander, level indicators, relay and pump interface, regulated supply.
Firmware / software: Planned level evaluation, pump automation, indication, Wi-Fi and I/O management.

## Confidential / separate project records
Current aerospace work is NDA-restricted. Do not add detailed CubeSat, rover or employer records to public submissions. Drone Pro and other client/academic projects are not part of the 22 portfolio records; do not claim completed work or disclosure rights without confirmation.
