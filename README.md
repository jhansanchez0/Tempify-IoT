# Tempify — Solución IoT de monitoreo con sensor digital ambiental y alertas en tiempo real

## 1. Historia del Proyecto

### ¿Qué es el proyecto?
**Tempify** es un sistema de monitoreo ambiental que integra tecnologías de Internet de las Cosas (IoT) basado en un microcontrolador **ESP32**, un sensor ambiental **DHT11** y un **zumbador activo**, conectado a un servidor local en **Ubuntu Server** que almacena históricos en **SQLite**, envía alertas instantáneas vía **Telegram** y despliega un panel web interactivo en **Streamlit**.

### ¿Qué problema o necesidad busca resolver?
En espacios donde trabajan múltiples dispositivos, como servidores y computadoras, la temperatura y la humedad del lugar sufren variaciones bruscas debido al calor que emanan los equipos en continuo funcionamiento. Estas condiciones ambientales normalmente no son supervisadas y, con el tiempo, los equipos se deterioran con mayor frecuencia. Este sistema automatiza la vigilancia continua y notifica de inmediato cuando se superan los límites seguros.

### ¿Quiénes son los usuarios?
* **Encargados de área / técnicos de soporte / Administradores:** Reciben las notificaciones críticas en su teléfono móvil mediante Telegram y consultan el historial desde el panel web.
* **Personal presente en el sitio:** Escucha la alarma sonora local (zumbador activo) cuando ocurre una anomalía térmica.

### Alcance y límites
* **Alcance:** Adquisición continua de temperatura (°C) y humedad relativa (%), activación automática de alarma sonora local por umbral, transmisión inalámbrica por MQTT, almacenamiento persistente en base de datos relacional local, envío de alertas por Telegram con control de frecuencia (*cooldown*) y visualización histórica accesible desde dispositivos móviles y PC en la red local.
* **Límites:** El sistema opera dentro de una red local aislada (LAN/Hotspot), no realiza control remoto bidireccional del actuador desde el panel y utiliza un sensor DHT11 diseñado para rangos ambientales interiores (0 °C a 50 °C).

### ¿Cómo la solución responde al problema?
La ESP32 mide las variables ambientales y dispara una alerta física inmediata en el sitio mediante el zumbador activo si la temperatura supera el umbral configurado (`30.0 °C`). Simultáneamente, publica los datos en formato JSON hacia un broker MQTT en Ubuntu Server, donde un servicio en Python registra cada lectura en SQLite para auditoría histórica en Streamlit y envía una alerta al bot de Telegram para una respuesta remota oportuna.


## 2. Arquitectura del sistema

![Diagrama del circuito Tempify](docs/diagrama_arquitectura.png)



## 3. Componentes del Hardware

### 3.1 Componentes del sistema y conexiones

|Componente      |Tipo |Función en el sistema|
|------------|-----|-----------|
|ESP32          |  Microcontrolador   | Procesamiento de lecturas, lógica de umbral conexión Wi-Fi MQTT        |
|DHT11 |   Sensor digital  |  Medición de temperatura y humedad relativa.    |
|Zumbador activo   |  Actuador sonoro  |   Alarma local al superar el umbral de temperatura    |

### 3.2 Conexiones del ESP32

| Pin del ESP32 | Componente | Función |
| :--- | :--- | :--- |
| `GPIO 32 (P32)` | DHT11 – OUT | Lectura digital de temperatura (°C) y humedad relativa (%) |
| `GPIO 23 (P23)` | LED verde (ánodo) | Indicador visual de temperatura normal |
| `GPIO 22 (P22)` | LED rojo (ánodo) | Indicador visual de temperatura elevada |
| `GPIO 25 (P25)` | Transistor S8050 (base) | Etapa de conmutación para activación del buzzer |
| `3V3` | DHT11 – positivo (`VCC`) | Alimentación de 3.3 V del sensor |
| `5V` | Buzzer activo – positivo | Alimentación de 5 V del buzzer |
| `GND` | DHT11, LEDs (cátodos) y S8050 (emisor) | Tierra común del circuito |

---

## 5. Diagrama de conexiones físicas
![Diagrama de conexiones](docs/diagrama_conexiones.png)

## 6. Protocolo de Comunicación

**Broker**: Eclipse Mosquitto ejecutándose en Ubuntu Server(userserver.local, puerto 1883).
**Topic de publicación**: iot/dht11

