#pragma once
#include <string.h>

struct LineReader {
  char buf[32] = {};
  unsigned count = 0;
  bool invalid = false, lit = false;

  const char *feed(int c) {
    if (c != '\n') {
      if (count == sizeof(buf)-1 || c < 1 || c > 127) invalid = true;
      else buf[count++] = char(c);
      return nullptr;
    }
    if (count && buf[count-1] == '\r') --count;
    buf[count] = 0;
    count = 0;
    if (invalid) { invalid = false; return "ERR"; }
    if (!strcmp(buf, "PING")) return "PONG R2";
    if (!strcmp(buf, "LED ON")) { lit = true; return "OK ON"; }
    if (!strcmp(buf, "LED OFF")) { lit = false; return "OK OFF"; }
    if (!strncmp(buf, "ECHO ", 5) && buf[5]) return buf + 5;
    return "ERR";
  }
};
