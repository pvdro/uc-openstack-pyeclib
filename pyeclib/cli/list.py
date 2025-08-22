import argparse
import sys

from pyeclib import ec_iface
from pyeclib.cli import expand_ec_types


def add_list_args(parser):
    parser.add_argument("-a", "--available", action="store_true",
                        help="display only available backends")
    parser.add_argument("ec_type", nargs="*", type=str,
                        help="display these backends (default: all)")


def list_command(args):
    args.ec_type = expand_ec_types(args.ec_type)

    width = max(len(backend) for backend in args.ec_type)
    found = 0
    for backend in args.ec_type:
        if args.available:
            if backend in ec_iface.VALID_EC_TYPES:
                print(backend)
                found += 1
        else:
            if backend not in ec_iface.ALL_EC_TYPES:
                print(f"{backend:<{width}} unknown")
            elif backend in ec_iface.VALID_EC_TYPES:
                print(f"{backend:<{width}} available")
                found += 1
            else:
                print(f"{backend:<{width}} missing")
    if not found:
        return 1


list_description = "list availability of EC backends"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=list_description)
    add_list_args(parser)
    args = parser.parse_args()
    sys.exit(list_command(args))
