#!/usr/bin/env python3
import argparse
import base64
import ipaddress
import re
import struct
from pathlib import Path


DEFAULT_CHALLENGE_DIR = Path(__file__).resolve().parent
DEFAULT_PCAP = DEFAULT_CHALLENGE_DIR / "crazycorp.pcap"
DEFAULT_CERT = DEFAULT_CHALLENGE_DIR / "artifacts" / "suspicious_cert.pem"

C2_IP = "203.0.113.42"
ROGUE_DNS_IP = "198.51.100.53"
EXFIL_DNS_SUFFIX = ["exfil", "update-service", "shadow-cdn", "net"]
ICMP_XOR_KEY = 0x42


def iter_pcap(path):
    with path.open("rb") as handle:
        header = handle.read(24)
        if len(header) != 24:
            raise ValueError("PCAP incompleto")

        magic = header[:4]
        if magic == b"\xd4\xc3\xb2\xa1":
            endian = "<"
        elif magic == b"\xa1\xb2\xc3\xd4":
            endian = ">"
        else:
            raise ValueError(f"formato PCAP nao suportado: magic={magic.hex()}")

        packet_header = struct.Struct(endian + "IIII")
        while True:
            raw_header = handle.read(packet_header.size)
            if not raw_header:
                break
            if len(raw_header) != packet_header.size:
                raise ValueError("cabecalho de pacote incompleto")

            ts_sec, ts_usec, included_len, _original_len = packet_header.unpack(raw_header)
            packet = handle.read(included_len)
            if len(packet) != included_len:
                raise ValueError("pacote truncado")
            yield ts_sec + (ts_usec / 1_000_000), packet


def ip_to_str(raw):
    return str(ipaddress.ip_address(raw))


def parse_ipv4(packet):
    if len(packet) < 34:
        return None
    ethertype = struct.unpack("!H", packet[12:14])[0]
    if ethertype != 0x0800:
        return None

    ip_start = 14
    version_ihl = packet[ip_start]
    if version_ihl >> 4 != 4:
        return None

    ihl = (version_ihl & 0x0F) * 4
    total_len = struct.unpack("!H", packet[ip_start + 2 : ip_start + 4])[0]
    proto = packet[ip_start + 9]
    src = ip_to_str(packet[ip_start + 12 : ip_start + 16])
    dst = ip_to_str(packet[ip_start + 16 : ip_start + 20])
    payload = packet[ip_start + ihl : ip_start + total_len]
    return proto, src, dst, payload


def parse_tcp(payload):
    if len(payload) < 20:
        return None
    src_port, dst_port = struct.unpack("!HH", payload[:4])
    data_offset = (payload[12] >> 4) * 4
    if len(payload) < data_offset:
        return None
    return src_port, dst_port, payload[data_offset:]


def parse_udp(payload):
    if len(payload) < 8:
        return None
    src_port, dst_port, length = struct.unpack("!HHH", payload[:6])
    return src_port, dst_port, payload[8:length]


def parse_dns_qname(payload):
    if len(payload) < 12:
        return []

    labels = []
    offset = 12
    while offset < len(payload):
        label_len = payload[offset]
        offset += 1
        if label_len == 0:
            break
        if label_len & 0xC0:
            break
        label = payload[offset : offset + label_len].decode("ascii", errors="ignore")
        labels.append(label)
        offset += label_len
    return labels


def find_header(payload, header_name):
    text = payload.decode("latin1", errors="ignore")
    pattern = re.compile(rf"^{re.escape(header_name)}:\s*(.+)$", re.MULTILINE | re.IGNORECASE)
    match = pattern.search(text)
    return match.group(1).strip() if match else None


def extract_from_pcap(path):
    dns_chunks = []
    icmp_chunks = []
    http_chunks = []
    smb_chunks = []

    for timestamp, packet in iter_pcap(path):
        parsed = parse_ipv4(packet)
        if parsed is None:
            continue

        proto, src, dst, ip_payload = parsed

        if proto == 17:
            udp = parse_udp(ip_payload)
            if not udp:
                continue
            _src_port, dst_port, udp_payload = udp
            labels = parse_dns_qname(udp_payload)
            if dst == ROGUE_DNS_IP and dst_port == 53 and labels[1:] == EXFIL_DNS_SUFFIX:
                dns_chunks.append((timestamp, labels[0]))

        elif proto == 1:
            if src != "192.168.50.101" or dst != C2_IP or len(ip_payload) < 8:
                continue
            icmp_type, _code, _checksum, icmp_id, _seq = struct.unpack("!BBHHH", ip_payload[:8])
            if icmp_type != 8 or icmp_id != 0xDEAD:
                continue
            encoded = ip_payload[8:].split(b"\x00", 1)[0]
            decoded = bytes(byte ^ ICMP_XOR_KEY for byte in encoded).decode("ascii")
            icmp_chunks.append((timestamp, decoded))

        elif proto == 6:
            tcp = parse_tcp(ip_payload)
            if not tcp:
                continue
            src_port, dst_port, tcp_payload = tcp
            if not tcp_payload:
                continue

            if dst == C2_IP and dst_port == 443 and b"telemetry-api.shadow-cdn.net" in tcp_payload:
                request_id = find_header(tcp_payload, "X-Request-ID")
                if request_id:
                    http_chunks.append((timestamp, bytes.fromhex(request_id).decode("ascii")))

            if dst == C2_IP and dst_port == 445 and src_port == 8742 and b"Data:" in tcp_payload:
                text = tcp_payload.decode("latin1", errors="ignore")
                match = re.search(r"^Data:\s*(.+)$", text, re.MULTILINE)
                if match:
                    smb_chunks.append((timestamp, match.group(1).strip()))

    dns_b64 = "".join(chunk for _timestamp, chunk in sorted(dns_chunks))
    dns_part = base64.b64decode(dns_b64).decode("ascii")
    icmp_part = "".join(chunk for _timestamp, chunk in sorted(icmp_chunks))
    http_part = "".join(chunk for _timestamp, chunk in sorted(http_chunks))
    smb_part = "".join(chunk for _timestamp, chunk in sorted(smb_chunks))

    flag = dns_part + icmp_part + http_part + smb_part
    return {
        "dns": dns_part,
        "icmp": icmp_part,
        "http": http_part,
        "smb": smb_part,
        "flag": flag,
    }


def extract_from_cert(path):
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8", errors="ignore")
    match = re.search(r"donotecho\{[^}\s]+\}", text)
    return match.group(0) if match else None


def main():
    parser = argparse.ArgumentParser(description="Extrai a flag multiprotocolo do desafio Crazy Corp.")
    parser.add_argument("--pcap", type=Path, default=DEFAULT_PCAP)
    parser.add_argument("--cert", type=Path, default=DEFAULT_CERT)
    args = parser.parse_args()

    parts = extract_from_pcap(args.pcap)
    cert_flag = extract_from_cert(args.cert)

    print(f"DNS/base64: {parts['dns']}")
    print(f"ICMP/XOR 0x42: {parts['icmp']}")
    print(f"HTTP/header hex: {parts['http']}")
    print(f"SMB/plaintext: {parts['smb']}")
    print(parts["flag"])

    if cert_flag and cert_flag != parts["flag"]:
        print(f"aviso: flag no certificado difere: {cert_flag}")


if __name__ == "__main__":
    main()
