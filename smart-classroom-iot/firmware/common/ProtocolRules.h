#pragma once
#include <cctype>
#include <cstring>
// Pure C++ rules can be built on a host, independently of Arduino/Wi-Fi headers.
namespace Classroom {
inline bool validId(const char *id) {
  if(!id || !*id || std::strlen(id)>32) return false;
  for(const char *p=id;*p;p++)
    if(!(std::isalnum(static_cast<unsigned char>(*p)) || *p=='-' || *p=='_')) return false;
  return true;
}
inline bool validCommandId(const char *id) {
  if(!id || std::strlen(id)!=16) return false;
  for(int i=0;i<16;i++) if(!((id[i]>='0' && id[i]<='9') || (id[i]>='a' && id[i]<='f'))) return false;
  return true;
}
}
