#pragma once
#include <stdint.h>
#include <stddef.h>
void netSetup();
void netLoopReconnect();             // call every loop() iteration
bool netIsConnected();
bool netFetchLeds(uint8_t* buf, size_t expectedLen);
