import argparse
import os
import random
import time

from . import add_instance_args
from ..ec_iface import ALL_EC_TYPES
from ..ec_iface import ECDriver
from ..ec_iface import ECDriverError
from ..ec_iface import VALID_EC_TYPES
from . import expand_ec_types


def add_bench_args(parser):
    parser.add_argument("-e", "--encode", action="store_true")
    parser.add_argument("-d", "--decode", action="store_true")
    add_instance_args(parser, default_segment_size=2**20)
    parser.add_argument("--iterations", "-i", type=int, default=200)


def bench_command(args):
    args.ec_type = expand_ec_types(args.ec_type)
    data = os.urandom(args.segment_size + args.iterations)
    width = max(len(ec_type) for ec_type in args.ec_type)
    print(f"Using {args.n_data} data + {args.n_parity} parity with "
          f"{args.unavailable} unavailable frags")

    for ec_type in args.ec_type:
        if ec_type not in ALL_EC_TYPES:
            print(f"{ec_type:<{width}} unknown")
            continue
        if ec_type not in VALID_EC_TYPES:
            print(f"{ec_type:<{width}} not available")
            continue
        try:
            instance = ECDriver(
                ec_type=ec_type,
                k=args.n_data,
                m=args.n_parity,
            )
        except ECDriverError:
            print(f"{ec_type:<{width}} could not be instantiated")
            continue
        frags = instance.encode(data[:args.segment_size])

        if args.encode or not args.decode:
            start = time.time()
            for i in range(args.iterations):
                _ = instance.encode(data[i:i + args.segment_size])
            dt = time.time() - start
            mb_encoded = args.iterations * args.segment_size / (2 ** 20)
            print(f'{ec_type} (encode): {mb_encoded / dt:.1f}MB/s')

        if args.decode or not args.encode:
            start = time.time()
            for i in range(args.iterations):
                data_frags = random.sample(
                    frags[:args.n_data],
                    args.n_data - args.unavailable,
                )
                if ec_type.startswith('flat_xor'):
                    # The math is actually more complicated than this, but ...
                    parity_frags = frags[args.n_data:]
                else:
                    parity_frags = random.sample(
                        frags[args.n_data:],
                        args.unavailable,
                    )
                _ = instance.decode(data_frags + parity_frags)
            dt = time.time() - start
            mb_encoded = args.iterations * args.segment_size / (2 ** 20)
            print(f'{ec_type} (decode): {mb_encoded / dt:.1f}MB/s')


bench_description = "benchmark EC schemas"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=bench_description)
    add_bench_args(parser)
    args = parser.parse_args()
    bench_command(args)
