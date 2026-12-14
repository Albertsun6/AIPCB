#ifdef NDEBUG
#error "The protocol tests require assertions"
#endif
#include <cassert>
#include <string>
#include "src/protocol.h"
int main() {
  LineReader r;
  auto check = [&](const std::string &request, const std::string &expected) {
    for (unsigned char ch : request) assert(!r.feed(ch));
    const char *line = r.feed('\n');
    assert(line && expected == line);
  };
  check("PING", "PONG R2");
  check("ECHO " + std::string(26,'a'), std::string(26,'a'));
  check("ECHO " + std::string(27,'a'), "ERR");
  check("ECHO " + std::string(25,'z') + "\r", std::string(25,'z'));
  check("ECHO " + std::string(26,'z') + "\r", "ERR");
  check("\r", "ERR");
  check("PI\rNG", "ERR");
  check("PING", "PONG R2");
}
