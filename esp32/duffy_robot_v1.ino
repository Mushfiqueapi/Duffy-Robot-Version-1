/*
  Duffy Robot Version One
  Board: DOIT ESP32 DEVKIT V1

  Libraries (Arduino Library Manager):
  - WiFiManager by tzapu
  - ArduinoJson by Benoit Blanchon

  Safety: movement requests are limited to 2 seconds per command.
  Test with wheels lifted. Do not leave motors running unattended.
*/
#include <WiFi.h>
#include <WebServer.h>
#include <WiFiManager.h>
#include <ArduinoJson.h>
#include <HTTPClient.h>

#define ENA 25
#define IN1 26
#define IN2 27
#define ENB 14
#define IN3 32
#define IN4 33

// Replace with your deployed Render service URL (no trailing slash).
const char* BACKEND_URL = "https://YOUR-RENDER-SERVICE.onrender.com";
const char* APP_TOKEN = "CHANGE_THIS_TO_THE_SAME_APP_TOKEN";

WebServer server(80);
unsigned long stopAt = 0;
bool moving = false;

const char PAGE[] PROGMEM = R"rawliteral(
<!doctype html><html lang="en"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Duffy Robot V1</title>
<style>
body{font-family:Arial;max-width:440px;margin:25px auto;padding:0 14px;text-align:center}
button{font-size:20px;padding:16px;margin:6px;min-width:105px;border:0;border-radius:10px;background:#e6e6e6}
.stop{background:#d9534f;color:white}.note{font-size:14px;color:#555}
</style><h2>Duffy Robot Version One</h2>
<p class="note">চাকা মাটি থেকে তুলে প্রথমে পরীক্ষা করো। প্রতিটি চালনা সর্বোচ্চ ২ সেকেন্ড।</p>
<div><button onclick="go('forward')">Forward</button></div>
<div><button onclick="go('left')">Left</button><button class="stop" onclick="go('stop')">STOP</button><button onclick="go('right')">Right</button></div>
<div><button onclick="go('backward')">Backward</button></div>
<script>
async function go(d){try{await fetch('/drive?dir='+d,{method:'POST'});}catch(e){}}
</script></html>
)rawliteral";

void motorStop() {
  digitalWrite(IN1, LOW); digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW); digitalWrite(IN4, LOW);
  ledcWrite(0, 0); ledcWrite(1, 0);
  moving = false;
}

void drive(String dir, int durationMs) {
  durationMs = constrain(durationMs, 100, 2000);
  motorStop();
  if (dir == "forward") {
    digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW);
    digitalWrite(IN3, HIGH); digitalWrite(IN4, LOW);
  } else if (dir == "backward") {
    digitalWrite(IN1, LOW); digitalWrite(IN2, HIGH);
    digitalWrite(IN3, LOW); digitalWrite(IN4, HIGH);
  } else if (dir == "left") {
    digitalWrite(IN1, LOW); digitalWrite(IN2, HIGH);
    digitalWrite(IN3, HIGH); digitalWrite(IN4, LOW);
  } else if (dir == "right") {
    digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW);
    digitalWrite(IN3, LOW); digitalWrite(IN4, HIGH);
  } else {
    return;
  }
  ledcWrite(0, 170); ledcWrite(1, 170);
  stopAt = millis() + durationMs;
  moving = true;
}

void handleDrive() {
  String dir = server.arg("dir");
  if (dir == "stop") {
    motorStop();
    server.send(200, "application/json", "{\"ok\":true,\"state\":\"stopped\"}");
    return;
  }
  int ms = server.hasArg("ms") ? server.arg("ms").toInt() : 700;
  if (dir != "forward" && dir != "backward" && dir != "left" && dir != "right") {
    server.send(400, "application/json", "{\"ok\":false,\"error\":\"bad direction\"}");
    return;
  }
  drive(dir, ms);
  server.send(200, "application/json", "{\"ok\":true,\"max_ms\":2000}");
}

void setup() {
  Serial.begin(115200);
  pinMode(IN1, OUTPUT); pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT); pinMode(IN4, OUTPUT);
  ledcSetup(0, 1000, 8); ledcSetup(1, 1000, 8);
  ledcAttachPin(ENA, 0); ledcAttachPin(ENB, 1);
  motorStop();

  WiFiManager wm;
  wm.setConfigPortalTimeout(180);
  bool connected = wm.autoConnect("Duffy-Robot-Setup");
  if (!connected) {
    Serial.println("Wi-Fi setup timed out. Restarting...");
    ESP.restart();
  }

  Serial.print("Connected. ESP32 IP: ");
  Serial.println(WiFi.localIP());

  server.on("/", HTTP_GET, [](){ server.send_P(200, "text/html", PAGE); });
  server.on("/drive", HTTP_POST, handleDrive);
  server.on("/drive", HTTP_GET, handleDrive);
  server.on("/stop", HTTP_ANY, [](){ motorStop(); server.send(200, "text/plain", "STOPPED"); });
  server.begin();
  Serial.println("Duffy web control ready.");
}

void loop() {
  server.handleClient();
  if (moving && (long)(millis() - stopAt) >= 0) {
    motorStop();
  }
}
