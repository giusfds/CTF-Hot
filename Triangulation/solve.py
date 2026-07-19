#!/usr/bin/env python3
import argparse
import re
from pathlib import Path


PRINTABLE_START = 0x20
PRINTABLE_RANGE = 95
DEFAULT_LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
TARGET_USERS = {"guest_sync", "db_maintainer", "backup_runner", "root_internal"}


def extract_key(syslog_path):
    key_parts = []
    pattern = re.compile(
        r"T\d{2}:\d{2}:\d{2}\.(\d{3})\+00:00 .* Failed password for invalid user (\S+) from 10\.0\.0\.42 "
    )

    for line in syslog_path.read_text(encoding="utf-8").splitlines():
        match = pattern.search(line)
        if match and match.group(2) in TARGET_USERS:
            key_parts.append(match.group(1))

    if not key_parts:
        raise ValueError("nao encontrei eventos SSH correlacionados no syslog")
    return "".join(key_parts)


def extract_ciphertext(app_log_path):
    hex_values = re.findall(
        r"session_ctx:\s*0x([0-9a-fA-F]+)",
        app_log_path.read_text(encoding="utf-8"),
    )
    if not hex_values:
        raise ValueError("nao encontrei campos session_ctx no app.log")
    return bytes.fromhex("".join(hex_values)).decode("ascii")


def decode(ciphertext, key):
    shifts = [ord(char) - ord("0") for char in key]
    output = []
    for index, char in enumerate(ciphertext):
        decoded = ((ord(char) - PRINTABLE_START - shifts[index % len(shifts)]) % PRINTABLE_RANGE) + PRINTABLE_START
        output.append(chr(decoded))
    return "".join(output)


def main():
    parser = argparse.ArgumentParser(description="Correlaciona os logs e decodifica a flag.")
    parser.add_argument("--log-dir", type=Path, default=DEFAULT_LOG_DIR)
    args = parser.parse_args()

    key = extract_key(args.log_dir / "syslog.log")
    ciphertext = extract_ciphertext(args.log_dir / "app.log")
    flag = decode(ciphertext, key)

    print(f"chave: {key}")
    print(f"ciphertext: {ciphertext}")
    print(flag)


if __name__ == "__main__":
    main()
