#ifndef CONFIG_H
#define CONFIG_H

// --- Configuración Wi-Fi (Hotspot) ---
const char* WIFI_SSID     = "TU_WIFI";
const char* WIFI_PASSWORD = "TU_PASSWORD";

// --- Configuración Broker MQTT (Ubuntu Server) ---
const char* MQTT_BROKER   = "TU_IP_UBUNTU";  // Reemplaza por la IP actual de Ubuntu (hostname -I)
const int   MQTT_PORT     = 1883;
const char* MQTT_TOPIC    = "iot/dht11";
const char* DEVICE_ID     = "esp32-01";

// --- Definición de Pines ESP32 ---
const int PIN_DHT11       = 32;   // Sensor DHT11
const int PIN_LED_VERDE   = 23;  // LED Verde (Estado normal)
const int PIN_LED_ROJO    = 22;  // LED Rojo (Alerta > 30 °C)
const int PIN_BUZZER      = 25;  // Buzzer Activo (Alarma sonora)

// --- Parámetros de Control ---
const float UMBRAL_TEMP                = 30.0;
const unsigned long INTERVALO_LECTURA_MS = 5000; // 5 segundos

#endif