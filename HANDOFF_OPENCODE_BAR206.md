# Handoff para OpenCode: Oregon THN132N / BAR206

## Objetivo

Mantener el emisor final ESP32-WROOM + CC1101 compatible con el monitor Oregon BAR206. El perfil desplegado usa `id=247`, `channel=1`, `q=0x8`, dos tramas por ráfaga, una sola ráfaga por ciclo y periodo de 39 s.

El sensor original observado durante la comparación fue `id=64`, canal 1, con el mismo patrón temporal de dos tramas por emisión y aproximadamente 39 s entre emisiones.

La temperatura procede de:

```text
http://192.168.1.230:8080/
```

El endpoint devuelve un número plano, por ejemplo `17.7` o `23.4`.

## Hardware y red

Proyecto:

```text
/home/joan/Projectes/Domotica/OregonTHN132N
```

Firmware:

```text
/home/joan/Projectes/Domotica/OregonTHN132N/derivados/oregonHA
```

Emisor Oregon correcto:

```text
Hostname: oregon-http.local
IP habitual: 192.168.1.52
MAC observada: a0:b7:65:2c:06:28
OTA: puerto 3232
OTA password: configurar localmente; no versionar credenciales
```

No usar `192.168.1.73`: es `esp32-traster-lora-receiver`, otro ESP32 y otro proyecto.

Cableado CC1101:

```text
CC1101 VCC  -> ESP32 3V3
CC1101 GND  -> ESP32 GND
CC1101 SCK  -> GPIO18
CC1101 MISO -> GPIO19
CC1101 MOSI -> GPIO23
CC1101 CSN  -> GPIO5
CC1101 GDO0 -> GPIO4
CC1101 GDO2 -> sin conectar
```

Se añadieron condensadores de filtrado en la alimentación del CC1101. El SDR siguió detectando señal fuerte después de añadirlos, por lo que no asumir que bloquearon la RF sin medir alimentación y señal.

## Estado actual conocido

La configuración final de referencia contiene:

```cpp
RF_BACKEND = RF_BACKEND_CC1101;
OREGON_CHANNEL = 1;
OREGON_DEVICE_ID = 247;
OREGON_Q_STATE = 0x8;
OREGON_HIGH_US = 496;
OREGON_LOW_US = 480;
OREGON_GAP_US = 8714;
OREGON_FRAME_REPEATS = 2;
OREGON_SEND_BURSTS = 1;
OREGON_BURST_GAP_MS = 0;
OREGON_CONTINUOUS_PERIOD_MS = 39000;
CC1101_ASYNC_DATA_RATE_BPS = 2000;
CC1101_INVERT_DATA = true;
CC1101_PKTCTRL0_VALUE = 0x32;
CC1101_FREQ2_VALUE = 0x10;
CC1101_FREQ1_VALUE = 0xB0;
CC1101_FREQ0_VALUE = 0x71;
CC1101_RECOVER_EVERY_SENDS = 0;
AUTO_RESTART_HOURS = 0;
```

El firmware final calcula checksum/CRC8 EC40 y no aplica la corrección experimental `R12 ^= 0x9E1` del perfil antiguo.

La persistencia de fase usa `Preferences`/NVS con la clave `last_tx_ms`. No borrar la flash ni formatear NVS durante las pruebas.

## Historial del problema

1. La versión que consultaba Home Assistant funcionaba en el BAR206.
2. Se sustituyó Home Assistant por el endpoint HTTP plano. La fuente HTTP responde correctamente y el firmware conserva la última temperatura válida.
3. El CC1101 puede producir decodificaciones correctas en `rtl_433` aunque el BAR206 muestre `--`. Por tanto, `rtl_433` no basta como criterio de aceptación.
4. El BAR206 ha funcionado durante horas o días y después ha mostrado `--`, a veces coincidiendo con reinicios o pérdida/bloqueo del CC1101.
5. El reinicio automático periódico llegó a provocar pérdida de lectura; por eso el objetivo actual es `AUTO_RESTART_HOURS = 0`.
6. La recuperación suave del CC1101 se probó y se desactivó porque podía dejar el sistema en un estado peor; el objetivo actual es `CC1101_RECOVER_EVERY_SENDS = 0`.
7. El problema se agravó al cambiar durante distintas pruebas `id`, frecuencia, `HIGH`, `LOW`, `GAP`, número de ráfagas y persistencia de fase. No cambiar varios parámetros a la vez.
8. Se observó que la referencia original aceptada tenía 204 pulsos, mientras algunas capturas del emulador mostraban 200 pulsos. `rtl_433` decodifica ambas situaciones en algunos casos, pero el BAR206 puede ser más estricto.
9. La ráfaga única produce dos decodificaciones consecutivas por emisión. El periodo entre emisiones es aproximadamente 39 s.
10. La fase debe conservar el periodo de 39 s. La persistencia no debe cambiar la identidad, el payload ni los timings físicos.

## Referencia original documentada

La observación SDR del sensor original contiene:

