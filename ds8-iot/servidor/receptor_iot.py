import json
import os
import sqlite3
import time
from datetime import datetime
import paho.mqtt.client as mqtt
import requests
from dotenv import load_dotenv

load_dotenv()

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "iot/dht11")
DB_PATH = os.getenv("DB_PATH", "lecturas_iot.db")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
UMBRAL_TEMP = float(os.getenv("UMBRAL_TEMP", 30.0))
COOLDOWN_SEG = int(os.getenv("COOLDOWN_ALERTA_SEG", 60))

ultima_alerta = 0


def inicializar_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lecturas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dispositivo TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            variable TEXT NOT NULL,
            valor REAL NOT NULL,
            unidad TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def guardar_lectura(dispositivo, timestamp, variable, valor, unidad):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO lecturas (dispositivo, timestamp, variable, valor, unidad) VALUES (?, ?, ?, ?, ?)",
        (dispositivo, timestamp, variable, valor, unidad),
    )
    conn.commit()
    conn.close()


def enviar_alerta_telegram(mensaje):
    global ultima_alerta
    ahora = time.time()
    if ahora - ultima_alerta < COOLDOWN_SEG:
        print("[INFO] Alerta omitida por cooldown activo.")
        return

    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("[WARN] Credenciales de Telegram no configuradas en .env")
        return

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": mensaje,
        "parse_mode": "Markdown",
    }
    try:
        resp = requests.post(url, json=payload, timeout=5)
        if resp.status_code == 200:
            ultima_alerta = ahora
            print("[ALERTA] Notificación enviada a Telegram.")
        else:
            print(f"[ERROR] Telegram respondió {resp.status_code}: {resp.text}")
    except Exception as e:
        print(f"[ERROR] Fallo al conectar con Telegram: {e}")


def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"[MQTT] Conectado al broker ({reason_code}). Suscrito a '{MQTT_TOPIC}'")
    client.subscribe(MQTT_TOPIC)


def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode("utf-8"))
        dispositivo = data.get("dispositivo", "esp32-01")
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if "temperatura" in data:
            temp = float(data["temperatura"])
            guardar_lectura(dispositivo, ts, "temperatura", temp, "°C")
            print(f"[{ts}] {dispositivo} -> Temperatura: {temp} °C")

            if temp >= UMBRAL_TEMP:
                texto = (
                    f"🚨 *ALERTA DE TEMPERATURA ALTA*\n"
                    f"• *Dispositivo:* `{dispositivo}`\n"
                    f"• *Valor actual:* *{temp} °C* (Umbral: {UMBRAL_TEMP} °C)\n"
                    f"• *Hora:* {ts}"
                )
                enviar_alerta_telegram(texto)

        if "humedad" in data:
            hum = float(data["humedad"])
            guardar_lectura(dispositivo, ts, "humedad", hum, "%")
            print(f"[{ts}] {dispositivo} -> Humedad: {hum} %")

    except Exception as e:
        print(f"[ERROR] Payload inválido ({msg.payload}): {e}")


if __name__ == "__main__":
    inicializar_db()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    print("[SISTEMA] Receptor IoT iniciado. Esperando lecturas...")
    client.loop_forever()
