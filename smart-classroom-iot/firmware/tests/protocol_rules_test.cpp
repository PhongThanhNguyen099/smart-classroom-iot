#include <cassert>
#include "../common/ProtocolRules.h"
int main() {
  using namespace Classroom;
  assert(validId("Room-A"));assert(validId("room_b-control"));
  assert(!validId(nullptr));assert(!validId(""));assert(!validId("<script>"));
  assert(!validId("123456789012345678901234567890123"));
  assert(validCommandId("0123456789abcdef"));
  assert(!validCommandId("0123456789abcdeF"));
  assert(!validCommandId("short"));assert(!validCommandId(nullptr));
}
