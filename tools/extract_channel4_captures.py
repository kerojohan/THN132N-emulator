#!/usr/bin/env python3
import csv
import re
from pathlib import Path

LOGS = [Path('/tmp/opencode/house17_capture.log'), Path('/tmp/opencode/house17_continuous.log')]
OUTPUT = Path(__file__).parent.parent / 'analysis' / 'ec40_canal4_house17_173.csv'
HEADER = ['timestamp', 'raw168_hex', 'payload64_hex', 'temperature_C', 'channel', 'house', 'b3_low', 'b7', 'R12', 'rolling_code', 'source_file']

rows = {}
for path in LOGS:
    if not path.exists():
        continue
    text = path.read_text(errors='replace')
    for payload in re.findall(r'\{64\}([0-9a-fA-F]{16})', text):
        payload = payload.lower()
        data = bytes.fromhex(payload)
        if len(data) != 8 or data[2] >> 4 != 4:
            continue
        house = (data[3] & 0xF0) | (data[2] & 0x0F)
        if house not in (17, 173):
            continue
        temperature = (((data[5] >> 4) * 100) + ((data[4] & 0x0F) * 10) + (data[4] >> 4)) / 10
        if data[5] & 0x08:
            temperature = -temperature
        r12 = ((data[3] & 0x0F) << 8) | data[7]
        rows[payload] = ['', '', payload, f'{temperature:.1f}', '4', str(house), f'0x{data[3] & 0x0F:X}', f'0x{data[7]:02X}', f'0x{r12:03X}', f'0x{data[1]:02X}', path.name]

OUTPUT.parent.mkdir(exist_ok=True)
with OUTPUT.open('w', newline='') as file:
    writer = csv.writer(file)
    writer.writerow(HEADER)
    writer.writerows(sorted(rows.values(), key=lambda row: (int(row[5]), float(row[3]), row[2])))

print(f'{OUTPUT}: {len(rows)} filas')
