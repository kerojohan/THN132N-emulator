# Oregon Scientific THN132N - EC40 Emulator

**Emulador y estudio final del protocolo Oregon Scientific v2.1 para THN132N/EC40.**

Estado: implementación checksum/CRC8 validada contra 2.192 payloads EC40 válidos.

---

## 🎯 Què és aquest projecte?

Un generador per al protocol de sensors Oregon Scientific THN132N (ID: EC40), desenvolupat mitjançant reverse engineering complet del protocol amb >20,000 proves algorísmiques.

**Resultados finales**:
- ✅ Checksum Oregon v2.1 de `byte6` validado
- ✅ CRC8 de `byte7` validado: `init=0x4A`, polinomio `0x07`, `xorout=0x59`
- ✅ 2.192 payloads EC40 válidos comprobados; 4 lecturas corruptas excluidas
- ✅ Canales Oregon válidos: `1`, `2` y `4`
- ✅ `q=byte3&0x0F` tratado como estado explícito de la sesión/sensor
- ✅ Generador canónico: `tools/ec40_profile_generator.py`
- ⚠️ La aceptación en BAR206 debe validarse físicamente para cada perfil de `q`

---

## 🚀 Inici Ràpid

### Opció 1: Arduino/ESP32 (Recomanat)

```cpp
// Fitxer: firmware/esp32/oregon_transmitter_universal.ino
#define DEVICE_ID  255    // House Code (0-255)
#define CHANNEL    4      // Posició física 3 en THN132N/BAR206
#define ROLLING_CODE 0x2  // Rolling code (0,1,2,8)

// Compilar i pujar a ESP32
// Connectar DS18B20 al pin configurat
```

### Opció 2: Python

```python
from oregon_p_lut_complete import get_p

# Obtenir checksum P per temperatura i rolling code
p = get_p(temp_celsius=20.5, nib7=0x2)
```

---

## 📊 Descobriments Principals

### 1. Nibble 7: Rolling Code Variable

**Descobriment crític**: El que es pensava fix NO ho és!

```
Valors possibles: 0x0, 0x1, 0x2, 0x8
Comportament: Rolling code anti-replay o session ID
```

### 2. R1 i M: Fórmules Universals (100%)

```python
# Suma simple dels primers 12 nibbles
total_sum = sum(nibbles[0:12])  # Inclou nibble 7!
r1 = (total_sum & 0xFF) & 0xF
m = (total_sum & 0xFF) >> 4
```

### 3. P: Transformacions XOR Constants (100%)

```python
# Només necessitem 1 LUT base + 3 constants XOR (per variants de nib7 analitzades)
P(1) = P(0) XOR 0xB
P(2) = P(0) XOR 0x6
P(8) = P(2) XOR 0x7

# Reducció memòria: 2400 → 409 bytes (83%)
```

---

## 📁 Estructura del Projecte

```
├── docs/ 📚
│   ├── general/
│   │   ├── Documentació Final.md
│   │   ├── METODOLOGIA_DETALLADA.md          📖 Metodologia
│   │   └── Oregon_THN132N_Protocol_Analysis.md
│   └── easyeda/                            📐 PCB i esquemes
│
├── firmware/
│   ├── esp32/
│   │   └── oregon_transmitter_universal.ino  ⭐ GENERADOR ARDUINO
│   └── attiny/
│       └── attiny85THN132N_aht20.ino
│
├── analysis/
│   ├── ec40_capturas_merged.csv          📊 Dataset (2196 trames)
│   └── 04_universal_mp_analysis/
│       ├── Docs/ ⭐                        📚 DOCUMENTACIÓ TÈCNICA
│       │   ├── README.md                    Guia tècnica
│       │   ├── oregon_p_lut_complete.py     LUT funcional
│       │   ├── verification_table.md        Verificació
│       │   └── p_algorithm_tests.md         >20k proves
│       └── investigation_scripts/         🔬 Scripts proves
│
├── derivados/
│   └── oregonHA/                            🧪 Emissor Oregon validat
├── logs/
│   └── tuning_log.csv
├── README.md                               📖 Aquesta pàgina
└── ESTRUCTURA_PROYECTO.md                  🗺️ Mapa complet
```

---

## 📖 Documentació

### Documentació Principal (Carpeta docs/general/)
- **[docs/general/Documentació Final.md](docs/general/Documentació%20Final.md)** - Document final del projecte
- **[docs/general/METODOLOGIA_DETALLADA.md](docs/general/METODOLOGIA_DETALLADA.md)** - Metodologia científica completa
- **[docs/general/Oregon_THN132N_Protocol_Analysis.md](docs/general/Oregon_THN132N_Protocol_Analysis.md)** - Anàlisi protocol
- **[ESTRUCTURA_PROYECTO.md](ESTRUCTURA_PROYECTO.md)** - Mapa complet del projecte

### Documentació Tècnica
- **[README.md](analysis/04_universal_mp_analysis/Docs/README.md)** - Guia tècnica completa
- **[oregon_p_lut_complete.py](analysis/04_universal_mp_analysis/Docs/oregon_p_lut_complete.py)** - LUT Python funcional

### Verificació i Proves
- **[verification_table.md](analysis/04_universal_mp_analysis/Docs/verification_table.md)** - 2196 trames verificades
- **[p_algorithm_tests.md](analysis/04_universal_mp_analysis/Docs/p_algorithm_tests.md)** - >20,000 proves documentades

