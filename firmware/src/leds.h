#pragma once
#include <stdint.h>
#include <stddef.h>
void ledsSetup();
void ledsWrite(const uint8_t* buf, size_t len);
