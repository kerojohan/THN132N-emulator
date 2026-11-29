#!/usr/bin/env python3
import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

FRAME_RE = re.compile(r"\{64\}([0-9a-fA-F]{16})")
VALID_CHANNELS = {1, 2, 4}


def decode_temperature(data):
    temperature = (((data[5] >> 4) * 100) + ((data[4] & 0x0F) * 10) + (data[4] >> 4)) / 10
    return -temperature if data[5] & 0x08 else temperature


def fields(payload):
    data = bytes.fromhex(payload)
    if len(data) != 8 or data[:2] != b"\xEC\x40":
        return None
    channel = data[2] >> 4
    if channel not in VALID_CHANNELS:
        return None
    house = (data[3] & 0xF0) | (data[2] & 0x0F)
    temperature = decode_temperature(data)
    q = data[3] & 0x0F
    r12 = (q << 8) | data[7]
    return house, channel, round(temperature, 1), q, r12


def load_payloads(paths):
    payloads = set()
    for path in paths:
        if path.suffix.lower() == ".csv":
            with path.open(newline="") as file:
                for row in csv.DictReader(file):
                    payload = row.get("payload64_hex")
                    if payload:
                        payloads.add(payload.lower())
        elif path.exists():
            payloads.update(x.lower() for x in FRAME_RE.findall(path.read_text(errors="replace")))
    return payloads


def checksum_byte6(payload):
    checksum = sum((value >> 4) + (value & 0x0F) for value in payload[:6]) & 0xFF
    return ((checksum & 0x0F) << 4) | (checksum >> 4)


def crc_byte7(channel, temperature, q):
    integer = int(temperature)
    decimal = int(round(abs(temperature) * 10)) - abs(integer) * 10
    if not 0 <= decimal <= 9:
        raise ValueError(f"Temperatura inválida: {temperature}")
    values = [
        ((channel & 0x0F) << 4) | (q & 0x0F),
        (decimal << 4) | (abs(integer) % 10),
        ((abs(integer) // 10) << 4) | (0x08 if temperature < 0 else 0),
    ]
    crc = 0x4A
    for value in values:
        crc ^= value
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    value = crc ^ 0x59
    return ((value << 4) & 0xF0) | ((value >> 4) & 0x0F)


def generate_payload(house, channel, temperature, q):
    if not 0 <= house <= 255:
        raise ValueError(f"House ID inválido: {house}")
    if channel not in VALID_CHANNELS:
        raise ValueError(f"Canal inválido: {channel}")
    if not 0 <= q <= 15:
        raise ValueError(f"Estado q inválido: {q}")
    if not -99.9 <= temperature <= 99.9:
        raise ValueError(f"Temperatura fuera de rango BCD: {temperature}")

    absolute = abs(temperature)
    scaled = int(round(absolute * 10))
    payload = bytearray(8)
    payload[0:2] = b"\xEC\x40"
    payload[2] = ((channel & 0x0F) << 4) | (house & 0x0F)
    payload[3] = (house & 0xF0) | (q & 0x0F)
    payload[4] = ((scaled % 10) << 4) | ((scaled // 10) % 10)
    payload[5] = (((scaled // 100) % 10) << 4) | (0x08 if temperature < 0 else 0)
    payload[6] = checksum_byte6(payload)
    payload[7] = crc_byte7(channel, temperature, q)
    return payload.hex(), ((q << 8) | payload[7])


def validate(paths):
    results = defaultdict(lambda: [0, 0, []])
    for payload in load_payloads(paths):
        decoded = fields(payload)
        if decoded is None:
            continue
        house, channel, temperature, q, _ = decoded
        generated, _ = generate_payload(house, channel, temperature, q)
        key = (house, channel, q)
        results[key][1] += 1
        if generated == payload:
            results[key][0] += 1
        elif len(results[key][2]) < 3:
            results[key][2].append((temperature, payload, generated))

    total_ok = sum(value[0] for value in results.values())
    total = sum(value[1] for value in results.values())
    print(f"exactas={total_ok}/{total} ({100 * total_ok / total:.2f}%)")
    for key in sorted(results, key=lambda value: (value[1], value[0], value[2])):
        ok, count, errors = results[key]
        print(f"{key}: {ok}/{count} ({100 * ok / count:.2f}%)")
        for error in errors:
            print(f"  {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--house", type=int)
    parser.add_argument("--channel", type=int)
    parser.add_argument("--q", type=int)
    parser.add_argument("--temperature", type=float)
    parser.add_argument("--csv", default="analysis/ec40_capturas_merged.csv")
    parser.add_argument("--log", action="append", default=[])
    parser.add_argument("--validate", action="store_true")
    args = parser.parse_args()
    paths = [Path(args.csv)] + [Path(path) for path in args.log]

    if args.validate:
        validate(paths)
        return
    if None in (args.house, args.channel, args.q, args.temperature):
        parser.error("para generar hace falta --house, --channel, --q y --temperature")
    payload, r12 = generate_payload(args.house, args.channel, args.temperature, args.q)
    print(f"payload={payload} r12=0x{r12:03X}")


if __name__ == "__main__":
    main()
