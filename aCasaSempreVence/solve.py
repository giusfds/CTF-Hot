#!/usr/bin/env python3
import argparse
import math
import random
import re
import socket
import time


DEFAULT_HOST = "32.193.244.76"
DEFAULT_PORT = 32453
FLAG_RE = re.compile(r"donotecho\{[^}]+\}")
PAYOFF_RE = re.compile(r"PAYOFF\s+(-?\d+(?:\.\d+)?)", re.IGNORECASE)


def recv_quiet(sock, quiet=0.35, limit=65536):
    """Read until the service stops sending data for a short interval."""
    chunks = []
    end = time.monotonic() + quiet

    while time.monotonic() < end and sum(map(len, chunks)) < limit:
        sock.settimeout(max(0.05, end - time.monotonic()))
        try:
            chunk = sock.recv(4096)
        except socket.timeout:
            break
        if not chunk:
            break
        chunks.append(chunk)
        end = time.monotonic() + quiet

    return b"".join(chunks).decode("utf-8", errors="replace")


def recv_payoffs(sock, expected, pending=b"", timeout=10.0):
    data = pending
    deadline = time.monotonic() + timeout

    while len(PAYOFF_RE.findall(data.decode("utf-8", errors="replace"))) < expected:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        sock.settimeout(min(1.0, remaining))
        try:
            chunk = sock.recv(65536)
        except socket.timeout:
            continue
        if not chunk:
            break
        data += chunk
        text = data.decode("utf-8", errors="replace")
        if FLAG_RE.search(text) or "PROTOCOL ERROR" in text:
            break

    text = data.decode("utf-8", errors="replace")
    payoffs_seen = 0
    split_at = len(text)
    for match in PAYOFF_RE.finditer(text):
        payoffs_seen += 1
        if payoffs_seen == expected:
            next_round = re.search(r"\nROUND\s+\d+\s*\n?", text[match.end() :], flags=re.IGNORECASE)
            if next_round:
                split_at = match.end() + next_round.end()
            else:
                split_at = match.end()
            break

    return text[:split_at], text[split_at:].encode("utf-8")


def first_match(patterns, text):
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return int(match.group(1))
    return None


def parse_config(text):
    arms = first_match(
        [
            r"(?:maquinas|m[aá]quinas|slots|bracos|bra[cç]os|arms|k)\D{0,20}(\d+)",
            r"(\d+)\s*(?:maquinas|m[aá]quinas|slots|bracos|bra[cç]os|arms)",
            r"\bK\s*=\s*(\d+)",
        ],
        text,
    )
    rounds = first_match(
        [
            r"(?:rodadas|rounds|turnos|t)\D{0,20}(\d+)",
            r"(\d+)\s*(?:rodadas|rounds|turnos)",
            r"\bT\s*=\s*(\d+)",
        ],
        text,
    )
    return arms, rounds


def parse_one_based(text):
    lowered = text.lower()
    if re.search(r"\b0\s*(?:a|ate|at[eé]|\.\.)\s*(?:k|n|\d+)", lowered):
        return False
    if re.search(r"\b1\s*(?:a|ate|at[eé]|\.\.)\s*(?:k|n|\d+)", lowered):
        return True
    return False


