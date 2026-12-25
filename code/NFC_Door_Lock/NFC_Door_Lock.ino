/*
 * NFC Door Lock - ESP32 + PN532 (UART or I2C) + servo
 * NFC tags and bank cards, Apple HomeKit, web dashboard, iOS Shortcuts URLs.
 *
 * Libraries (Arduino Library Manager): HomeSpan
 * Board: ESP32 Dev Module,  Partition Scheme: Huge APP (3MB No OTA/1MB SPIFFS)
 * Serial Monitor: 115200 baud. Commands (type then Enter):
 *   @a add the next card   @l how many cards   @x erase all cards
 *   @o unlock              @c lock
 *   @s test the servo
 *   @p1234 set web PIN     W  set Wi-Fi
 */
#include "HomeSpan.h"
#include <WiFi.h>
#include <WebServer.h>
#include <driver/gpio.h>
#include <Preferences.h>
#include <SHA2Builder.h>

#include "config.h"
#if __has_include("secrets.h")
  #include "secrets.h"
#endif
// Without secrets.h, set these over serial: W = Wi-Fi, @p1234 = web PIN.
#ifndef WEB_PIN
  #define WEB_PIN ""
#endif
#ifndef API_TOKEN
  #define API_TOKEN ""
#endif
#ifndef HOMEKIT_CODE
  #define HOMEKIT_CODE "46637726"
#endif
#include "pn532.h"
#include "emv.h"
#include "web.h"

WebServer server(8080);          // port 80 belongs to HomeKit
Preferences prefs;

bool unlocked = false;
bool webStarted = false;
bool readerOk = false;
uint32_t unlockedAt = 0, servoStartedAt = 0;

const int MAX_CARDS = 20;
uint8_t cards[MAX_CARDS][32];    // SHA-256 of each enrolled card
int cardCount = 0;
uint32_t enrollUntil = 0;
String webPin;

// ---------------------------------------------------------------- lock ---
// The servo gets LEDC channel 8 for itself. tone() takes the lowest free channel,
// so the buzzer (channel 0) can never disturb the servo signal.
const int SERVO_CHANNEL = 8, SERVO_BITS = 16;
bool servoMoving = false;

void servoBegin() {
  if (!ledcAttachChannel(PIN_SERVO, 50, SERVO_BITS, SERVO_CHANNEL)) Serial.println("Servo signal setup FAILED");
  gpio_input_enable((gpio_num_t)PIN_SERVO);      // lets @s measure the pin
}

void moveServo(int deg) {
  uint32_t us = map(constrain(deg, 0, 180), 0, 180, 500, 2400);
  ledcWrite(PIN_SERVO, (us << SERVO_BITS) / 20000);   // 20 ms period
  servoMoving = true;
  servoStartedAt = millis();
}

void servoRelease() {
  ledcWrite(PIN_SERVO, 0);
  servoMoving = false;
}

void setLock(bool open) {
  if (open) unlockedAt = millis();
  if (open == unlocked) return;
  unlocked = open;
  digitalWrite(PIN_LED_W, open);
  digitalWrite(PIN_LED_Y, open);
  digitalWrite(PIN_LED_G, open);
  moveServo(open ? SERVO_UNLOCKED_DEG : SERVO_LOCKED_DEG);
  tone(PIN_BUZZER, open ? 1500 : 800, 200);
  Serial.println(open ? "UNLOCKED" : "LOCKED");
}

void deny() {
  Serial.println("ACCESS DENIED");
  digitalWrite(PIN_LED_Y, LOW);
  for (int i = 0; i < 3; i++) {
    digitalWrite(PIN_LED_W, HIGH); tone(PIN_BUZZER, 300, 120); delay(150);
    digitalWrite(PIN_LED_W, LOW); delay(100);
  }
  digitalWrite(PIN_LED_W, unlocked);
  digitalWrite(PIN_LED_Y, unlocked);
}

// --------------------------------------------------------------- cards ---
void hashCard(const char *kind, const String &id, uint8_t out[32]) {
  String s = String(kind) + ":" + id;
  SHA256Builder sha;
  sha.begin();
  sha.add(s);
  sha.calculate();
  sha.getBytes(out);
}

