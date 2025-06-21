import argparse
import os
import random
import time

import pyeclib.ec_iface

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--ec-type', '--ectype', type=str, action='append')
    parser.add_argument('--n-data', '--ndata', type=int, default=10)
    parser.add_argument('--n-parity', '--nparity', type=int, default=5)
    parser.add_argument('--segment_size', type=int, default=2**20)
    parser.add_argument('--iterations', type=int, default=200)
    parser.add_argument('--failures', type=int, default=2)
    args = parser.parse_args()

    if not args.ec_type:
        args.ec_type = pyeclib.ec_iface.VALID_EC_TYPES
    args.ec_type = set(args.ec_type)

    if 'all' in args.ec_type:
        args.ec_type.remove('all')
        args.ec_type.update(pyeclib.ec_iface.ALL_EC_TYPES)
    for abbrev in ('isa-l', 'isa_l', 'isal'):
        if abbrev in args.ec_type:
            args.ec_type.remove(abbrev)
            args.ec_type.update(
                ec_type for ec_type in pyeclib.ec_iface.ALL_EC_TYPES
                if ec_type.startswith('isa_l_')
            )
    args.ec_type = sorted(args.ec_type)

    args.failures = min(args.failures, args.n_data)

    data = os.urandom(args.segment_size * 2)
    for ec_type in args.ec_type:
        if ec_type not in pyeclib.ec_iface.ALL_EC_TYPES:
            print(f'{ec_type}: unrecognized EC type')
            continue
        if ec_type not in pyeclib.ec_iface.VALID_EC_TYPES:
            print(f'{ec_type}: not available')
            continue
        try:
            ec = pyeclib.ec_iface.ECDriver(
                ec_type=ec_type, k=args.n_data, m=args.n_parity)
        except Exception as e:
            print(f'{ec_type}: {e}')
            continue
        start = time.time()
        for i in range(args.iterations):
            frags = ec.encode(data[i:i + args.segment_size])
        dt = time.time() - start
        mb_encoded = args.iterations * args.segment_size / (2 ** 20)
        print(f'{ec_type} (encode): {mb_encoded / dt:.1f}MB/s')

        start = time.time()
        for i in range(args.iterations):
            data_frags = random.sample(
                frags[:args.n_data],
                args.n_data - args.failures)
            if ec_type.startswith('flat_xor'):
                # The math is actually more complicated than this, but ...
                parity_frags = frags[args.n_data:]
            else:
                parity_frags = random.sample(
                    frags[args.n_data:],
                    args.failures)
            _ = ec.decode(data_frags + parity_frags)
        dt = time.time() - start
        mb_encoded = args.iterations * args.segment_size / (2 ** 20)
        print(f'{ec_type} (decode): {mb_encoded / dt:.1f}MB/s')
