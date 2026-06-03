# Copyright (c) 2025, NVIDIA
# All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# Redistributions of source code must retain the above copyright notice, this
# list of conditions and the following disclaimer.
#
# Redistributions in binary form must reproduce the above copyright notice,
# this list of conditions and the following disclaimer in the documentation
# and/or other materials provided with the distribution.  THIS SOFTWARE IS
# PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS
# OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES
# OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN
# NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY
# DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
# (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
# LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND
# ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
# (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF
# THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

import argparse
import os
import random
import threading
import time

from pyeclib import cli
from pyeclib import core
from pyeclib import ec_iface


def add_bench_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-e", "--encode", action="store_true")
    parser.add_argument("-d", "--decode", action="store_true")
    cli.add_instance_args(parser, default_segment_size=2**20)
    parser.add_argument("--iterations", "-i", type=int, default=200)
    parser.add_argument("--threads", "-t", type=int, default=1)
    parser.add_argument("--use-session", action="store_true")


def bench_command(args: argparse.Namespace) -> None:
    args.ec_type = cli.expand_ec_types(args.ec_type)
    data = os.urandom(args.segment_size + args.iterations)
    width = max(len(ec_type) for ec_type in args.ec_type)
    print(
        f"Using {args.n_data} data + {args.n_parity} parity with "
        f"{args.unavailable} unavailable frags"
    )

    for ec_type in args.ec_type:
        if ec_type not in ec_iface.ALL_EC_TYPES:
            print(f"{ec_type:<{width}} unknown")
            continue
        if ec_type not in ec_iface.VALID_EC_TYPES:
            print(f"{ec_type:<{width}} not available")
            continue
        try:
            instance = ec_iface.ECDriver(
                ec_type=ec_type,
                k=args.n_data,
                m=args.n_parity,
                local_parity=args.local_parity,
            )
        except ec_iface.ECDriverError:
            print(f"{ec_type:<{width}} could not be instantiated")
            continue
        frags = instance.encode(data[: args.segment_size])

        if args.encode or not args.decode:
            start = time.time()
            if args.threads > 1:
                run_encode_with_threads(instance, args, data)
            elif args.use_session:
                with instance.session(args.segment_size) as session:
                    run_encode(session, args, data)
            else:
                run_encode(instance, args, data)
            dt = time.time() - start
            mb_encoded = args.iterations * args.segment_size / (2**20)
            print(f"{ec_type} (encode): {mb_encoded / dt:.1f}MB/s")

        if args.decode or not args.encode:
            start = time.time()
            if args.threads > 1:
                run_decode_with_threads(instance, args, ec_type, frags)
            elif args.use_session:
                with instance.session(args.segment_size) as session:
                    run_decode(session, args, ec_type, frags)
            else:
                run_decode(instance, args, ec_type, frags)
            dt = time.time() - start
            mb_encoded = args.iterations * args.segment_size / (2**20)
            print(f"{ec_type} (decode): {mb_encoded / dt:.1f}MB/s")


def run_encode(
    encoder: ec_iface.ECDriver | core.ECLibSession | core.ECLibSessionCompat,
    args: argparse.Namespace,
    data: bytes,
) -> None:
    for i in range(args.iterations):
        _ = encoder.encode(data[i : i + args.segment_size])


def run_encode_with_threads(
    instance: ec_iface.ECDriver,
    args: argparse.Namespace,
    data: bytes,
) -> None:
    base, extra = divmod(args.iterations, args.threads)
    threads = [
        threading.Thread(
            target=_encode_with_threads,
            args=(
                instance,
                args.segment_size,
                data,
                base * n + min(n, extra),
                base * (n + 1) + min(n + 1, extra),
            ),
            name=f"worker-{n}",
            daemon=True,
        )
        for n in range(args.threads)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


def _encode_with_threads(
    instance: ec_iface.ECDriver,
    segment_size: int,
    data: bytes,
    start: int,
    end: int,
) -> None:
    with instance.session(segment_size) as session:
        for i in range(start, end):
            _ = session.encode(data[i : i + segment_size])


def run_decode(
    decoder: ec_iface.ECDriver | core.ECLibSession | core.ECLibSessionCompat,
    args: argparse.Namespace,
    ec_type: str,
    frags: list[bytes],
    iterations: int | None = None,
) -> None:
    for i in range(iterations if iterations is not None else args.iterations):
        data_frags = random.sample(
            frags[: args.n_data],
            args.n_data - args.unavailable,
        )
        if ec_type.startswith("flat_xor"):
            # The math is actually more complicated than this,
            # but ...
            parity_frags = frags[args.n_data :]
        elif ec_type == "isa_l_rs_lrc":
            parity_frags = random.sample(
                frags[args.n_data :],
                args.unavailable + args.local_parity - 1,
            )
        else:
            parity_frags = random.sample(
                frags[args.n_data :],
                args.unavailable,
            )
        _ = decoder.decode(data_frags + parity_frags)


def run_decode_with_threads(
    instance: ec_iface.ECDriver,
    args: argparse.Namespace,
    ec_type: str,
    frags: list[bytes],
) -> None:
    base, extra = divmod(args.iterations, args.threads)
    threads = [
        threading.Thread(
            target=_decode_with_threads,
            args=(
                instance,
                args,
                ec_type,
                frags,
                base + (1 if n < extra else 0),
            ),
            name=f"worker-{n}",
            daemon=True,
        )
        for n in range(args.threads)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


def _decode_with_threads(
    instance: ec_iface.ECDriver,
    args: argparse.Namespace,
    ec_type: str,
    frags: list[bytes],
    iterations: int,
) -> None:
    with instance.session(args.segment_size) as session:
        run_decode(session, args, ec_type, frags, iterations)


bench_description = "benchmark EC schemas"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=bench_description)
    add_bench_args(parser)
    args = parser.parse_args()
    bench_command(args)
