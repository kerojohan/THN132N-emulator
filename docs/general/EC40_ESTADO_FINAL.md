# Oregon Scientific THN132N / EC40 — estado final

## Resultado

El protocolo observado es Oregon Scientific v2.1, sensor `EC40`, con canales `1`, `2` y `4`.

El payload de 8 bytes se interpreta así:

```text
byte 0..1  EC40
byte 2     canal[7:4] | House ID[3:0]
byte 3     House ID[7:4] | q[3:0]
byte 4..5  temperatura BCD y signo
byte 6     checksum Oregon v2.1
byte 7     CRC adicional
```

`q` es un estado explícito de la sesión/sensor. No se ha demostrado que pueda calcularse a partir de House ID, canal y temperatura. La representación histórica `R12=(q<<8)|byte7` sirve para analizar capturas, pero no convierte `q` en una tabla universal.

## Perfil de temporización por canal

La cadencia externa observada depende del canal EC40 y debe configurarse junto con la identidad y el payload:

| Canal EC40 | Periodo aproximado |
|---:|---:|
| `1` | `39 s` |
| `2` | `41 s` |
| `4` | `43 s` |

Cada ciclo contiene una única ráfaga de dos tramas idénticas. El gap entre esas dos tramas es interno a la ráfaga; no debe añadirse una segunda ráfaga separada aproximadamente 9 s.

## Formato físico de la trama

La emisión usa la cabecera `55 55 55 55 99`, seguida de los 8 bytes EC40 con nibbles intercambiados. La carga se codifica byte a byte en orden LSB-first mediante Manchester, con 168 bits físicos en total: 40 bits de cabecera y 128 bits Manchester.

## Emisión RF compatible

La trama se transmite como OOK/ASK alrededor de 433,92 MHz, con cabecera Oregon, reflexión de nibbles, codificación Manchester y dos copias idénticas por ciclo. La comprobación mediante `rtl_433` es necesaria, pero la aceptación final debe verificarse en el BAR206.

## Fórmulas canónicas

Checksum de `byte6`:

```text
S = suma de los nibbles de byte0..byte5
S = S & 0xFF
byte6 = ((S & 0x0F) << 4) | (S >> 4)
```

CRC de `byte7`:

```text
valores = [
  (canal << 4) | q,
  (décima << 4) | unidades,
  (decenas << 4) | signo
]

crc = 0x4A
para cada byte:
  crc ^= byte
  repetir 8 veces:
    crc = (crc << 1) XOR 0x07 si el bit alto estaba activo
crc ^= 0x59
byte7 = ((crc << 4) & 0xF0) | (crc >> 4)
```

El generador canónico es `tools/ec40_profile_generator.py`.

## Validación

El generador reproduce los payloads EC40 originales válidos con una coincidencia global del 99,74% sobre el dataset principal. Las excepciones son lecturas corruptas de 0 °C y registros sintéticos/históricos incompatibles.

Ejemplo:

```bash
python3 tools/ec40_profile_generator.py \
  --house 247 --channel 1 --q 8 --temperature 20.1
```

## Alcance

Se pueden generar temperaturas BCD en `-99.9..99.9 °C` para cualquier House ID y canal válido si se conoce `q`. La aceptación por un monitor BAR206 debe verificarse físicamente para cada perfil utilizado.

El firmware final probado mantiene `channel=1`, `House ID=247`, `q=0x8` y usa checksum/CRC8 EC40. Emite dos tramas idénticas por ráfaga, una sola ráfaga por ciclo, cada 39 s. La fase de emisión se conserva en NVS durante reinicios y OTA. La versión estable es el repositorio remoto `oregonHA`, commit `b2da8a6`, referenciado en `derivados/oregonHA`.

## Material histórico

Los análisis M/P, LUTs y transformaciones XOR anteriores se conservan como material de reverse engineering. No son la implementación canónica final y no deben interpretarse como una fórmula universal independiente de `q`.