bool isKnown(const uint8_t h[32]) {
  for (int i = 0; i < cardCount; i++)
    if (memcmp(cards[i], h, 32) == 0) return true;
  return false;
}

void enroll(const uint8_t h[32]) {
  enrollUntil = 0;
  if (isKnown(h)) { Serial.println("Card was already added."); return; }
  if (cardCount >= MAX_CARDS) { Serial.println("Card list is full."); return; }
  memcpy(cards[cardCount++], h, 32);
  prefs.putBytes("list", cards, cardCount * 32);
  Serial.printf("Card added. %d card(s) stored.\n", cardCount);
  tone(PIN_BUZZER, 2000, 400);
}

String toHex(const uint8_t *d, uint8_t n) {
  String s;
  char b[4];
  for (uint8_t i = 0; i < n; i++) { snprintf(b, sizeof(b), "%02X", d[i]); s += b; }
  return s;
}

void handleCard(const pn532::Card &c) {
  digitalWrite(PIN_LED_W, HIGH);
  tone(PIN_BUZZER, 1000, 60);
  String uid = toHex(c.uid, c.uidLen);
  Serial.println("Card UID: " + uid);
  uint8_t h[32];
  hashCard("UID", uid, h);
  bool known = isKnown(h);

  // Not a known tag: if it speaks ISO 14443-4, try it as a bank card.
  if (!known && (c.sak & 0x20)) {
    digitalWrite(PIN_LED_Y, HIGH);
    Serial.println("Trying bank card read, hold the card still...");
    String pan;
    if (emv::readPan(pan)) {
      Serial.println("Bank card ending " + pan.substring(pan.length() - 4));
      hashCard("PAN", pan, h);       // bank cards may change UID, the PAN does not
      known = isKnown(h);
    } else {
      Serial.println("Bank card read failed (or it is not a bank card).");
      if (enrollUntil) { Serial.println("Nothing added, try again."); deny(); return; }
    }
  }

  if (enrollUntil) enroll(h);
  else if (known) setLock(!unlocked);
  else deny();

  digitalWrite(PIN_LED_W, unlocked);
  digitalWrite(PIN_LED_Y, unlocked);
}

// Looks for the reader on every usable pin: its pull-ups hold SDA and SCL high.
bool scanAllPins() {
  static const int pins[] = {4, 5, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33};
  int high[18], n = 0;
  if (servoMoving) return false;
  Wire.end();
  for (int p : pins) if (p != PIN_SERVO) pinMode(p, INPUT_PULLDOWN);
  delay(10);
  Serial.print("Pin scan, held high by something:");
  for (int p : pins)
    if (p != PIN_SERVO && digitalRead(p)) { high[n++] = p; Serial.printf(" %d", p); }
  Serial.println(n ? "" : " none");
  bool found = false;
  for (int i = 0; i < n && n <= 6 && !found; i++)
    for (int j = 0; j < n && !found; j++)
      if (i != j && pn532::begin(high[i], high[j])) {
        int a = high[i], b = high[j];
        Serial.printf("READER FOUND: SDA wire is on GPIO %d, SCL wire is on GPIO %d\n", a, b);
        auto busy = [](int p) {
          return p == PIN_SERVO || p == PIN_LED_W || p == PIN_LED_Y || p == PIN_LED_G || p == PIN_BUZZER;
        };
        if (busy(a) || busy(b)) { Serial.println("Move it: that pin belongs to a LED, the buzzer or the servo."); Wire.end(); i = n; break; }
        found = true;
      }
  for (int p : {PIN_LED_W, PIN_LED_Y, PIN_LED_G, PIN_BUZZER}) pinMode(p, OUTPUT);
  digitalWrite(PIN_LED_W, unlocked);
  digitalWrite(PIN_LED_Y, unlocked);
  digitalWrite(PIN_LED_G, unlocked);
  return found;
}

