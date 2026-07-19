#!/usr/bin/env python3
import argparse
import base64
import re
from pathlib import Path


DEFAULT_HEX = "41386340284643657271446750714d4628493c673f5351562f4660285f4745634f2159314c746e"


def read_hex(path):
    text = path.read_text(encoding="utf-8")
    match = re.search(r"[0-9a-fA-F]{20,}", text)
    if not match:
        raise ValueError("nao encontrei uma string hexadecimal longa no arquivo")
    return match.group(0)


def decode_flag(hex_text):
    ascii85 = bytes.fromhex(hex_text)
    return base64.a85decode(ascii85).decode("ascii")


def main():
    parser = argparse.ArgumentParser(description="Decodifica as camadas hex + ASCII85 do Sotaque Dev.")
    parser.add_argument("source", type=Path, nargs="?", help="arquivo contendo a string hex, ex: sotaquedev.py")
    parser.add_argument("--hex", dest="hex_text", default=None, help="string hexadecimal para decodificar")
    args = parser.parse_args()

    hex_text = args.hex_text or (read_hex(args.source) if args.source else DEFAULT_HEX)
    print(decode_flag(hex_text))


if __name__ == "__main__":
    main()
