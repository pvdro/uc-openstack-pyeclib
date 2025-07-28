import argparse
import itertools
import os

import pyeclib.ec_iface


def check(ec_type, n_data, n_parity, max_unavailable, segment_size):
    ec = pyeclib.ec_iface.ECDriver(ec_type=ec_type, k=n_data, m=n_parity)
    data = os.urandom(args.segment_size)
    frags = ec.encode(data)

    combinations = 0
    failures = 0
    corrupt = 0
    for unavail in range(args.unavailable + 1):
        n, f, c = check_instance(ec, frags, unavail, data)
        combinations += n
        failures += f
        corrupt += c
    return combinations, failures, corrupt


def check_instance(inst, frags, unavailable, data):
    combinations = corrupt = failures = 0
    for to_decode in itertools.combinations(frags, len(frags) - unavailable):
        combinations += 1
        try:
            rebuilt = inst.decode(to_decode)
            if rebuilt != data:
                corrupt += 1
        except pyeclib.ec_iface.ECDriverError:
            failures += 1
            # Might want to log?
    return combinations, failures, corrupt


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--ec-type', '--ectype', type=str, action='append')
    parser.add_argument('--n-data', '--ndata', type=int, default=10)
    parser.add_argument('--n-parity', '--nparity', type=int, default=5)
    parser.add_argument('--segment-size', type=int, default=256)
    parser.add_argument('--unavailable', type=int, default=2)
    args = parser.parse_args()

    if not args.ec_type:
        args.ec_type = pyeclib.ec_iface.VALID_EC_TYPES
    args.ec_type = set(args.ec_type)

    abbreviations = {
        # name -> prefix
        'all': '',
        'isa-l': 'isa_l_',
        'isa_l': 'isa_l_',
        'isal': 'isa_l_',
        'jerasure': 'jerasure_',
        'flat-xor': 'flat_xor_',
        'flat_xor': 'flat_xor_',
        'flatxor': 'flat_xor_',
        'xor': 'flat_xor_',
    }

    for abbrev, prefix in abbreviations.items():
        if abbrev in args.ec_type:
            args.ec_type.remove(abbrev)
            args.ec_type.update(
                ec_type for ec_type in pyeclib.ec_iface.ALL_EC_TYPES
                if ec_type.startswith(prefix)
            )
    args.ec_type = sorted(args.ec_type)

    for ec_type in args.ec_type:
        if ec_type not in pyeclib.ec_iface.ALL_EC_TYPES:
            print(f'\x1b[1;91m{ec_type}: unrecognized EC type\x1b[0m')
            continue
        if ec_type not in pyeclib.ec_iface.VALID_EC_TYPES:
            print(f'\x1b[1;91m{ec_type}: not available\x1b[0m')
            continue

        try:
            combinations, failures, corrupt = check(
                ec_type, args.n_data, args.n_parity,
                args.unavailable, args.segment_size)
        except pyeclib.ec_iface.ECDriverError:
            print(f'\x1b[1;91m{ec_type}({args.n_data}+{args.n_parity}): '
                  f'failed to init\x1b[0m')
            continue

        if corrupt:
            print(f'\x1b[31;40m{ec_type}({args.n_data}+{args.n_parity}): '
                  f'{failures}/{combinations} failed, '
                  f'{corrupt}/{combinations} corrupt\x1b[0m')
        elif failures:
            print(f'\x1b[1;91m{ec_type}({args.n_data}+{args.n_parity}): '
                  f'{failures}/{combinations} failed\x1b[0m')
        else:
            print(f'{ec_type}({args.n_data}+{args.n_parity}): good')
    print(f'Tested with {args.segment_size} bytes of data and '
          f'up to {args.unavailable} unavailable fragments '
          f'({combinations} combinations)')
