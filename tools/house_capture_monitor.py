#!/usr/bin/env python3
import argparse
import re
import time
from collections import defaultdict
from pathlib import Path

FRAME_RE = re.compile(r"MC OS v2 bits.*?\{64\}([0-9a-fA-F]{16})")


def read_frames(paths, house, channel):
    frames = []
    seen = set()
    for path in paths:
        text = path.read_text(errors="replace") if path.exists() else ""
        for payload in FRAME_RE.findall(text):
            payload = payload.lower()
            if payload in seen:
                continue
            seen.add(payload)
            data = bytes.fromhex(payload)
            if len(data) != 8:
                continue
            current_house = (data[3] & 0xF0) | (data[2] & 0x0F)
            current_channel = data[2] >> 4
            if current_house != house or current_channel != channel:
                continue
            temperature = (((data[5] >> 4) * 100) + ((data[4] & 0x0F) * 10) + (data[4] >> 4)) / 10
            if data[5] & 0x08:
                temperature = -temperature
            r12 = ((data[3] & 0x0F) << 8) | data[7]
            frames.append((round(temperature, 1), r12, payload))
    return frames


def render(paths, house, channel):
    frames = read_frames(paths, house, channel)
    by_temperature = defaultdict(list)
    for temperature, r12, payload in frames:
        by_temperature[temperature].append((r12, payload))
    latest = frames[-1] if frames else None
    validated = {temperature for temperature, values in by_temperature.items() if len(values) >= 2 and len({payload for _, payload in values}) == 1}
    temperatures = sorted(by_temperature)
    print("\033[2J\033[H", end="")
    print(f"House {house} · canal {channel} · captura activa")
    print("Logs: " + ", ".join(str(path) for path in paths))
    if latest:
        print(f"Última: {latest[0]:.1f} °C · R12 0x{latest[1]:03X} · tramas {len(frames)}")
    else:
        print("Sin tramas del sensor objetivo")
    if temperatures:
        print(f"Rango: {temperatures[0]:.1f}–{temperatures[-1]:.1f} °C · puntos {len(temperatures)} · validados {len(validated)}")
    print()
    print("Temp    Estado      Capturas  R12")
    print("-----   --------    --------  --------")
    for temperature in temperatures:
        values = by_temperature[temperature]
        r12_values = sorted({r12 for r12, _ in values})
        status = "VALIDADO" if temperature in validated else "pendiente"
        print(f"{temperature:5.1f}   {status:8}    {len(values):8}  {','.join(f'0x{x:03X}' for x in r12_values)}")
    print("\nCtrl-C para salir")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", action="append", default=None)
    parser.add_argument("--house", type=int, default=17)
    parser.add_argument("--channel", type=int, default=4)
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()
    paths = [Path(path) for path in (args.log or ["/tmp/opencode/house17_capture.log", "/tmp/opencode/house17_continuous.log"])]
    try:
        while True:
            render(paths, args.house, args.channel)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
