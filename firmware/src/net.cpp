#include "net.h"
#include "config.h"
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>

static volatile bool  s_connected      = false;
static unsigned long  s_lastReconnect  = 0;

static void onWifiEvent(WiFiEvent_t event) {
    // Pitfall 5: NEVER call WiFi.begin() / WiFi.disconnect() from this callback.
    // Set a flag only — main loop performs the reconnect.
    switch (event) {
        case ARDUINO_EVENT_WIFI_STA_GOT_IP:
            s_connected = true;
            break;
        case ARDUINO_EVENT_WIFI_STA_DISCONNECTED:
            s_connected = false;
            break;
        default:
            break;
    }
}

void netSetup() {
    WiFi.mode(WIFI_STA);
    WiFi.onEvent(onWifiEvent);
    WiFi.setAutoReconnect(false);   // We manage retries explicitly (FIRM-03)
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    s_lastReconnect = millis();
}

bool netIsConnected() { return s_connected; }

void netLoopReconnect() {
    // FIRM-03: re-attempt WiFi.begin() every WIFI_RETRY_INTERVAL when down
    if (!s_connected && (millis() - s_lastReconnect) > WIFI_RETRY_INTERVAL) {
        WiFi.disconnect(true);
        delay(50);
        WiFi.begin(WIFI_SSID, WIFI_PASS);
        s_lastReconnect = millis();
    }
}

bool netFetchLeds(uint8_t* buf, size_t expectedLen) {
    // Pitfall 1: Fly.io serves HTTPS. WiFiClientSecure + setInsecure() is the
    // accepted v1 approach for a personal device (no CA pinning).
    WiFiClientSecure client;
    client.setInsecure();

    HTTPClient http;
    http.setConnectTimeout(HTTP_CONNECT_TIMEOUT);
    http.setTimeout(HTTP_READ_TIMEOUT);
    if (!http.begin(client, API_URL)) return false;

    int code = http.GET();
    if (code != 200) {
        http.end();
        return false;
    }

    // Use getStreamPtr()->readBytes — getString() truncates on null bytes (Pattern 3)
    WiFiClient* stream = http.getStreamPtr();
    size_t got = 0;
    unsigned long deadline = millis() + HTTP_READ_TIMEOUT;
    while (got < expectedLen && millis() < deadline) {
        if (stream->available()) {
            int n = stream->readBytes(buf + got, expectedLen - got);
            if (n <= 0) break;
            got += n;
        } else {
            delay(1);
        }
    }
    http.end();
    return got == expectedLen;
}