---

## 🔬 Metodologia

### Dataset final
- **`analysis/ec40_capturas_validated.csv`**: 2192 payloads EC40 válidos
- **House IDs y canales**: separados desde los campos del payload
- **Rango histórico**: -16,0 a 61,4 °C
- **Cuatro filas corruptas** excluidas del dataset canónico

### Proves Realitzades
- **CRC variants**: 512 proves (256 polinomis × 2 inits)
- **Checksums**: Fletcher, Adler, Luhn
- **Hash functions**: Multiplicatius, XOR shift
- **Combinacions**: >19,000 variants
- **TOTAL**: >20,000 proves documentades

### Resultados finales
- **Checksum byte6**: validado sobre el dataset limpio
- **CRC8 byte7**: validado sobre el dataset limpio
- **Payloads válidos**: 2192 de 2196 filas históricas
- **Generador canónico**: `tools/ec40_profile_generator.py`

---

## Payload EC40 final (16 nibbles)

```text
0..3  EC40
4     canal
5..6  House ID
7     q: estado/batería explícito
8..10 temperatura BCD
11    signo/flags
12..13 checksum byte6
14..15 CRC byte7
```

El generador final recibe `q` explícitamente; no lo trata como un valor calculable universalmente.

<!-- Historical payload documentation follows. -->

## Payload histórico (16 nibbles)

```
Pos  Nibble   Descripció
─────────────────────────────────────
0-3  EC40     ID del sensor
4    1-3      Channel
5-6  XX       House Code (LSN, MSN)
7    0,1,2,8  Rolling Code ⚠️ VARIABLE
8-10 XXX      Temperatura BCD
11   0/8      Flags (signe temp)
12   X        R1 (fórmula universal)
13   X        M (fórmula universal)
14   X        P (LUT + XOR transform)
15   X        Postamble
```

### Validació BAR206 canal físic 3

La posició física `3` del THN132N original no aparece como `3` en el payload EC40: `rtl_433` la decodifica como `channel=4` porque el nibble de canal usa valores `1`, `2`, `4`.

Captura del sensor original:

```text
raw=555555559995a5a6aaa65555a9a9aa5aaa5a666999
EC40=ec404ff88030359a
temp=30.8°C channel=4 id=255 r12=0x89A
```

Configuración validada en receptor BAR206:

```cpp
static uint8_t CHANNEL = 4;
static uint8_t DEVICE_ID = 255;
```

Para esta combinación se aplica `R12 ^= 0x9E1` antes de insertar R12 en el mensaje. La emulación se verificó con SDR/`rtl_433` como `Oregon-THN132N`, `channel=4`, `id=255`, SNR aproximado `19 dB`, y fue aceptada por la pantalla BAR206.

---

## 🛠️ Implementació

### Arduino/ESP32

**Hardware necessari**:
- ESP32 DevKit
- Sensor DS18B20 (lectura temperatura)
- Transmissor FS1000A (433 MHz)

**Pins**:
- DS18B20: GPIO 5
- FS1000A: GPIO 4

**Configuració**: Editar a `firmware/esp32/oregon_transmitter_universal.ino`
```cpp
static uint8_t CHANNEL    = 4;
static uint8_t DEVICE_ID  = 255;
static uint8_t ROLLING_CODE = 0x2;
```

### Python

El generador final usa el payload EC40 protocolario:

```bash
python3 tools/ec40_profile_generator.py \
  --house 247 --channel 1 --q 8 --temperature 20.5
```

`q` es el estado explícito de la trama. Las LUT M/P de `analysis/04_universal_mp_analysis/` son material histórico.

---

## Verificación final

| Métrica | Valor |
|---------|-------|
| Filas históricas | 2196 |
| Payloads válidos | 2192 |
| Payloads con checksum y CRC8 correctos | 2192/2192 |
| Payloads corruptos excluidos | 4 |

La validación se ejecuta con:

```bash
python3 tools/validate_ec40_dataset.py
python3 tools/ec40_profile_generator.py --validate --csv analysis/ec40_capturas_validated.csv
```

---

## 🤝 Contribucions

Aquest projecte és resultat de:
- 13 dies d'investigació
- >20,000 proves algorísmiques
- Reverse engineering exhaustiu
- Documentació científica completa

**Ús lliure** amb atribució. Si utilitzes aquest treball, referencia:
```
Oregon Scientific THN132N Universal Emulator
https://github.com/kerojohan/THN132N-emulator
```

---

## 📚 Referències

### Eines Utilitzades
- **rtl_433**: Decodificador SDR
- **Python 3.x**: Anàlisi de dades
- **Arduino IDE**: Implementació ESP32

### Protocol
- **Oregon Scientific v2.1**: Protocol base
- **THN132N**: Model específic (ID: EC40)
- **Freqüència**: 433.92 MHz (OOK)

---

## 📞 Contacte

**Repositori**: [GitHub - THN132N-emulator](https://github.com/kerojohan/THN132N-emulator)  
**Documentació**: Veure carpeta `docs/general/`

---

## 📝 Llicència

Investigació i implementació original.

---

**Estado**: Estudio EC40 finalizado
**Dataset canónico**: `analysis/ec40_capturas_validated.csv`
**Implementación**: `tools/ec40_profile_generator.py`
**Firmware estable**: submódulo `oregonHA`, commit `702108b`


---

⭐ **Si aquest projecte t'ha estat útil, dona-li una estrella!**
