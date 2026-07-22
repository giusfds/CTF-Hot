#!/usr/bin/env python3
import argparse
import math
import struct
import wave
from pathlib import Path


FREQUENCIES = [
    495,
    980,
    1475,
    1960,
    2455,
    2939,
    3435,
    3919,
    4414,
    4899,
    5394,
    5879,
    6374,
    6858,
    7354,
    7838,
]


def read_mono_16bit_wav(path):
    with wave.open(str(path), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise ValueError("esperado WAV PCM mono de 16 bits")
        sample_rate = wav.getframerate()
        frames = wav.readframes(wav.getnframes())

    samples = struct.unpack("<" + "h" * (len(frames) // 2), frames)
    return sample_rate, samples


def goertzel_power(samples, sample_rate, frequency):
    omega = 2.0 * math.pi * frequency / sample_rate
    coeff = 2.0 * math.cos(omega)
    s_prev = 0.0
    s_prev2 = 0.0

    for sample in samples:
        s = sample + coeff * s_prev - s_prev2
        s_prev2 = s_prev
        s_prev = s

    return s_prev2 * s_prev2 + s_prev * s_prev - coeff * s_prev * s_prev2


def render_grid(sample_rate, samples, window_size, hop_size):
    rows = []
    for start in range(0, max(0, len(samples) - window_size + 1), hop_size):
        window = samples[start : start + window_size]
        rows.append([goertzel_power(window, sample_rate, freq) for freq in FREQUENCIES])

    if not rows:
        raise ValueError("audio curto demais para a janela escolhida")

    values = [math.log10(power + 1.0) for row in rows for power in row]
    low = min(values)
    high = max(values)
    span = high - low or 1.0

    normalized = []
    index = 0
    for _ in rows:
        normalized.append([])
        for _ in FREQUENCIES:
            normalized[-1].append(int(((values[index] - low) / span) * 255))
            index += 1
    return normalized


def write_pgm(path, grid, scale_x, scale_y):
    width = len(grid) * scale_x
    height = len(FREQUENCIES) * scale_y
    pixels = bytearray()

    for freq_index in reversed(range(len(FREQUENCIES))):
        line = bytearray()
        for column in grid:
            value = column[freq_index]
            line.extend([value] * scale_x)
        for _ in range(scale_y):
            pixels.extend(line)

    with open(path, "wb") as output:
        output.write(f"P5\n{width} {height}\n255\n".encode("ascii"))
        output.write(pixels)


def main():
    parser = argparse.ArgumentParser(
        description="Reconstrui a grade de frequencias do espectrograma da Musica Proibida."
    )
    parser.add_argument("wav", type=Path, help="caminho para alien_signal.wav")
    parser.add_argument("-o", "--output", type=Path, default=Path("spectrogram_grid.pgm"))
    parser.add_argument("--window-size", type=int, default=2048)
    parser.add_argument("--hop-size", type=int, default=512)
    parser.add_argument("--scale-x", type=int, default=3)
    parser.add_argument("--scale-y", type=int, default=24)
    args = parser.parse_args()

    sample_rate, samples = read_mono_16bit_wav(args.wav)
    grid = render_grid(sample_rate, samples, args.window_size, args.hop_size)
    write_pgm(args.output, grid, args.scale_x, args.scale_y)
    print(args.output)


if __name__ == "__main__":
    main()