```text
model=Oregon-THN132N
id=64
channel=1
temperatura observada=18.6–18.7 °C
patrón=dos tramas por emisión, periodo aproximado de 39 s
```

La documentación del proyecto está en:

```text
README.md
logs/raw_original_timing_final_20260829_202603.log
derivados/oregonHA/PLAN_TIMINGS_BAR206.md
.kilo/skills/original-bar206-timings/SKILL.md
.kilo/skills/oregon-bar206-finetuning/SKILL.md
```

El perfil final usa `channel=1`. No reutilizar las capturas históricas de `channel=4/id=255` como configuración de despliegue.

## Cómo medir la señal con SDR

No usar ganancia automática. La medición reproducible usa `19.2 dB`:

```bash
cd /home/joan/Projectes/Domotica/OregonTHN132N
mkdir -p logs/rf_check_$(date +%Y%m%d_%H%M%S)
```

Captura IQ de al menos 130 segundos, preferiblemente 180-230 segundos para varios slots:

```bash
rtl_sdr -f 433920000 -s 250000 -g 19.2 logs/rf_check_YYYYMMDD_HHMMSS/capture.cu8
```

Decodificación de la captura:

```bash
rtl_433 -R 12 \
  -r logs/rf_check_YYYYMMDD_HHMMSS/capture.cu8 \
  -s 250000 \
  -M time:iso \
  -M level \
  -F json > logs/rf_check_YYYYMMDD_HHMMSS/decodes.jsonl
```

Medición del script existente:

```bash
python3 derivados/oregonHA/measure_oregon_iq.py \
  logs/rf_check_YYYYMMDD_HHMMSS/capture.cu8
```

El criterio mínimo SDR es:

```text
model=Oregon-THN132N
id=247
channel=1
frecuencia aproximada 433.971-433.987 MHz
periodo entre emisiones aproximadamente 39 s
dos decodificaciones consecutivas por emisión
sin segunda ráfaga a +9 s
```

El comando directo en vivo también sirve para comprobar rápidamente que el emisor no está bloqueado:

```bash
rtl_433 -R 12 -M level -M time:iso \
  -f 433920000 -s 250k -g 19.2 -F json -T 300s
```

Para separar emisiones propias y evitar contar las repeticiones internas, filtrar `model`, `id`, `channel` y deduplicar por timestamp/temperatura. `rtl_433` puede producir varias líneas para la misma trama por las repeticiones del frame.

## Cómo medir pulsos y desviaciones

Usar la captura IQ, no solo el JSON de `rtl_433`. Analizar varios umbrales, normalmente 30, 50, 70, 90, 110 y 130. Una lectura válida debe mostrar grupos completos de unos 320-350 ms. Comparar:

```text
HIGH corto
HIGH largo
LOW corto
LOW largo
separación entre frames
número de pulsos
```

No ajustar usando una única medición con umbral bajo: el ruido genera grupos falsos de 100-200 pulsos y gaps absurdos. Si el número de pulsos cambia entre umbrales, registrar esa incertidumbre.

El perfil configurado no debe considerarse validado para BAR206 solo porque `rtl_433` decodifique. La validación final es que el monitor muestre temperatura durante horas, incluyendo después de una emisión y después de un reinicio controlado.

## OTA

El firmware final se encuentra en el repositorio remoto `oregonHA`, commit `31bf5c5`, referenciado por este proyecto en `derivados/oregonHA`.

## OTA y USB

Comprobar el objetivo antes de subir:

```bash
arduino-cli board list --format json
```

Debe aparecer:

```text
oregon-http at 192.168.1.52
board=esp32
port=3232
auth_upload=yes
```

Compilar limpiamente:

```bash
cd /home/joan/Projectes/Domotica/OregonTHN132N/derivados/oregonHA
arduino-cli compile --clean --fqbn esp32:esp32:esp32 --export-binaries .
```

Subir solo al Oregon correcto:

```bash
arduino-cli upload \
  -p 192.168.1.52 \
  --fqbn esp32:esp32:esp32 \
  --input-dir build/esp32.esp32.esp32 \
  --upload-field password=$OREGON_OTA_PASSWORD
```

Si la OTA falla con `Connection reset by peer`, esperar a que el ESP32 vuelva a anunciarse y repetir `arduino-cli board list --format json`. No subir a `192.168.1.73`.

## Reglas para continuar

