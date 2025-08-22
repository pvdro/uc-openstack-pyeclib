import platform

from pyeclib import ec_iface

version_description = "print pyeclib and liberasurecode versions"


def version_command(args=None):
    print(f"pyeclib {ec_iface.__version__}")
    print(f"liberasurecode {ec_iface.LIBERASURECODE_VERSION}")
    print(f"{platform.python_implementation()} {platform.python_version()}")


if __name__ == "__main__":
    version_command()
