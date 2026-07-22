#!/usr/bin/env python3
"""Resolve o desafio SilentPlatter.

O console de firmware fica atras de um WebSocket. Como o Python padrao nao tem
cliente WebSocket, este script implementa o minimo necessario (handshake +
framing) usando apenas a stdlib. Por padrao roda em modo offline, reproduzindo
os setores ja capturados; com --live ele conversa com o servidor de verdade.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import socket
import struct
import time
from urllib.parse import urlparse


DEFAULT_URL = "ws://98.94.69.132:32450/ws"
OFFLINE_HEX_LBA0 = "46F6E6F647563686F6B78643274677432733000000000000000000000000000000000000"
OFFLINE_HEX_XOR = "F533D657C643471303E6F5D64337473327D7"


def swap_nibbles(hex_str, trim_at_nul=False):
    """Troca os nibbles de cada byte (o disco grava com eles invertidos)."""
    out = bytearray()
    for i in range(0, len(hex_str) - 1, 2):
        value = int(hex_str[i : i + 2], 16)
        swapped = ((value & 0x0F) << 4) | (value >> 4)
        if trim_at_nul and swapped == 0:
            break
        out.append(swapped)
    return out.decode("ascii", errors="replace")


def extract_segment(output):
    match = re.search(r"\[SEGMENT\]:\s*([0-9a-fA-F]+)", output)
    if not match:
        raise ValueError(f"saida sem segmento hexadecimal: {output}")
    return match.group(1)


class WebSocketClient:
    """Cliente WebSocket minimo (RFC 6455) so com a stdlib."""

    def __init__(self, url, timeout=10):
        parsed = urlparse(url)
        self.host = parsed.hostname
        self.port = parsed.port or 80
        self.path = parsed.path or "/"
        self.sock = socket.create_connection((self.host, self.port), timeout=timeout)
        self._handshake()

    def _handshake(self):
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        request = (
            f"GET {self.path} HTTP/1.1\r\n"
            f"Host: {self.host}:{self.port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(request.encode("ascii"))

        expected = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()
        ).decode("ascii")

        header = self._read_until(b"\r\n\r\n").decode("latin-1")
        if "101" not in header.split("\r\n", 1)[0] or expected not in header:
            raise ConnectionError("handshake WebSocket falhou")

    def _read_until(self, marker):
        buf = b""
        while marker not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("conexao fechada durante o handshake")
            buf += chunk
        return buf

    def _recv_exact(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("conexao fechada")
            buf += chunk
        return buf

    def send(self, text):
        payload = text.encode("utf-8")
        header = bytearray([0x81])  # FIN + opcode texto
        length = len(payload)
        if length < 126:
            header.append(0x80 | length)  # bit de mascara ligado
        elif length < 65536:
            header.append(0x80 | 126)
            header += struct.pack("!H", length)
        else:
            header.append(0x80 | 127)
            header += struct.pack("!Q", length)
        mask = os.urandom(4)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + mask + masked)

    def recv(self):
        first, second = self._recv_exact(2)
        opcode = first & 0x0F
        length = second & 0x7F
        if length == 126:
            length = struct.unpack("!H", self._recv_exact(2))[0]
        elif length == 127:
            length = struct.unpack("!Q", self._recv_exact(8))[0]
        payload = self._recv_exact(length) if length else b""
        if opcode == 0x8:  # close
            raise ConnectionError("servidor fechou a conexao")
        return payload.decode("utf-8", errors="replace")

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


def run_commands(url, commands, delay=0.9):
    """Envia uma sequencia de comandos e devolve a saida de cada um."""
    client = WebSocketClient(url)
    outputs = []
    try:
        for command in commands:
            time.sleep(delay)
            client.send(json.dumps({"cmd": command}))
            message = json.loads(client.recv())
            outputs.append(message.get("output", ""))
    finally:
        client.close()
    return outputs


def solve_live(url):
    first = run_commands(url, ["READ_LBA 0", "DECODE_RLL R0 R1", "DUMP_HEX R1"])
    xor = run_commands(
        url,
        [
            "READ_LBA 1",
            "DECODE_RLL R0 R1",
            "READ_LBA 50",
            "DECODE_RLL R0 R2",
            "XOR R1 R2 R3",
            "DUMP_HEX R3",
        ],
    )
    lba0_hex = extract_segment(first[-1])
    xor_hex = extract_segment(xor[-1])
    return swap_nibbles(lba0_hex, trim_at_nul=True) + swap_nibbles(xor_hex)


def solve_offline():
    return swap_nibbles(OFFLINE_HEX_LBA0, trim_at_nul=True) + swap_nibbles(OFFLINE_HEX_XOR)


def main():
    parser = argparse.ArgumentParser(description="Extrai a flag do desafio SilentPlatter.")
    parser.add_argument(
        "--url",
        default=DEFAULT_URL,
        help=f"endereco do WebSocket do console (padrao: {DEFAULT_URL})",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="conecta no servidor em vez de usar os setores ja capturados",
    )
    args = parser.parse_args()

    if not args.live:
        print(solve_offline())
        return

    try:
        print(solve_live(args.url))
    except (OSError, ValueError) as error:
        print(f"falha ao falar com o servidor ({error}); use o modo offline")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
