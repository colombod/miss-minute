#pragma once
#include <cstdint>
namespace net {
bool init();
bool pair(const char *token);
bool configured();
bool ready();
const char *state();
bool start_setup(char *panel, unsigned len);
bool has_update();
void stop_setup();
int turn(int16_t *audio,unsigned samples,unsigned capacity);
}
