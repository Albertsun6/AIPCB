#include <cassert>
#include <string>
#include "src/protocol.h"
int main() {
  LineReader r;
  auto line = [&](const std::string &s, const char *expected) {
    for (unsigned char ch : s) assert(r.feed(ch) == nullptr);
    assert(!strcmp(r.feed('\n'), expected));
  };
  line("PING\r","PONG R1");
  line("ECHO 8a39d", "8a39d");
  line("LED ON","OK ON");
  assert(r.lit);
  line("LED OFF" + std::string(31, 'x'),"ERR");
  line(std::string("LED OFF\0",8),"ERR");
  line("ECHO ", "ERR");
  assert(r.lit);
  line("LED OFF","OK OFF");
  assert(!r.lit);
  line("PING","PONG R1");
}
