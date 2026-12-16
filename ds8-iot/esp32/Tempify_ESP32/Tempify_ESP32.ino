#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <ArduinoJson.h>
#include "config.h"

// Inicialización de objetos
DHT dht(PIN_DHT11, DHT11);
WiFiClient espClient;
PubSubClient mqttClient(espClient);

unsigned long ultimaLectura = 0;

void asegurarWiFi() {
  if (WiFi.status() == WL_CONNECTED) {
    return;
  }

  Serial.print("[WIFI] Conectando a ");
  Serial.println(WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int intentos = 0;
  while (WiFi.status() != WL_CONNECTED && intentos < 30) {
    delay(500);
    Serial.print(".");
    intentos++;
  }
  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("[WIFI] Conectado. IP de ESP32: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("[ERROR WIFI] No se pudo conectar al hotspot.");
  }
}

void asegurarMQTT() {
  if (mqttClient.connected()) {
    return;
  }

  mqttClient.setServer(MQTT_BROKER, MQTT_PORT);

  Serial.print("[MQTT] Conectando al broker ");
  Serial.print(MQTT_BROKER);
  Serial.println("...");

  if (mqttClient.connect(DEVICE_ID)) {
    Serial.println("[MQTT] Conectado exitosamente.");
  } else {
    Serial.print("[ERROR MQTT] Fallo de conexión, rc=");
    Serial.println(mqttClient.state());
  }
}

void actualizarActuadores(float temp) {
  if (temp >= UMBRAL_TEMP) {
    digitalWrite(PIN_LED_VERDE, LOW);
    digitalWrite(PIN_LED_ROJO, HIGH);
    digitalWrite(PIN_BUZZER, HIGH);
  } else {
    digitalWrite(PIN_LED_VERDE, HIGH);
    digitalWrite(PIN_LED_ROJO, LOW);
    digitalWrite(PIN_BUZZER, LOW);
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);

  // Configurar pines de salida y estado inicial seguro
  pinMode(PIN_LED_VERDE, OUTPUT);
  pinMode(PIN_LED_ROJO, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  digitalWrite(PIN_LED_VERDE, LOW);
  digitalWrite(PIN_LED_ROJO, LOW);
  digitalWrite(PIN_BUZZER, LOW);

  // Iniciar sensor DHT11
  dht.begin();
  delay(2000); // Estabilización inicial del sensor

  // Conexión inicial
  asegurarWiFi();
  if (WiFi.status() == WL_CONNECTED) {
    asegurarMQTT();
  }
}

void loop() {
  // Mantener conexiones vivas
  asegurarWiFi();
  if (WiFi.status() == WL_CONNECTED) {
    asegurarMQTT();
    mqttClient.loop();
  }

  unsigned long ahora = millis();
  if (ahora - ultimaLectura >= INTERVALO_LECTURA_MS) {
    ultimaLectura = ahora;

    // 1. Lectura del sensor DHT11
    float hum = dht.readHumidity();
    float temp = dht.readTemperature();

    if (isnan(hum) || isnan(temp)) {
      Serial.print("[ERROR DHT11] No se pudo leer el sensor en GPIO ");
      Serial.println(PIN_DHT11);
      return;
    }

    // 2. Actuación física local (LEDs + Buzzer)
    actualizarActuadores(temp);

    // 3. Construcción y publicación del JSON por MQTT
    if (mqttClient.connected()) {
      StaticJsonDocument<128> doc;
      doc["dispositivo"] = DEVICE_ID;
      doc["temperatura"] = round(temp * 10.0) / 10.0;
      doc["humedad"]     = round(hum * 10.0) / 10.0;

      char payload[128];
      serializeJson(doc, payload);

      if (mqttClient.publish(MQTT_TOPIC, payload)) {
        Serial.print("[OK] Publicado: ");
        Serial.println(payload);
      } else {
        Serial.println("[ERROR MQTT] Fallo al publicar el mensaje.");
      }
    }
  }
}