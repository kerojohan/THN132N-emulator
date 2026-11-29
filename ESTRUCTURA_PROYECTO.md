# Oregon Scientific THN132N - Estructura del Projecte

## 📁 Estructura Organitzada

```
Antigravity/
├── docs/ 📚 Documentació general
│   ├── general/
│   │   ├── Documentació Final.md
│   │   ├── METODOLOGIA_DETALLADA.md          📖 Metodologia científica
│   │   └── Oregon_THN132N_Protocol_Analysis.md
│   └── easyeda/                            📐 PCB i esquemes
│
├── firmware/
│   ├── esp32/                               🧪 Prototipos históricos
│   │   ├── oregon_transmitter_universal.ino
│   │   └── oregon_transmitter.ino
│   └── attiny/                              🧪 Firmware alternativo
│       ├── attiny85THN132N.ino
│       └── attiny85THN132N_aht20.ino
│
├── analysis/
│   ├── ec40_capturas_validated.csv       📊 Dataset canónico (2192 válidos)
│   ├── oregon_p_table_247.h              LUT empírica
│   │
│   └── 04_universal_mp_analysis/
│       ├── Docs/ ⭐ DOCUMENTACIÓ TÈCNICA
│       │   ├── README.md                 Guia tècnica
│       │   ├── oregon_p_lut_complete.py  LUT funcional
│       │   ├── verification_table.md     Verificació
│       │   ├── verification_table.csv    Dades verificació
│       │   └── p_algorithm_tests.md      >20k proves
│       │
│       └── investigation_scripts/        🔬 Scripts proves
│           └── README.md
│
├── README.md ⭐ INICI AQUÍ
├── derivados/
│   └── oregonHA/                            ⭐ Firmware final desplegado
├── logs/
│   └── tuning_log.csv
└── ESTRUCTURA_PROYECTO.md (aquest document)
```

## ⭐ ARCHIVOS CLAVE - EMPEZAR AQUÍ

### 1. Firmware desplegado (RECOMENDADO)
**`derivados/oregonHA/oregonHA.ino`**
- Perfil ESP32-WROOM + CC1101
- House ID 247, canal 1, `q=0x8`
- Dos tramas por ráfaga, una ráfaga por ciclo, periodo de 39 s
- OTA en `oregon-http.local` / `192.168.1.52`

Los sketches de `firmware/esp32/` son prototipos históricos de generación y no deben usarse para actualizar el emisor desplegado.

### 2. Documentación general
**`docs/general/`**
- `EC40_ESTADO_FINAL.md` - Especificación final y perfil desplegado
- `Documentació Final.md` - Investigación histórica M/P
- `METODOLOGIA_DETALLADA.md` - Metodología científica
- `Oregon_THN132N_Protocol_Analysis.md` - Análisis histórico

### 3. Material histórico de reverse engineering
**`analysis/04_universal_mp_analysis/Docs/`**
- `README.md` - Guía técnica histórica
- `oregon_p_lut_complete.py` - LUT histórica
- `verification_table.md/.csv` - Verificación de capturas
- `p_algorithm_tests.md` - Pruebas documentadas

Este material conserva el camino de investigación; la implementación canónica es `tools/ec40_profile_generator.py`.

### 4. Verificación
**`tools/validate_ec40_dataset.py`** y **`tools/ec40_profile_generator.py`**
- Validación checksum/CRC8 del dataset canónico
- Generación del payload EC40 final
- Verificación reproducible de 2192 payloads válidos

## 🔬 Arxius d'Investigació

Tots els scripts a `analysis/04_universal_mp_analysis/` són part del procés d'investigació:

### Scripts d'Anàlisi (NO necessaris per usar)
- `analyze_*.py` - Anàlisi de patrons
- `solve_*.py` - Proves d'algorismes (>20,000 variants)
- `test_*.py` - Tests de verificació
- `brute_force_*.py` - Cerca exhaustiva

Aquests scripts van ser necessaris per arribar a la solució però **NO cal executar-los** per utilitzar el generador final.

## Uso rápido

### Firmware final
1. Abre `derivados/oregonHA/` en Arduino CLI.
2. Compila con `esp32:esp32:esp32`.
3. Verifica que el objetivo OTA es `oregon-http` en `192.168.1.52`.
4. Usa la revisión publicada `31bf5c5` del firmware remoto `oregonHA`.

### Generador Python
```bash
python3 tools/ec40_profile_generator.py \
  --house 247 --channel 1 --q 8 --temperature 20.5
```

## 📊 Descobriments Clau

1. **Nibble 7**: Rolling code variable (0, 1, 2, 8) - NO fix com es pensava
2. **R1 i M**: Fórmula universal `sum(nibbles[0:12]) & 0xFF` - 100% precisió
3. **P**: Transformacions XOR constants:
   - P(1) = P(0) XOR 0xB
   - P(2) = P(0) XOR 0x6
   - P(8) = P(2) XOR 0x7

## 📝 Historial d'Investigació

Consulta `analysis/05_documentation/` per veure documents històrics del procés d'investigació.

## Soporte

- **Documentació tècnica**: `analysis/04_universal_mp_analysis/Docs/README.md`
- **Proves detallades**: `analysis/04_universal_mp_analysis/Docs/p_algorithm_tests.md`
- **Verificació**: `analysis/04_universal_mp_analysis/Docs/verification_table.md`

---

**Versión**: Perfil final 2026-11-29
**Firmware**: repositorio remoto `oregonHA`, commit `31bf5c5`, referenciado en `derivados/oregonHA`
**Perfil RF**: ID 247, canal 1, dos tramas por emisión, una ráfaga, 39 s
