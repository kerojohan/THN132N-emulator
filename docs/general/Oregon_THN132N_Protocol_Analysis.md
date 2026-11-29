# Análisis del Protocolo Oregon Scientific THN132N: Tablas M/P y House ID

**Fecha:** 02 de Diciembre de 2025
**Estado:** Archivo histórico; no es la configuración de despliegue. El modelo y el perfil final están en `EC40_ESTADO_FINAL.md` y `derivados/oregonHA/README.md`.

> Perfil final desplegado: House ID `247`, canal `1`, `q=0x8`, dos tramas por emisión, una sola ráfaga por ciclo y periodo de `39 s`. Las referencias a House ID `255` y canal `4` de este documento pertenecen a experimentos históricos.

## 1. Resumen Ejecutivo

El análisis histórico estudió tablas M/P y transformaciones XOR. Esas hipótesis no son la especificación final; la implementación final usa el checksum Oregon y el CRC8 EC40 documentados en `EC40_ESTADO_FINAL.md`.

En la práctica, el emulador genera tramas válidas para distintos House IDs y canales, verificadas con decodificación rtl_433 y aceptación por la consola BAR206.

Actualización experimental 2026-08-11: la posición física 3 del selector THN132N se codifica en EC40 como `channel=4` (valores válidos `1`, `2`, `4`). Se capturó el sensor original como `EC40=ec404ff88030359a`, `temp=30.8°C`, `channel=4`, `id=255`, `R12=0x89A`; la emulación BAR206 aceptada usa `DEVICE_ID=255`, `CHANNEL=4` y ajuste `R12 ^= 0x9E1`.

## 2. Estructura y algoritmo final

El payload EC40 tiene ocho bytes:

```text
byte 0..1  EC40
byte 2     canal[7:4] | House ID[3:0]
byte 3     House ID[7:4] | q[3:0]
byte 4..5  temperatura BCD y signo
byte 6     checksum Oregon v2.1
byte 7     CRC8 adicional
```

`q` es un estado explícito observado en la trama. No se ha demostrado que pueda derivarse de House ID, canal y temperatura; el generador lo recibe como parámetro.

El checksum es:

```text
S = sum(nibbles(byte0..byte5)) & 0xFF
byte6 = ((S & 0x0F) << 4) | (S >> 4)
```

El byte 7 usa CRC8 MSB-first:

```text
init=0x4A, polynomial=0x07, xorout=0x59
entrada=[(canal<<4)|q, (décima<<4)|unidades, (decenas<<4)|signo]
```

La implementación canónica está en `tools/ec40_profile_generator.py`. Las tablas M/P y las transformaciones XOR se conservan como material histórico del reverse engineering, no como algoritmo final universal.


## 3. Evidencia Experimental

Se analizaron 2,174 tramas capturadas de un mismo sensor físico reiniciado múltiples veces (generando distintos House IDs).

### Comparativa House 3 vs House 247
Al comparar tramas con la **misma temperatura exacta** (ej. 20.3°C) transmitidas bajo distintos House IDs:

| Parámetro | House ID 3 | House ID 247 | Resultado |
| :--- | :--- | :--- | :--- |
| **Temperatura** | 20.3°C | 20.3°C | Idéntica |
| **Valor R12** | `0x188` | `0x82B` | **DIFERENTE** ❌ |
| **Mensaje EC40** | `...189...` | `...889...` | Diferente |

Esto demuestra irrefutablemente que **R12 depende del House ID**, y por tanto debe derivarse de una base común.

## 4. Relación Matemática (Ingeniería Inversa)

Se ha identificado que las tablas se derivan de una "Tabla Base" (observada en House ID 3) mediante operaciones XOR.

### Tabla Base (House ID 3)
```python
P_BASE = [0x075, 0x000, 0x09F, 0x0EA, 0x0C0, 0x0B5, 0x02A, 0x05F, 0x01E, 0x06B]
```

### Derivación para House ID 247 (0xF7)
Se descubrió que la tabla para House 247 es la tabla base con una máscara XOR constante aplicada a todos los elementos.

**Fórmula:**
```python
P_247[d] = P_BASE[d] XOR 0x075
```
*Nota: Inicialmente parecía una permutación, pero se demostró que `P_BASE[d] XOR P_BASE[d+1]` es siempre `0x075`, lo que creaba la ilusión de un intercambio de pares.*

### Derivación para House ID 96 (0x60)
Este caso presenta un patrón más complejo (XOR alternado), lo que sugiere que la función de generación depende de los bits específicos del House ID.

## 5. Implicaciones Prácticas para la Emulación

### Mapeo del canal físico 3

En sensores THN132N/BAR206, el selector físico de canal usa el nibble Oregon `1`, `2`, `4`, no `1`, `2`, `3`. Por tanto, para reemplazar un sensor configurado en canal físico 3 hay que transmitir `channel=4`.

La captura validada del sensor original fue:

```text
raw=555555559995a5a6aaa65555a9a9aa5aaa5a666999
EC40=ec404ff88030359a
temp=30.8°C channel=4 id=255 r12=0x89A
```

La configuración que la BAR206 aceptó como reemplazo fue:

```cpp
CHANNEL = 4;
DEVICE_ID = 255;
R12 ^= 0x9E1;
```

El frame emitido por ESP32-C3/CC1101 se validó con `rtl_433` como `Oregon-THN132N`, `channel=4`, `id=255`, temperatura correcta y SNR aproximado de 19 dB.

### Estrategia histórica no desplegable
El procedimiento siguiente conserva el enfoque M/P investigado, pero no debe usarse para el firmware final. Para emular el sensor con el producto actual, usar `derivados/oregonHA/` y `docs/general/EC40_ESTADO_FINAL.md`.

1.  **Generar R12 a partir de la tabla base** y aplicar la **transformación XOR** correspondiente al House ID y nib7.
2.  **Validar** con rtl_433 y/o BAR206 al cambiar House ID y canal.
3.  **Mantener el esquema** P/M + XOR como base del generador universal.

```python
# Ejemplo de derivación (House 247)
HOUSE_CODE = 247
P_TABLE = [x ^ 0x075 for x in P_BASE]
# Resultado: [0x000, 0x075, 0x0EA, 0x09F, 0x0B5, 0x0C0, 0x05F, 0x02A, 0x06B, 0x01E]
```

## 6. Archivos Generados en el Proyecto

*   `analysis/04_utilities/oregon_parameters.py`: **Archivo Maestro**. Contiene las tablas base y la lógica para derivar la tabla correcta por House ID.
*   `analysis/05_documentation/tablas_M_P_por_sensor.md`: Documentación técnica con los valores hexadecimales crudos por sensor.
*   `analysis/02_table_analysis/recalc_M_P_per_sensor.py`: Herramienta para extraer tablas nuevas si se capturan datos de un nuevo House ID.

## 7. Conclusión Final

El protocolo Oregon Scientific v2.1 usa el House ID en el payload y un estado `q` explícito. El checksum y el CRC8 son reproducibles; no se afirma una fórmula universal para deducir `q` a partir del House ID.
