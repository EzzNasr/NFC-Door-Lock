// Reads the card number (PAN) of a contactless bank card, as in chapter 4 of the
// project document. No payment is made. The PAN is only ever hashed, never stored.
#pragma once
#include "pn532.h"

namespace emv {

// Depth-first BER-TLV search. Returns the value of `tag` or nullptr.
inline const uint8_t *find(const uint8_t *d, size_t len, uint16_t tag, size_t &outLen) {
  size_t i = 0;
  while (i < len) {
    if (d[i] == 0x00 || d[i] == 0xFF) { i++; continue; }
    uint8_t first = d[i];
    uint16_t t = d[i++];
    if ((first & 0x1F) == 0x1F) {
      if (i >= len) break;
      t = (t << 8) | d[i++];
      while (i < len && (d[i - 1] & 0x80)) i++;
    }
    if (i >= len) break;
    size_t l = d[i++];
    if (l == 0x81) { if (i >= len) break; l = d[i++]; }
    else if (l == 0x82) { if (i + 1 >= len) break; l = (d[i] << 8) | d[i + 1]; i += 2; }
    else if (l > 0x7F) break;
    if (i + l > len) break;
    if (t == tag) { outLen = l; return d + i; }
    if (first & 0x20) {
      const uint8_t *r = find(d + i, l, tag, outLen);
      if (r) return r;
    }
    i += l;
  }
  return nullptr;
}

inline bool panFrom(const uint8_t *d, size_t len, String &pan) {
  size_t l;
  const uint8_t *v = find(d, len, 0x5A, l);           // PAN
  if (!v) v = find(d, len, 0x57, l);                  // or Track 2 equivalent
  if (!v) return false;
  pan = "";
  for (size_t i = 0; i < l * 2; i++) {
    uint8_t nib = (i & 1) ? (v[i / 2] & 0x0F) : (v[i / 2] >> 4);
    if (nib > 9) break;                               // 'D' separator or 'F' padding
    pan += char('0' + nib);
  }
  return pan.length() >= 12;
}

inline int select(const uint8_t *name, uint8_t nameLen, uint8_t *out, size_t max) {
  uint8_t c[32] = {0x00, 0xA4, 0x04, 0x00, nameLen};
  if (nameLen > 16) return -1;
  memcpy(c + 5, name, nameLen);
  c[5 + nameLen] = 0x00;
  return pn532::apdu(c, 6 + nameLen, out, max);
}

inline bool readPan(String &pan) {
  static uint8_t r[256];
  uint8_t aid[16];
  size_t l;
  const char *ppse = "2PAY.SYS.DDF01";
  int n = select((const uint8_t *)ppse, strlen(ppse), r, sizeof(r));
  if (n < 0) return false;
  const uint8_t *v = find(r, n, 0x4F, l);             // application ID
  if (!v || l > sizeof(aid)) return false;
  uint8_t aidLen = l;
  memcpy(aid, v, aidLen);
  n = select(aid, aidLen, r, sizeof(r));
  if (n < 0) return false;

  // Build GET PROCESSING OPTIONS from the card's PDOL (the data it asks for).
  uint8_t gpo[120] = {0x80, 0xA8, 0x00, 0x00, 0x00, 0x83, 0x00};
  size_t dl = 0;
  const uint8_t *pdol = find(r, n, 0x9F38, l);
  for (size_t i = 0; pdol && i < l;) {
    uint16_t t = pdol[i++];
    if ((t & 0x1F) == 0x1F && i < l) t = (t << 8) | pdol[i++];
    if (i >= l) break;
    uint8_t want = pdol[i++];
    if (7 + dl + want + 1 > sizeof(gpo)) return false;
    uint8_t *p = gpo + 7 + dl;
    memset(p, 0, want);
    if (t == 0x9F66 && want >= 1) p[0] = 0x36;                          // terminal capabilities
    if (t == 0x9F1A && want == 2) { p[0] = 0x08; p[1] = 0x18; }         // country: Egypt
    if (t == 0x5F2A && want == 2) { p[0] = 0x08; p[1] = 0x18; }         // currency: EGP
    if (t == 0x9F37) for (uint8_t k = 0; k < want; k++) p[k] = esp_random();
    dl += want;
  }
  gpo[4] = dl + 2;
  gpo[6] = dl;
  gpo[7 + dl] = 0x00;
  n = pn532::apdu(gpo, 8 + dl, r, sizeof(r));
  if (n < 0) return false;
  if (panFrom(r, n, pan)) return true;

  // Otherwise read the records listed in the Application File Locator.
  uint8_t afl[64];
  size_t aflLen = 0;
  if ((v = find(r, n, 0x94, l))) { aflLen = l; }
  else if ((v = find(r, n, 0x80, l)) && l > 2) { v += 2; aflLen = l - 2; }
  if (!aflLen || aflLen > sizeof(afl)) return false;
  memcpy(afl, v, aflLen);
  for (size_t i = 0; i + 3 < aflLen; i += 4) {
    for (int rec = afl[i + 1]; rec <= afl[i + 2]; rec++) {
      uint8_t c[] = {0x00, 0xB2, (uint8_t)rec, (uint8_t)((afl[i] & 0xF8) | 0x04), 0x00};
      n = pn532::apdu(c, sizeof(c), r, sizeof(r));
      if (n > 0 && panFrom(r, n, pan)) return true;
    }
  }
  return false;
}

}  // namespace emv
