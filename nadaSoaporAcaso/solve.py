#!/usr/bin/env python3
import argparse
import functools
import struct
from pathlib import Path


def bits_to_int(bits):
    return functools.reduce(lambda acc, bit: (acc << 1) | bit, bits, 0)


def lfsr(value):
    feedback = ((value >> 15) ^ (value >> 13) ^ (value >> 12) ^ (value >> 10)) & 1
    return ((value << 1) | feedback) & 0xFFFF


def indices(seed, count, mod):
    used = set()
    output = []
    value = seed

    for _ in range(count):
        value = lfsr(value)
        index = value % mod
        while index in used:
            value = lfsr(value)
            index = value % mod
        used.add(index)
        output.append(index)

    return output


def hamming74(block):
    corrected = list(block)
    p1, p2, d1, p3, d2, d3, d4 = corrected

    s1 = p1 ^ d1 ^ d2 ^ d4
    s2 = p2 ^ d1 ^ d3 ^ d4
    s4 = p3 ^ d2 ^ d3 ^ d4
    syndrome = s1 | (s2 << 1) | (s4 << 2)

    if syndrome:
        corrected[syndrome - 1] ^= 1

    return [corrected[2], corrected[4], corrected[5], corrected[6]]


def riff_chunks(path):
    data = path.read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError("arquivo nao parece ser um WAV RIFF")

    pos = 12
    chunks = {}
    while pos + 8 <= len(data):
        name = data[pos : pos + 4]
        size = struct.unpack_from("<I", data, pos + 4)[0]
        chunks[name] = data[pos + 8 : pos + 8 + size]
        pos += 8 + size + (size & 1)
    return chunks


def extract_message(path):
    chunks = riff_chunks(path)
    pcm = chunks[b"data"]
    samples = [struct.unpack_from("<h", pcm, offset)[0] for offset in range(0, len(pcm), 2)]

    header_idx = indices(0xBEEF, 16, len(samples))
    nibbles = bits_to_int([samples[index] & 1 for index in header_idx])

    payload_idx = indices(0xBEEF, 16 + nibbles * 7, len(samples))[16:]
    payload_bits = [samples[index] & 1 for index in payload_idx]

    decoded_bits = []
    for start in range(0, len(payload_bits), 7):
        decoded_bits.extend(hamming74(payload_bits[start : start + 7]))

    message = bytes(
        bits_to_int(decoded_bits[start : start + 8])
        for start in range(0, len(decoded_bits), 8)
    )
    return message.decode("ascii")


def main():
    parser = argparse.ArgumentParser(description="Extrai a mensagem LSB/Hamming do WAV.")
    parser.add_argument("wav", type=Path, nargs="?", default=Path("output.wav"))
    args = parser.parse_args()
    print(extract_message(args.wav))


if __name__ == "__main__":
    main()
