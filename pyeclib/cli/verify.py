import argparse
import itertools
import os
import sys

from . import add_instance_args
from ..ec_iface import ALL_EC_TYPES
from ..ec_iface import ECDriver
from ..ec_iface import ECDriverError
from ..ec_iface import VALID_EC_TYPES
from . import expand_ec_types


def add_verify_args(parser):
    parser.add_argument("-q", "--quiet", action="store_true")
    add_instance_args(parser)


def verify_command(args):
    args.ec_type = expand_ec_types(args.ec_type)
    total_failures = 0
    total_corrupt = 0
    data = os.urandom(args.segment_size)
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
        frags = instance.encode(data)
        combinations, failures, corrupt = check_instance(
            instance, frags, args.unavailable, data)
        total_failures += failures
        total_corrupt += corrupt
        if corrupt:
            print(f"\x1b[91;40m{ec_type:<{width}} {combinations=}, "
                  f"{failures=}, {corrupt=}\x1b[0m")
        elif failures:
            print(f"\x1b[1;91m{ec_type:<{width}} {combinations=}, "
                  f"{failures=}, {corrupt=}\x1b[0m")
        else:
            print(f"{ec_type:<{width}} {combinations=}")

    if total_corrupt:
        return 3
    if total_failures:
        return 1


def check_instance(instance, frags, unavailable, data):
    combinations = corrupt = failures = 0
    for to_decode in itertools.combinations(frags, len(frags) - unavailable):
        combinations += 1
        try:
            rebuilt = instance.decode(to_decode)
            if rebuilt != data:
                corrupt += 1
        except ECDriverError:
            failures += 1
            # Might want to log?
    return combinations, failures, corrupt


verify_description = "validate reconstructability of EC schemas"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=verify_description)
    add_verify_args(parser)
    args = parser.parse_args()
    sys.exit(verify_command(args))
