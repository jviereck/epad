/* Saved drawings: on the microSD card if one is inserted at startup, else in the Teensy's own flash.
   Loading new firmware can erase the flash, a card keeps its files. */
#pragma once
#include <SD.h>
#include <LittleFS.h>
#include "sketch.h"

class Store {
  static constexpr const char *DIR = "/epad", *END = ".epd", *TEMP = "/epad/saving.tmp";
  LittleFS_Program flash; FS *fs = nullptr;
  static void path(char *out, size_t n, const char *name) { snprintf(out, n, "%s/%s%s", DIR, name, END); }
public:
  static const int NAME_MAX_LEN = 24;
  const char *where = "none";
  bool begin() {
    if (SD.begin(BUILTIN_SDCARD)) { fs = &SD; where = "card"; }
    else if (flash.begin(1024 * 1024)) { fs = &flash; where = "flash"; }
    if (fs && !fs->exists(DIR) && !fs->mkdir(DIR)) { fs = nullptr; where = "none"; }
    return fs;
  }
  bool exists(const char *name) { char p[48]; path(p, sizeof(p), name); return fs && fs->exists(p); }
  // Calls each(name) for every saved drawing.
  template <class Each> void list(Each each) {
    if (!fs) return;
    File d = fs->open(DIR);
    while (d) {
      File f = d.openNextFile(); if (!f) break;
      char name[64]; strlcpy(name, f.name(), sizeof(name)); f.close();
      char *e = strrchr(name, '.');
      if (e && !strcasecmp(e, END) && e != name && e - name <= NAME_MAX_LEN) { *e = 0; each(name); }
    }
    if (d) d.close();
  }
  // Writes a new file first and replaces the old one only when that is complete.
  bool save(const Sketch &s, const char *name) {
    if (!fs) return false;
    fs->remove(TEMP);
    File f = fs->open(TEMP, FILE_WRITE); if (!f) return false;
    uint8_t buf[512]; uint32_t n = 0, total = 0; bool ok = true;
    auto flush = [&]() { if (n && f.write(buf, n) != n) ok = false; total += n; n = 0; };
    s.save([&](uint8_t b) { buf[n++] = b; if (n == sizeof(buf)) flush(); });
    flush(); f.close();
    if (ok) { f = fs->open(TEMP, FILE_READ); ok = f && f.size() == total; if (f) f.close(); }
    char p[48]; path(p, sizeof(p), name);
    if (ok && fs->exists(p)) ok = fs->remove(p);
    return ok && fs->rename(TEMP, p);
  }
  // Unpacks a file next to the current drawing, see Sketch::startLoad().
  bool startLoad(Sketch &s, const char *name) {
    char p[48]; path(p, sizeof(p), name);
    File f = fs ? fs->open(p, FILE_READ) : File(); if (!f) return false;
    uint8_t buf[512]; int n = 0, i = 0;
    const bool ok = s.startLoad([&]() -> int { if (i == n) { n = f.read(buf, sizeof(buf)); i = 0; if (n <= 0) { n = 0; return -1; } } return buf[i++]; });
    f.close(); return ok;
  }
};
