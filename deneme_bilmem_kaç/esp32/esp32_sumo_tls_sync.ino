/*
  ESP32 SUMO Traffic Light Sync (UDP)
  - Connects to WiFi
  - Listens UDP on port 4210 (configurable)
  - Parses simple payloads:
      "ew=G;ns=r"  (two-phase control)
    or optionally per-direction: "n=R;e=G;s=r;w=y"
  - Drives 12 GPIOs: R/Y/G per direction (N,E,S,W)

  Wiring (default pins, change as needed):
    North:  R=16, Y=17, G=18
    East:   R=19, Y=21, G=22
    South:  R=23, Y=25, G=26
    West:   R=27, Y=32, G=33
*/

#include <WiFi.h>
#include <WiFiUdp.h>

// ====== USER CONFIG ======
const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASS = "YOUR_WIFI_PASSWORD";
const uint16_t UDP_PORT = 4210; // must match Python sender

// GPIO pins for R/Y/G per direction
struct RYG { int R; int Y; int G; };
const RYG NORTH = {16, 17, 18};
const RYG EAST  = {19, 21, 22};
const RYG SOUTH = {23, 25, 26};
const RYG WEST  = {27, 32, 33};

WiFiUDP Udp;
char incomingPacket[256];

void setupPins(const RYG& d) {
  pinMode(d.R, OUTPUT);
  pinMode(d.Y, OUTPUT);
  pinMode(d.G, OUTPUT);
  digitalWrite(d.R, LOW);
  digitalWrite(d.Y, LOW);
  digitalWrite(d.G, LOW);
}

void setRYG(const RYG& d, char c) {
  // c: 'R','Y','G' (uppercase = ON that color)
  //    'r','y','g' (lowercase = turn OFF that color)
  digitalWrite(d.R, (c == 'R') ? HIGH : LOW);
  digitalWrite(d.Y, (c == 'Y') ? HIGH : LOW);
  digitalWrite(d.G, (c == 'G') ? HIGH : LOW);
}

void setAllRed() {
  setRYG(NORTH, 'R');
  setRYG(EAST,  'R');
  setRYG(SOUTH, 'R');
  setRYG(WEST,  'R');
}

void setup() {
  Serial.begin(115200);
  setupPins(NORTH);
  setupPins(EAST);
  setupPins(SOUTH);
  setupPins(WEST);
  setAllRed();

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();
  Serial.print("Connected, IP: ");
  Serial.println(WiFi.localIP());

  Udp.begin(UDP_PORT);
  Serial.print("Listening UDP on port ");
  Serial.println(UDP_PORT);
}

// Helper: parse key=value pairs separated by ';'
String getValue(String data, const String& key) {
  int start = data.indexOf(key + "=");
  if (start < 0) return "";
  start += key.length() + 1;
  int end = data.indexOf(';', start);
  if (end < 0) end = data.length();
  return data.substring(start, end);
}

void loop() {
  int packetSize = Udp.parsePacket();
  if (packetSize) {
    int len = Udp.read(incomingPacket, sizeof(incomingPacket) - 1);
    if (len > 0) incomingPacket[len] = '\0';
    String msg = String(incomingPacket);
    msg.trim();

    // Two-phase compact mode: "ew=G;ns=r"
    String ew = getValue(msg, "ew");
    String ns = getValue(msg, "ns");

    if (ew.length() == 1 && ns.length() == 1) {
      char ewC = ew.charAt(0); // 'G' or 'r'
      char nsC = ns.charAt(0); // 'G' or 'r'
      // EW lanes green?
      if (ewC == 'G') {
        setRYG(WEST,  'G');
        setRYG(EAST,  'G');
        setRYG(NORTH, 'R');
        setRYG(SOUTH, 'R');
      } else if (nsC == 'G') {
        setRYG(NORTH, 'G');
        setRYG(SOUTH, 'G');
        setRYG(WEST,  'R');
        setRYG(EAST,  'R');
      } else {
        // fallback: all red
        setAllRed();
      }
    } else {
      // Optional full-direction mode: n=R;e=G;s=r;w=y
      String n = getValue(msg, "n");
      String e = getValue(msg, "e");
      String s = getValue(msg, "s");
      String w = getValue(msg, "w");
      if (n.length() == 1) setRYG(NORTH, n.charAt(0));
      if (e.length() == 1) setRYG(EAST,  e.charAt(0));
      if (s.length() == 1) setRYG(SOUTH, s.charAt(0));
      if (w.length() == 1) setRYG(WEST,  w.charAt(0));
    }
  }
}
