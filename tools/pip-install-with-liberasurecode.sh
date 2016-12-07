#!/bin/bash -xe
if [ -z "$LIBERASURECODE_DIR" ]; then
    echo "Expected LIBERASURECODE_DIR to be set!"
    exit 1
fi
if [ ! -d "$LIBERASURECODE_DIR" ]; then
    mkdir "$LIBERASURECODE_DIR"
fi
if [ ! -d "$LIBERASURECODE_DIR"/repo ]; then
    git clone git://git.openstack.org/openstack/liberasurecode "$LIBERASURECODE_DIR"/repo
fi
pushd "$LIBERASURECODE_DIR"/repo
./autogen.sh
./configure --prefix "$LIBERASURECODE_DIR"
make
make install
popd
pip install "$@"