Formato de mensaje (Payload JSON)
```
{
        "dispositivo": "esp32-01",
        "temperatura": 29.5,
        "humedad": 68.8
} 
```

**Variables y unidades:** 

**Temperatura:** Grados Celsius 

**Humedad:** Porcentaje de humedad relativa

---

## 7. Estructura de la base de datos
El sistema utiliza SQLite3 (database/lecturas_iot.db) con la tabla lecturas estructuradas según los requisitos funcionales del proyecto. 

|Campo       |Tipo |Descripción|
|------------|-----|-----------|
|id          |  INTEGER PRIMARY KEY   | Identificador autoincremental del registro        |
|dispositivo |   TEXT  |  Identificador del nodo sensor    |
|timestamp   |  TEXT  |   Fecha y hora exacta de recepción    |
|variable    |  REAL  |   Magnitud medida (Temperatura o humedad)  |
|valor       |  TEXT   |  Valor numérico registrado  |
|unidad      |  TEXT  | Unidad de medida (°C o %)  |

## 8. Instalación y ejecución

### Requisitos previos

Ubuntu Server 24.04 LTS con mosquitto, avahi-daemon, python3-venv y sqlite3.

Python 3.10+ con las dependencias listadas en requirements.txt

**1. Configurar el servidor y variables de entorno**

```
git clone https://github.com/jhansanchez0/Tempify-IoT
cd ds8-iot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Editar .env con nano para agregar TELEGRAM_TOKEN, TELEGRAM_CHAT_ID y DB_PATH
```

**2. Iniciar servicios en Ubuntu Server**
```
sudo systemctl enable --now mosquitto avahi-daemon
sudo systemctl enable --now iot-receptor.service iot-panel.service
```

**3. Acceder al Panel de Control**
Desde cualquier dispositivo conectado a la misma red local (PC o teléfono móvil), abrir en el navegador
```
http://<IPDELSERVIDORUBUNTULOCAL>:8501 (cambiar el puerto si es necesario)
```

**4. Cargar firmware en la ESP32**
1. Editar esp32/config.h con el SSID y contraseña de la red Wi-Fi, la dirección del broker y los pines GPIO utilizados.
2. Subir los archivos de la carpeta esp32/(Tempify_ESP32.ino, config.h) a la placa mediante Arduino IDE o similar.

## 9. Estructura del Repositorio

```
ds8-iot/
├── esp32/               # Firmware en Arduino C++ para la ESP32
├── servidor/            # Servicio receptor MQTT, almacenamiento SQLite y alertas Telegram
├── dashboard/           # Aplicación web histórica en Streamlit
├── database/            # Base de datos SQLite con registros de prueba
├── docs/                # Diagrama de conexiones y arquitectura
├── .env.example         # Plantilla de variables de entorno (sin credenciales)
├── requirements.txt     # Dependencias de Python
└── README.md            # Documentación del proyecto
```
## 10. Materiales e Inventario Utilizado

| Equipo / Componente | Kit / Referencia | Cantidad |
| :--- | :--- | :---: |
| **ESP32** | hiBCTR kit | 1 |
| **Sensor DHT11** | SunFounder kit | 1 |
| **Protoboard (830 puntos)** | — | 1 |
| **Cables Dupont macho–macho** | Todoelec kit | 10 |
| **Cables Dupont macho–hembra** | Todoelec kit | 10 |
| **Zumbador activo** | SunFounder Raphael | 1 |
| **Resistencia de 1 kΩ** | SunFounder Raphael | 1 |
| **Resistencia de 10 kΩ** | SunFounder Raphael | 2 |
| **Transistor NPN S8050** | SunFounder Raphael | 1 |
| **LED verde** | — | 1 |
| **LED rojo** | — | 1 |
| **Resistencia de 220 Ω** | — | 2 |
| **Diodo 1N4007** | SunFounder | 1 |

## 11. Aportes de los integrantes

|Integrante  |Rol/Responsabilidades principales|
|------------|-----------|
|Jhan Sánchez          |  Configuración de infraestructura en Ubuntu server, implementación con API de Telegram, desarrollo del servicio receptor y panel histórico en Python, integración con SQLite, desarrollo de la documentación  |
|Steephen Lascano |  Diseño y montaje físico del circuito en protoboard (ESP32, sensor DHT11, zumbador activo), diagrama de conexiones y desarrollo del firmware en Arduino C++.   |
|Julián Castañeda   |  Idea del proyecto, encargado de la trazabilidad, contextualización y gestión de calidad, desarrollador de documentación.    |







