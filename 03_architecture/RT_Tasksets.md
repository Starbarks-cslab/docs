# Real-Time Tasksets and Components


## 1. ESP32-S3: main-controller taskset

| ID | Task Name | Description | Components/interfaces | Type | 
|---|---|---|---|---|
| S3-01 | User Input | Receives User Input. Buttons cause interrupts | NFC Card Reader <br> Rotary Encoder <br> OK Button <br> CANCEL <br> | Aperiodic |
| S3-02 | Data Dispatcher | Send Sensor Data | MQTT | Aperiodic |
| S3-03 | Service Dispatcher | Authentication <br> Payment <br> Events <br> User Preferences | HTTPS Requests | Aperiodic |
| S3-04 | Module Receiver | Receive Data from Modules | BLE | Aperiodic |
| S3-05 | Status and Logging | Update peripherals with the current status | Serial Console <br> LEDs <br> LCD Display | Periodic |
| S3-06 | Built-In Self-Tests | Periodically verify peripheral status | All peripherals | Periodic |

## 2. ESP32-C3: module-controller taskset

| ID | Task Name | Description | Components/interfaces | Type | 
|---|---|---|---|---|
| C3-01 | Sensors| Reads the sensor data periodically | Load Cell | Periodic |
| C3-02 | Dispenser | Physically dispense a capsule | Servo Motor | Aperiodic |
| C3-03 | Check Dispenser | Verify if capsule was dispensed | IR Sensor | Aperiodic |
| C3-04 | Built-In Self-Tests | Periodically verify peripheral status | All peripherals | Periodic |