void pollReader() {
  static uint32_t last = 0, retry = 0;
  static uint8_t misses = 2;          // card must leave before it counts again
  static uint8_t errors = 0;
  static uint32_t tries = 0;
  static int goodSda = -1, goodScl = -1;   // wiring that has worked since power-up
  static bool goodUart = false;

  if (!readerOk) {
    if (millis() - retry < 1500 && retry) return;
    retry = millis();
    tries++;
    // Once it has worked, only reconnect the same way. Probing other modes can
    // leave the reader stuck until its power is cut.
    if (goodSda >= 0) {
      readerOk = goodUart ? pn532::configure() : pn532::beginI2C(goodSda, goodScl);
      if (readerOk) Serial.println("PN532 reconnected.");
      else if (tries % 7 == 0) Serial.println("PN532 stopped answering: check its 4 wires, then re-plug USB.");
      return;
    }
    // Same at start-up: a few plain tries on the expected pins first.
    if (tries <= 3) {
      readerOk = pn532::beginI2C(PIN_SDA, PIN_SCL);
      if (readerOk) {
        goodSda = PIN_SDA; goodScl = PIN_SCL;
        Serial.println("PN532 ready. Tap a card.");
      }
      return;
    }
    // Configured pins first, then swapped wires, then the other wiring.
    static const int pairs[][2] = {{PIN_SDA, PIN_SCL}, {PIN_SCL, PIN_SDA},
                                   {14, 13}, {13, 14}, {21, 22}, {22, 21}};
    static int k = 0;
    int sda = pairs[k][0], scl = pairs[k][1];
    readerOk = pn532::begin(sda, scl);
    if (readerOk) {
      goodSda = sda; goodScl = scl; goodUart = pn532::uartMode;
      Serial.printf("PN532 ready on SDA=%d SCL=%d, %s mode. Tap a card.\n", sda, scl, pn532::uartMode ? "UART" : "I2C");
    } else {
      if (k == 0) Serial.println("PN532 not found: check wiring and switches (both OFF = UART, or 1 ON 2 OFF = I2C).");
      pn532::diagnose(sda, scl);
      k = (k + 1) % 6;
      if (k == 0 && scanAllPins()) {
        readerOk = true;
        Serial.println("PN532 ready. Tap a card.");
      }
    }
    return;
  }
  if (millis() - last < 200) return;
  last = millis();

  pn532::Card c;
  int r = pn532::poll(c);
  if (r < 0) {                        // ride out a single glitch
    if (++errors >= 3) { errors = 0; tries = 0; readerOk = false; Serial.println("PN532 lost, reconnecting..."); }
    return;
  }
  errors = 0;
  if (r == 0) { if (misses < 2) misses++; return; }
  if (misses >= 2) handleCard(c);
  misses = 0;
  pn532::release();
}

// ------------------------------------------------------------- HomeKit ---
struct DoorLock : Service::GarageDoorOpener {
  SpanCharacteristic *current, *target;
  bool shown = false;

  DoorLock() : Service::GarageDoorOpener() {
    current = new Characteristic::CurrentDoorState(1);   // 1 closed, 0 open
    target = new Characteristic::TargetDoorState(1);
    new Characteristic::ObstructionDetected(false);
  }
  boolean update() override {
    setLock(target->getNewVal() == 0);
    shown = unlocked;
    current->setVal(unlocked ? 0 : 1);
    return true;
  }
  void loop() override {             // reflect changes made by NFC or web
    if (shown != unlocked) {
      shown = unlocked;
      target->setVal(unlocked ? 0 : 1);
      current->setVal(unlocked ? 0 : 1);
    }
  }
};

// ----------------------------------------------------------------- web ---
void handleLockRequest(bool open) {
  static uint8_t fails = 0;
  static uint32_t blockedAt = 0;
  if (fails >= 5) {
    if (millis() - blockedAt < 30000) { server.send(429, "text/plain", "Too many tries"); return; }
    fails = 0;
  }
  String t = server.arg("token");
  bool ok = t.length() && (t == webPin || t == API_TOKEN);   // empty never matches
  if (!ok) {
    if (++fails >= 5) blockedAt = millis();
    server.send(401, "text/plain", "Unauthorized");
    return;
  }
  fails = 0;
  setLock(open);
  server.send(200, "application/json", "{\"status\":\"ok\"}");
}

