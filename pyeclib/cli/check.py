import argparse
import sys

from pyeclib import ec_iface


def add_check_args(parser):
    parser.add_argument("-q", "--quiet", action="store_true")
    parser.add_argument("ec_type")


def check_command(args):
    if args.ec_type in ec_iface.VALID_EC_TYPES:
        if not args.quiet:
            print(args.ec_type, 'is available')
        return 0

    if args.ec_type in ec_iface.ALL_EC_TYPES:
        if not args.quiet:
            print(args.ec_type, 'is missing')
        return 1

    if not args.quiet:
        print(args.ec_type, 'is unknown')
    return 2


check_description = "check for backend availability"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=check_description)
    add_check_args(parser)
    args = parser.parse_args()
    sys.exit(check_command(args))