def parse_reward(text):
    patterns = [
        r"(?:recompensa|reward|ganho|payout|lucro|pagou|premio|pr[eê]mio)\D*(-?\d+(?:\.\d+)?)",
        r"(?:voce recebeu|voc[eê] recebeu|recebeu)\D*(-?\d+(?:\.\d+)?)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return float(match.group(1))

    numbers = re.findall(r"-?\d+(?:\.\d+)?", text)
    if numbers:
        return float(numbers[-1])
    raise ValueError(f"nao consegui extrair recompensa da resposta: {text!r}")


def exp3_probs(weights, gamma):
    total = sum(weights)
    k = len(weights)
    return [((1.0 - gamma) * weight / total) + (gamma / k) for weight in weights]


def choose_arm(probs, rng):
    target = rng.random()
    acc = 0.0
    for index, prob in enumerate(probs):
        acc += prob
        if target <= acc:
            return index
    return len(probs) - 1


def run(args):
    rng = random.Random(args.seed)

    try:
        sock = socket.create_connection((args.host, args.port), timeout=args.timeout)
    except OSError as exc:
        raise SystemExit(f"falha ao conectar em {args.host}:{args.port}: {exc}") from None

    with sock:
        banner = recv_quiet(sock, quiet=args.quiet)
        if args.verbose and banner:
            print(banner, end="")

        arms, rounds = parse_config(banner)
        arms = args.arms or arms
        rounds = args.rounds or rounds
        if not arms or not rounds:
            raise SystemExit(
                "Nao consegui inferir quantidade de maquinas/rodadas. "
                "Rode com --arms K --rounds T e confira o banner com --verbose."
            )

        one_based = args.one_based
        if one_based is None:
            one_based = parse_one_based(banner)

        gamma = args.gamma
        if gamma is None:
            gamma = min(0.5, math.sqrt(arms * math.log(arms) / ((math.e - 1.0) * rounds)))

        weights = [1.0] * arms
        total_reward = 0.0
        transcript = banner
        pending = b""
        turn = 0

        while turn < rounds:
            batch_len = min(args.batch_size, rounds - turn)
            probs = exp3_probs(weights, gamma)
            batch = []
            for _ in range(batch_len):
                arm = choose_arm(probs, rng)
                sent_arm = arm + 1 if one_based else arm
                batch.append((arm, probs[arm], sent_arm))

            sock.sendall(("".join(f"{sent_arm}\n" for _, _, sent_arm in batch)).encode("ascii"))
            if args.verbose:
                print(f"> batch {turn + 1}-{turn + batch_len}")

            response, pending = recv_payoffs(sock, batch_len, pending, args.timeout)
            transcript += response
            if args.verbose:
                print(response, end="")

            flag = FLAG_RE.search(response)
            if flag:
                print(flag.group(0))
                return

            rewards = [float(value) for value in PAYOFF_RE.findall(response)]
            if len(rewards) != batch_len:
                raise SystemExit(
                    f"esperava {batch_len} recompensas no batch, recebi {len(rewards)}. "
                    f"Ultima resposta: {response[-500:]!r}"
                )

            for (arm, prob, _), reward in zip(batch, rewards):
                total_reward += reward
                normalized = max(0.0, min(1.0, reward / args.max_reward))
                estimated_reward = normalized / prob
                weights[arm] *= math.exp((gamma / arms) * estimated_reward)

            scale = max(weights)
            if scale > 1e100:
                weights = [weight / scale for weight in weights]

            turn += batch_len

        tail = recv_quiet(sock, quiet=args.quiet, limit=131072)
        transcript += tail
        if args.verbose and tail:
            print(tail, end="")

        flag = FLAG_RE.search(transcript)
        if flag:
            print(flag.group(0))
        else:
            print(f"sem flag; recompensa acumulada observada: {total_reward:g}")
            if args.show_tail:
                print(transcript[-args.show_tail :], end="")


def main():
    parser = argparse.ArgumentParser(description="Cliente EXP3 para o desafio A Casa sempre vence.")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--arms", type=int, help="quantidade de maquinas, caso o banner nao deixe claro")
    parser.add_argument("--rounds", type=int, help="quantidade de rodadas, caso o banner nao deixe claro")
    parser.add_argument("--gamma", type=float, help="parametro de exploracao do EXP3")
    parser.add_argument("--max-reward", type=float, default=1.0, help="maior recompensa possivel por rodada")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--quiet", type=float, default=0.35)
    parser.add_argument("--batch-size", type=int, default=256, help="quantas apostas enviar por lote")
    parser.add_argument("--show-tail", type=int, default=0, help="mostra os ultimos N caracteres do transcript sem flag")
    parser.add_argument("--one-based", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--verbose", action="store_true")
    run(parser.parse_args())


if __name__ == "__main__":
    main()
