#!/usr/bin/env python3
import csv
import sys
from pathlib import Path


def temperature(data):
    value = (((data[5] >> 4) * 100) + ((data[4] & 0x0F) * 10) + (data[4] >> 4)) / 10
    return -value if data[5] & 0x08 else value


def checksum_byte6(data):
    value = sum((byte >> 4) + (byte & 0x0F) for byte in data[:6]) & 0xFF
    return ((value & 0x0F) << 4) | (value >> 4)


def crc_byte7(temp_c, channel, q):
    integer = int(temp_c)
    decimal = int(round(abs(temp_c) * 10)) - abs(integer) * 10
    values = [
        ((channel & 0x0F) << 4) | q,
        (decimal << 4) | (abs(integer) % 10),
        ((abs(integer) // 10) << 4) | (0x08 if temp_c < 0 else 0),
    ]
    crc = 0x4A
    for value in values:
        crc ^= value
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    value = crc ^ 0x59
    return ((value << 4) & 0xF0) | ((value >> 4) & 0x0F)


def validate(input_path, output_path):
    valid = []
    rejected = []
    with input_path.open(newline="") as source:
        reader = csv.DictReader(source)
        for line, row in enumerate(reader, 2):
            try:
                data = bytes.fromhex(row["payload64_hex"])
                if len(data) != 8 or data[:2] != b"\xEC\x40":
                    raise ValueError("invalid EC40 payload")
                temp_c = temperature(data)
                channel = data[2] >> 4
                house = (data[3] & 0xF0) | (data[2] & 0x0F)
                q = data[3] & 0x0F
                expected6 = checksum_byte6(data)
                expected7 = crc_byte7(temp_c, channel, q)
                if data[6] != expected6 or data[7] != expected7:
                    raise ValueError(f"checksum/CRC mismatch: b6={data[6]:02X}/{expected6:02X} b7={data[7]:02X}/{expected7:02X}")
                row = dict(row)
                row.update({
                    "temperature_C": f"{temp_c:.1f}",
                    "channel": str(channel),
                    "house": str(house),
                    "b3_low": f"0x{q:X}",
                    "b7": f"0x{data[7]:02X}",
                    "R12": f"0x{((q << 8) | data[7]):03X}",
                })
                valid.append(row)
            except (KeyError, ValueError) as error:
                rejected.append((line, str(error), row.get("payload64_hex", "")))

    fields = ["timestamp", "raw168_hex", "payload64_hex", "temperature_C", "channel", "house", "b3_low", "b7", "R12", "source_file"]
    with output_path.open("w", newline="") as destination:
        writer = csv.DictWriter(destination, fieldnames=fields)
        writer.writeheader()
        writer.writerows({field: row.get(field, "") for field in fields} for row in valid)

    print(f"valid={len(valid)} rejected={len(rejected)} output={output_path}")
    for line, reason, payload in rejected:
        print(f"rejected line={line} payload={payload} reason={reason}")


if __name__ == "__main__":
    source = Path(sys.argv[1] if len(sys.argv) > 1 else "analysis/ec40_capturas_merged.csv")
    destination = Path(sys.argv[2] if len(sys.argv) > 2 else "analysis/ec40_capturas_validated.csv")
    validate(source, destination)
