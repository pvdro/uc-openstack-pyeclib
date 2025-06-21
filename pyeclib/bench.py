import argparse
import os
import time

import pyeclib.ec_iface

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--n-data', '--ndata', type=int, default=8)
    parser.add_argument('--n-parity', '--nparity', type=int, default=4)
    parser.add_argument('--segment_size', type=int, default=2**20)
    parser.add_argument('--iterations', type=int, default=200)
    args = parser.parse_args()

    data = os.urandom(args.segment_size * 2)
    for ec_type in pyeclib.ec_iface.VALID_EC_TYPES:
        try:
            ec = pyeclib.ec_iface.ECDriver(
                ec_type=ec_type, k=args.n_data, m=args.n_parity)
        except Exception as e:
            print(f'{ec_type}: {e}')
            continue
        start = time.time()
        for i in range(args.iterations):
            _ = ec.encode(data[i:i + args.segment_size])
        dt = time.time() - start
        mb_encoded = args.iterations * args.segment_size / (2 ** 20)
        print(f'{ec_type}: {mb_encoded / dt:.1f}MB/s')
