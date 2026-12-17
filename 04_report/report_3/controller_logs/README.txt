Main controller execution evidence - 17 December 2026

Files
- highlights.log: state changes, actions and errors, extracted from the full log.
- 20261217T215043491Z-execution.log: original console text with HOST markers.
- 20261217T215043491Z-actions.csv: 13 commands and their host UTC timestamps.
- post-capture-reset.log: controller reset and verified return to idle/LOGIN.
- capture.ps1: repeatable Windows COM5 action capture.

Method
Built and flashed normal ESP32-S3 firmware, restoring console logging and
serial mock input instead of binary SystemView tracing. No firmware source,
firewall or port-forwarding changes were needed.
Firmware binary SHA-256:
05156f2820b2d7d144abfadd3f60478269cf36123b7f2fc0408f4fdfa090fc99

Capture: 21:50:43-21:51:55 UTC. After observing idle/LOGIN, the script sent
13 commands over a 60-second window. It preserved controller output and
added HOST markers; the CSV records each completed serial write.
ESP log timestamps are milliseconds since boot, not host UTC or task WCETs.
Attachment left a partial initial boot line; this is not a complete boot log.

Observed results
- Wi-Fi failure at 1,707 ms put the machine out of service. Wi-Fi connected
  at 7,367 ms; self-test recovery returned it to idle at 11,707 ms.
- Encoder, OK and cancel inputs were ignored in LOGIN without a session.
- Four invalid commands and one 300-character oversized command were rejected.
- The test card changed LOGIN to LOADING at 30,407 ms. The missing development
  relay caused ESP_ERR_HTTP_FETCH_HEADER; at 38,427 ms the machine returned to
  LOGIN and entered out of service with "Budget service unavailable".
- Four subsequent valid inputs were rejected while out of service.
- MQTT connection errors and failed server health checks are also recorded.
  MQTT "Submitted" messages do not confirm broker delivery.

No successful authentication or dispensing is claimed: the backend and relay
were unavailable. Test card identifiers are synthetic. After capture, the
controller was reset and verified idle/LOGIN; this is not backend recovery.
Normal firmware remains installed, with serial mock input enabled.

Repeat from the workspace root
1. In WSL with ESP-IDF activated: make -C controllers/main-controller build
2. In Windows PowerShell, if normal firmware is not already installed:
   powershell -NoProfile -ExecutionPolicy Bypass -File controllers\main-controller\analysis\flash-serial.ps1 -Port COM5 -BuildDirectory controllers\main-controller\build
3. Close serial monitors, then reset:
   py -m esptool --chip esp32s3 --port COM5 --before default-reset --after hard-reset run
4. Capture:
   powershell -NoProfile -ExecutionPolicy Bypass -File docs\04_report\report_3\controller_logs\capture.ps1
Each run creates new timestamped log and CSV files. Reset again afterwards
to clear the runtime fault caused by the unavailable budget service.