1. No cambiar simultáneamente frecuencia, identidad, payload, timings y ráfagas.
2. No cambiar `OREGON_CHANNEL=1`, `OREGON_DEVICE_ID=247` ni `OREGON_Q_STATE=0x8` sin una prueba específica.
3. No reactivar `AUTO_RESTART_HOURS` ni `CC1101_RECOVER_EVERY_SENDS` durante el diagnóstico inicial.
4. Antes de cada cambio guardar captura IQ y JSON.
5. Después de cada cambio compilar, flashear al dispositivo correcto y capturar al menos tres slots.
6. Mantener `TEMPERATURE_URL` y verificar que devuelve HTTP 200 y un número.
7. Separar tres problemas: ausencia de RF, RF decodificable pero BAR206 rechazando, y pérdida de fase/cadencia después de reinicio.
8. Si el SDR decodifica pero el BAR206 está en `--`, comparar primero el número de pulsos y la trama completa contra la captura original; no asumir que es un problema de frecuencia.
9. Registrar boot count, reinicios, estado del CC1101, temperatura enviada, timestamp de emisión y resultado de `initRFBackend` por serie.
10. No afirmar que el BAR206 está arreglado solo con una captura de SDR de dos minutos.

## Prompt para OpenCode

```text
Trabaja en /home/joan/Projectes/Domotica/OregonTHN132N. Lee primero HANDOFF_OPENCODE_BAR206.md, README.md, derivados/oregonHA/config.h, derivados/oregonHA/oregonHA.ino, logs/raw_original_timing_final_20260829_202603.log, derivados/oregonHA/PLAN_TIMINGS_BAR206.md y las skills .kilo/skills/original-bar206-timings/SKILL.md y .kilo/skills/oregon-bar206-finetuning/SKILL.md.

Objetivo: mantener la temperatura visible en un Oregon BAR206. El perfil final usa `channel=1`, `id=247`, `q=0x8`, dos tramas por emisión, una sola ráfaga y periodo de 39 s. La temperatura viene de http://192.168.1.230:8080/ y el endpoint devuelve un número plano.

No uses 192.168.1.73: es otro ESP32. El Oregon correcto es oregon-http en 192.168.1.52, puerto OTA 3232. Antes de subir firmware ejecuta arduino-cli board list --format json y confirma que 192.168.1.52 aparece como board esp32 y auth_upload=yes.

Primero no cambies código. Captura la señal durante 180-230 s con ganancia fija:

rtl_sdr -f 433920000 -s 250000 -g 19.2 capture.cu8
rtl_433 -R 12 -r capture.cu8 -s 250000 -M time:iso -M level -F json > decodes.jsonl
python3 derivados/oregonHA/measure_oregon_iq.py capture.cu8

Resume solo las tramas Oregon-THN132N id=247 channel=1. Deduplica las dos repeticiones internas. Mide periodo entre emisiones, frecuencia, RSSI/SNR, duración total, número de pulsos y HIGH/LOW short/long en varios umbrales. No uses -g auto.

Compara la captura con la referencia original:
raw=555555559995a5a6aaa65555a9a9aa5aaa5a666999
EC40=ec404ff88030359a
id=247 channel=1 q=0x8 temperature=15.6°C

El perfil final usa CC1101 invert=true, PKTCTRL0=0x32, data rate 2000 bps, frecuencia nominal CC1101 0x10B071, HIGH=496 us, LOW=480 us, GAP=8714 us, 2 frames por ráfaga, 1 ráfaga por ciclo y periodo de 39000 ms. No cambies identidad, payload, frecuencia, ráfagas ni recuperación a la vez. El CC1101_RECOVER_EVERY_SENDS y AUTO_RESTART_HOURS deben permanecer en 0 mientras se aísla el fallo.

Hipótesis a comprobar, en este orden:
1. El CC1101 deja de transmitir o queda bloqueado después de horas/días.
2. El SDR decodifica, pero el BAR206 rechaza la forma de onda por número de pulsos o timing.
3. La doble ráfaga altera el estado del BAR206.
4. La fase cambia después de reinicios o de una actualización OTA.
5. Hay ruido o caída de alimentación del CC1101 tras añadir condensadores.

El hecho de que rtl_433 decodifique no demuestra que el BAR206 acepte la trama. La captura original aceptada tenía 204 pulsos; algunas capturas del emulador muestran 200. Investiga el generador de bits/pulsos y el backend RMT/CC1101 antes de tocar más parámetros.

Si modificas algo, cambia una sola variable o un único bloque lógico. Antes de cada modificación guarda la captura y el resultado. Compila con:
arduino-cli compile --clean --fqbn esp32:esp32:esp32 --export-binaries .
Sube únicamente a 192.168.1.52 con:
arduino-cli upload -p 192.168.1.52 --protocol network --fqbn esp32:esp32:esp32 --input-dir build/esp32.esp32.esp32 --upload-field password=$OREGON_OTA_PASSWORD

Tras cada carga captura al menos tres slots y documenta el resultado. Comprueba HTTP 200. Si OTA da Connection reset by peer, espera a que 192.168.1.52 vuelva a anunciarse y repite; no uses 192.168.1.73.

No borres NVS durante una OTA, no hagas reset del BAR206 y no des por solucionado el problema solo porque rtl_433 muestre datos. El perfil final está versionado en `oregonHA`, commit `31bf5c5`. Para cambios posteriores devuelve: causa probada, cambios exactos, comandos ejecutados, capturas/logs utilizados, desviaciones antes/después y estado de recepción real del BAR206.
```