#!/bin/sh -e
build_wheel() {
  if [ -e /opt/python/$1 ]; then
    /opt/python/$1/bin/python /opt/src/pyeclib/pack_wheel.py /opt/src/pyeclib/ -w /output
    chown $UID:$UID /output/*-$1-*.whl
  fi
}

# Only available for manylinux1
build_wheel cp27-cp27m
build_wheel cp27-cp27mu
build_wheel cp35-cp35m

# Available for both manylinux1 and manylinux2010
build_wheel cp36-cp36m
build_wheel cp37-cp37m
build_wheel pp37-pypy37_pp73
build_wheel cp38-cp38
build_wheel cp39-cp39

# Only available for manylinux2010
build_wheel cp310-cp310
