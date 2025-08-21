import argparse
import sys

from .bench import add_bench_args
from .bench import bench_command
from .bench import bench_description
from .check import add_check_args
from .check import check_command
from .check import check_description
from .list import add_list_args
from .list import list_command
from .list import list_description
from .verify import add_verify_args
from .verify import verify_command
from .verify import verify_description
from .version import version_command
from .version import version_description


def main(args=None):
    parser = argparse.ArgumentParser(
        prog="pyeclib-backend",
        description="tool to get various erasure coding information",
    )
    parser.add_argument(
        "-V",
        "--version",
        action="store_const",
        dest="func",
        const=version_command,
        help=version_description,
    )
    subparsers = parser.add_subparsers()

    version_parser = subparsers.add_parser("version", help=version_description)
    version_parser.set_defaults(func=version_command)

    list_parser = subparsers.add_parser("list", help=list_description)
    list_parser.set_defaults(func=list_command)
    add_list_args(list_parser)

    check_parser = subparsers.add_parser("check", help=check_description)
    check_parser.set_defaults(func=check_command)
    add_check_args(check_parser)

    verify_parser = subparsers.add_parser("verify", help=verify_description)
    verify_parser.set_defaults(func=verify_command)
    add_verify_args(verify_parser)

    bench_parser = subparsers.add_parser("bench", help=bench_description)
    bench_parser.set_defaults(func=bench_command)
    add_bench_args(bench_parser)

    args = parser.parse_args(args)
    if args.func is None:
        parser.error(
            f"the following arguments are required: "
            f"{{{','.join(subparsers.choices)}}}"
        )
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
