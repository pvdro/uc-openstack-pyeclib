import argparse
from pyeclib import ec_iface


def main(argv=None):
    parser = argparse.ArgumentParser(description='Inspect available backends')
    parser.add_argument('-V', '--version', action='store_true',
                        help='Print pyeclib and liberasurecode versions')
    subparsers = parser.add_subparsers(help='')

    parser_list = subparsers.add_parser('list', help='list backends')
    parser_list.set_defaults(func=list)
    parser_list.add_argument('-a', '--available', action='store_true',
                             help='Only list available backends')

    parser_check = subparsers.add_parser(
        'check', help='check whether backend is available')
    parser_check.set_defaults(func=check)
    parser_check.add_argument('backend', help='Backend to check')
    parser_check.add_argument(
        '-q', '--quiet', action='store_true',
        help='Do not output anything; error code indicates success/failure')

    args = parser.parse_args(argv)
    if args.version:
        args.func = version
    return args.func(args)


def version(args):
    print('pyeclib %s' % ec_iface.__version__)
    print('liberasurecode %s' % ec_iface.LIBERASURECODE_VERSION)


def list(args):
    if args.available:
        for backend in ec_iface.VALID_EC_TYPES:
            print(backend)
    else:
        width = max(len(backend) for backend in ec_iface.ALL_EC_TYPES)
        for backend in ec_iface.ALL_EC_TYPES:
            print('%-*s %s' % (
                width,
                backend,
                'available' if backend in ec_iface.VALID_EC_TYPES
                else 'missing'))


def check(args):
    if args.backend in ec_iface.VALID_EC_TYPES:
        if not args.quiet:
            print(args.backend, 'is available')
        return 0

    if args.backend in ec_iface.ALL_EC_TYPES:
        if not args.quiet:
            print(args.backend, 'is missing')
        return 1

    if not args.quiet:
        print(args.backend, 'is unknown')
    return 2


if __name__ == '__main__':
    exit(main())
