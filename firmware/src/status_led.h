#pragma once
enum LedMode { LED_SOLID, LED_SLOW, LED_FAST };
void statusLedSetup();
void statusLedSet(LedMode mode);
void statusLedTick();   // call from loop() every iteration
