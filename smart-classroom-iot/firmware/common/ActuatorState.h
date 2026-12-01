#pragma once
// In a header so Arduino's generated function prototypes can see the type.
enum class CommandKind { Led, Fan, Mode, Rgb };
struct CachedAck {
  char id[17];
  bool led,fan,automatic,success;
  uint8_t rgb[3];
  CommandKind kind;
};