void startWeb() {
  server.on("/", [] { server.send(200, "text/html", INDEX_HTML); });
  server.on("/status", [] {
    server.send(200, "application/json",
                unlocked ? "{\"status\":\"open\"}" : "{\"status\":\"locked\"}");
  });
  server.on("/open",   [] { handleLockRequest(true); });
  server.on("/unlock", [] { handleLockRequest(true); });
  server.on("/close",  [] { handleLockRequest(false); });
  server.on("/lock",   [] { handleLockRequest(false); });
  server.begin();
  webStarted = true;
  Serial.print("Dashboard: http://");
  Serial.print(WiFi.localIP());
  Serial.println(":8080");
}

// ------------------------------------------------------------ commands ---
void cmdAdd(const char *)    { enrollUntil = millis() + 15000; Serial.println("Tap the card to add (15 s)..."); }
void cmdList(const char *)   { Serial.printf("%d card(s) stored.\n", cardCount); }
void cmdErase(const char *)  { cardCount = 0; prefs.remove("list"); Serial.println("All cards erased."); }
void cmdServo(const char *) {
  for (int i = 0; i < 6; i++) {
    int deg = (i & 1) ? SERVO_LOCKED_DEG : SERVO_UNLOCKED_DEG;
    moveServo(deg);
    delay(100);
    unsigned long us = pulseIn(PIN_SERVO, HIGH, 50000);
    Serial.printf("Servo to %d deg, signal measured on GPIO %d: %lu us\n", deg, PIN_SERVO, us);
    delay(900);
  }
  moveServo(unlocked ? SERVO_UNLOCKED_DEG : SERVO_LOCKED_DEG);
}
void cmdPin(const char *buf) {          // buf is "p1234"
  String p = buf + 1;
  p.trim();
  if (p.length() < 4) { Serial.println("PIN needs at least 4 characters, e.g. @p1234"); return; }
  webPin = p;
  prefs.putString("pin", webPin);
  Serial.println("Web PIN saved.");
}
void cmdOpen(const char *)   { setLock(true); }
void cmdClose(const char *)  { setLock(false); }

// ---------------------------------------------------------------- main ---
void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED_W, OUTPUT);
  pinMode(PIN_LED_Y, OUTPUT);
  pinMode(PIN_LED_G, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  servoBegin();
  moveServo(SERVO_LOCKED_DEG);

  prefs.begin("cards", false);
  cardCount = prefs.getBytes("list", cards, sizeof(cards)) / 32;

  webPin = prefs.getString("pin", WEB_PIN);

  homeSpan.setControlPin(0);                    // BOOT button
#ifdef WIFI_SSID
  homeSpan.setWifiCredentials(WIFI_SSID, WIFI_PASSWORD);
#endif
  homeSpan.setPairingCode(HOMEKIT_CODE);
  homeSpan.begin(Category::GarageDoorOpeners, "NFC Door Lock");
  new SpanUserCommand('a', "- add a card", cmdAdd);
  new SpanUserCommand('l', "- count cards", cmdList);
  new SpanUserCommand('x', "- erase all cards", cmdErase);
  new SpanUserCommand('s', "- test the servo", cmdServo);
  new SpanUserCommand('p', "<pin> - set web PIN", cmdPin);
  new SpanUserCommand('o', "- unlock", cmdOpen);
  new SpanUserCommand('c', "- lock", cmdClose);

  new SpanAccessory();
    new Service::AccessoryInformation();
      new Characteristic::Identify();
    new DoorLock();
}

void loop() {
  homeSpan.poll();
  if (WiFi.status() == WL_CONNECTED) {
    if (!webStarted) startWeb();
    server.handleClient();
  }
  pollReader();

  if (servoMoving && millis() - servoStartedAt > SERVO_MOVE_MS) servoRelease();
  if (AUTO_LOCK_MS && unlocked && millis() - unlockedAt > AUTO_LOCK_MS) setLock(false);
  if (enrollUntil && millis() > enrollUntil) { enrollUntil = 0; Serial.println("Add cancelled."); }
}
