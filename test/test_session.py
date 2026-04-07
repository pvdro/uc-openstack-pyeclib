import threading
import unittest

from pyeclib.ec_iface import ECDriver
from pyeclib.ec_iface import ECDriverError
from pyeclib.ec_iface import ECInvalidParameter
from pyeclib.ec_iface import LIBERASURECODE_VERSION
from pyeclib.ec_iface import VALID_EC_TYPES

DEFAULT_BACKEND = 'liberasurecode_rs_vand'
K = 10
M = 4


def make_driver(**kwargs):
    return ECDriver(k=K, m=M, ec_type=DEFAULT_BACKEND, **kwargs)


class TestSessionBasic(unittest.TestCase):

    def setUp(self):
        self.driver = make_driver()

    def tearDown(self):
        self.driver.close()

    def test_must_use_context_manager(self):
        session = self.driver.session()
        with self.assertRaises(ECInvalidParameter):
            session.encode(b'x' * 1000)

    def test_can_close_early_within_context(self):
        with self.driver.session() as session:
            session.encode(b'x' * 1000)  # works
            session.close()
            with self.assertRaises(ECInvalidParameter):
                session.encode(b'x' * 1000)
            session.close()  # can also double-close

    def test_encode_decode_roundtrip(self):
        data = b'hello world' * 10000
        with self.driver.session() as session:
            frags = session.encode(data)
            self.assertEqual(len(frags), K + M)
            result = session.decode(frags)
        self.assertEqual(result, data)

    def test_max_data_size_preallocated(self):
        data1 = b'x' * 100000
        data2 = b'y' * 100000
        with self.driver.session(max_data_size=1024 * 1024) as session:
            frags1 = session.encode(data1)
            frags2 = session.encode(data2)
            result1 = session.decode(frags1)
            result2 = session.decode(frags2)
        self.assertEqual(result1, data1)
        self.assertEqual(result2, data2)

    def test_max_data_size_zero(self):
        data = b'z' * 50000
        with self.driver.session(max_data_size=0) as session:
            frags = session.encode(data)
            result = session.decode(frags)
        self.assertEqual(result, data)

    def test_session_results_match_driver(self):
        data = b'abcdef' * 20000
        with self.driver.session() as session:
            session_frags = session.encode(data)
            session_decoded = session.decode(session_frags)
        driver_frags = self.driver.encode(data)
        driver_decoded = self.driver.decode(driver_frags)
        self.assertEqual(session_decoded, data)
        self.assertEqual(driver_decoded, data)
        # Cross: encode via driver, decode via session
        with self.driver.session() as session:
            cross = session.decode(driver_frags)
        self.assertEqual(cross, data)

    def test_reconstruct_via_session(self):
        data = b'r' * 80000
        frags = self.driver.encode(data)
        available = frags[:K]  # drop all parity + rely on K data frags
        with self.driver.session() as session:
            # Reconstruct first parity fragment (index K)
            reconstructed = session.reconstruct(available, [K])
        self.assertEqual(len(reconstructed), 1)
        self.assertEqual(reconstructed[0], frags[K])

    def test_fragments_needed_via_session(self):
        with self.driver.session() as session:
            needed = session.fragments_needed([K, K + 1], [])
        # Must return at least K fragment indexes
        self.assertGreaterEqual(len(needed), K)

    def test_decode_with_ranges(self):
        data = b'q' * 100000
        with self.driver.session(max_data_size=1024 * 1024) as session:
            frags = session.encode(data)
            result = session.decode(frags, ranges=[(0, 9)])
        self.assertEqual(result, [data[0:10]])

    def test_max_data_size_exceeded(self):
        small_max = 1024  # 1 KB
        big_data = b'B' * (small_max * 100)
        with self.driver.session(max_data_size=small_max) as session:
            with self.assertRaises(ECInvalidParameter):
                session.encode(big_data)


class TestSessionContextManager(unittest.TestCase):

    def setUp(self):
        self.driver = make_driver()

    def tearDown(self):
        self.driver.close()

    def test_context_manager_closes_on_normal_exit(self):
        with self.driver.session() as session:
            self.assertIsNotNone(session._session)
        self.assertIsNone(session._session)

    def test_context_manager_closes_on_exception(self):
        session = None
        try:
            with self.driver.session() as session:
                raise RuntimeError("intentional")
        except RuntimeError:
            pass
        self.assertIsNotNone(session)
        self.assertIsNone(session._session)

    def test_does_not_suppress_exceptions(self):
        with self.assertRaises(ValueError):
            with self.driver.session():
                raise ValueError("should propagate")


class TestSessionThreadSafety(unittest.TestCase):

    def setUp(self):
        self.driver = make_driver()

    def tearDown(self):
        self.driver.close()

    def test_wrong_thread(self):
        """A session opened in one thread must not be used from another."""
        errors = []

        with self.driver.session() as session:
            def use_from_other_thread():
                try:
                    session.encode(b'a' * 1000)
                except ECDriverError as e:
                    errors.append(e)

            t = threading.Thread(target=use_from_other_thread)
            t.start()
            t.join()

        self.assertEqual(len(errors), 1,
                         "Expected exactly one ECDriverError from wrong-thread use")


class TestSessionMultipleBackends(unittest.TestCase):

    def test_all_available_backends(self):
        data = b'backend test ' * 5000
        for backend in VALID_EC_TYPES:
            with self.subTest(backend=backend):
                if backend == 'isa_l_rs_lrc':
                    driver = ECDriver(k=10, m=5, local_parity=2,
                                      ec_type=backend)
                else:
                    driver = ECDriver(k=10, m=5, ec_type=backend)
                try:
                    with driver.session() as session:
                        frags = session.encode(data)
                        result = session.decode(frags[2:])
                    self.assertEqual(result, data)
                finally:
                    driver.close()


if __name__ == '__main__':
    unittest.main()
