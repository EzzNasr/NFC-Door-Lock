// Minimal PN532 driver for I2C and UART (HSU) mode, over the same four wires.
// No external library needed, and it can receive the long (>64 byte) replies that
// bank cards send.
//   I2C : switch 1 ON,  switch 2 OFF
//   UART: switch 1 OFF, switch 2 OFF  (reader SDA = TX, reader SCL = RX)
#pragma once
#include <Arduino.h>
#include <Wire.h>

namespace pn532 {

const uint8_t ADDR = 0x24;
inline bool uartMode = false;

inline bool waitReady(uint32_t timeoutMs) {
  uint32_t start = millis();
  while (millis() - start < timeoutMs) {
    if (Wire.requestFrom(ADDR, (uint8_t)1) == 1 && (Wire.read() & 1)) return true;
    delay(5);
  }
  return false;
}

inline int uartByte(uint32_t start, uint32_t timeoutMs) {
  while (!Serial2.available()) {
    if (millis() - start >= timeoutMs) return -1;
    delay(1);
  }
  return Serial2.read();
}

// Reads one frame into f as LEN, LCS, body... (an ACK gives 00 FF). Returns body length or -1.
inline int uartFrame(uint8_t *f, size_t max, uint32_t timeoutMs) {
  uint32_t start = millis();
  int prev = -1, c;
  while (true) {                                    // find the 00 FF start code
    if ((c = uartByte(start, timeoutMs)) < 0) return -1;
    if (prev == 0x00 && c == 0xFF) break;
    prev = c;
  }
  int len = uartByte(start, timeoutMs), lcs = uartByte(start, timeoutMs);
  if (len < 0 || lcs < 0) return -1;
  f[0] = len; f[1] = lcs;
  if (len == 0x00 && lcs == 0xFF) return 0;         // ACK
  if ((uint8_t)(len + lcs) != 0 || (size_t)len + 2 > max) return -1;
  for (int i = 0; i < len + 1; i++) {               // body + checksum
    if ((c = uartByte(start, timeoutMs)) < 0) return -1;
    if (i < len) f[2 + i] = c;
  }
  return len;
}

// Sends one command. Returns the number of reply bytes copied to `out`
// (the bytes after D5 <cmd+1>), or -1 on error.
inline int command(uint8_t cmd, const uint8_t *data, size_t len,
                   uint8_t *out, size_t outMax, uint32_t timeoutMs = 1000) {
  static uint8_t f[272];
  if (len > 250) return -1;
  size_t n = 0;
  uint8_t sum = 0xD4 + cmd;
  f[n++] = 0x00; f[n++] = 0x00; f[n++] = 0xFF;
  f[n++] = len + 2; f[n++] = (uint8_t)(~(len + 2) + 1);
  f[n++] = 0xD4; f[n++] = cmd;
  for (size_t i = 0; i < len; i++) { f[n++] = data[i]; sum += data[i]; }
  f[n++] = (uint8_t)(~sum + 1); f[n++] = 0x00;

  const uint8_t *body;                       // D5, cmd+1, payload...
  int flen;
  if (uartMode) {
    while (Serial2.available()) Serial2.read();
    Serial2.write(f, n);
    if (uartFrame(f, sizeof(f), 100) != 0) return -1;         // ACK
    flen = uartFrame(f, sizeof(f), timeoutMs);
    if (flen < 2) return -1;
    body = f + 2;
  } else {
    Wire.beginTransmission(ADDR);
    Wire.write(f, n);
    if (Wire.endTransmission() != 0) return -1;
    if (!waitReady(100)) return -1;                           // ACK
    Wire.requestFrom(ADDR, (uint8_t)7);
    while (Wire.available()) Wire.read();
    if (!waitReady(timeoutMs)) return -1;
    size_t got = Wire.requestFrom((uint16_t)ADDR, (size_t)sizeof(f), true);
    for (size_t i = 0; i < got; i++) f[i] = Wire.read();
    // f: status, 00, 00, FF, LEN, LCS, body...
    if (got < 8 || f[1] != 0x00 || f[2] != 0x00 || f[3] != 0xFF) return -1;
    if ((uint8_t)(f[4] + f[5]) != 0) return -1;
    flen = f[4];
    if (flen < 2 || (size_t)flen + 6 > got) return -1;
    body = f + 6;
  }
  if (body[0] != 0xD5 || body[1] != (uint8_t)(cmd + 1)) return -1;
  size_t payload = flen - 2;
  if (payload > outMax) payload = outMax;
  memcpy(out, body + 2, payload);
  return payload;
}

// SAMConfiguration must come first: it takes the chip out of its power-up mode.
inline bool configure() {
  uint8_t r[8];
  const uint8_t sam[] = {0x01, 0x14, 0x00};           // normal mode, no IRQ
  bool awake = false;
  for (int i = 0; i < 3 && !awake; i++) {
    if (uartMode) {                                   // UART wake-up preamble
      uint8_t wake[16] = {0x55, 0x55};
      Serial2.write(wake, sizeof(wake));
    }
    awake = command(0x14, sam, sizeof(sam), r, sizeof(r), 200) >= 0;
    if (!awake) delay(20);
  }
  if (!awake || command(0x02, nullptr, 0, r, sizeof(r)) < 4) return false;  // version
  const uint8_t retries[] = {0x05, 0xFF, 0x01, 0x02}; // give up quickly if no card
  return command(0x32, retries, sizeof(retries), r, sizeof(r)) >= 0;
}

// If the reader was cut off mid-transfer it may still hold SDA low: clock it free.
inline void freeBus(int sda, int scl) {
  pinMode(sda, INPUT_PULLUP);
  pinMode(scl, OUTPUT_OPEN_DRAIN);
  for (int i = 0; i < 18; i++) {
    digitalWrite(scl, i & 1);
    delay(1);
  }
  pinMode(scl, INPUT_PULLUP);
}

inline bool beginI2C(int sda, int scl) {
  Serial2.end();
  Wire.end();
  uartMode = false;
  freeBus(sda, scl);
  Wire.setBufferSize(300);
  Wire.begin(sda, scl, 100000);
  Wire.setTimeOut(100);
  delay(50);
  return configure();
}

// Tries I2C, then UART, on these two wires.
inline bool begin(int sda, int scl) {
  if (beginI2C(sda, scl)) return true;
  Wire.end();
  uartMode = true;
  Serial2.setRxBufferSize(512);
  Serial2.begin(115200, SERIAL_8N1, sda, scl);        // our RX = reader SDA/TX
  delay(20);
  if (configure()) return true;
  Serial2.end();
  uartMode = false;
  return false;
}

// Prints whether the wires reach a powered reader (its lines idle high).
inline void diagnose(int sda, int scl) {
  pinMode(sda, INPUT_PULLDOWN);
  pinMode(scl, INPUT_PULLDOWN);
  delay(5);
  Serial.printf("  SDA=%d SCL=%d: line levels %d/%d, no answer in I2C or UART mode\n",
                sda, scl, digitalRead(sda), digitalRead(scl));
}

struct Card { uint8_t uid[10]; uint8_t uidLen; uint8_t sak; };

// 1 = card found, 0 = no card, -1 = reader not answering
inline int poll(Card &c) {
  const uint8_t p[] = {0x01, 0x00};                 // one ISO14443A target
  uint8_t r[64];
  int n = command(0x4A, p, sizeof(p), r, sizeof(r), 500);
  if (n < 1) return -1;
  if (r[0] == 0 || n < 6) return 0;
  c.sak = r[4];
  c.uidLen = r[5];
  if (c.uidLen > sizeof(c.uid) || 6 + c.uidLen > n) return 0;
  memcpy(c.uid, r + 6, c.uidLen);
  return 1;
}

// Sends an APDU to the card. Returns response length without the 90 00, or -1.
inline int apdu(const uint8_t *cmd, size_t len, uint8_t *out, size_t outMax) {
  uint8_t tx[128], rx[260];
  if (len + 1 > sizeof(tx)) return -1;
  tx[0] = 0x01;
  memcpy(tx + 1, cmd, len);
  int n = command(0x40, tx, len + 1, rx, sizeof(rx));
  if (n < 3 || (rx[0] & 0x3F) != 0 || rx[n - 2] != 0x90 || rx[n - 1] != 0x00) return -1;
  size_t body = n - 3;
  if (body > outMax) return -1;
  memcpy(out, rx + 1, body);
  return body;
}

inline void release() {
  const uint8_t p[] = {0x00};
  uint8_t r[4];
  command(0x52, p, sizeof(p), r, sizeof(r), 200);
}

}  // namespace pn532
