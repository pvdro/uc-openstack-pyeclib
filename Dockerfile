FROM quay.io/pypa/manylinux2010_x86_64:latest
MAINTAINER OpenStack Swift

#ARG LIBERASURECODE_TAG=1.6.3
ARG ISAL_TAG=v2.30.0
ENV UID=1000

RUN mkdir /opt/src /output

#ADD https://opendev.org/openstack/liberasurecode/archive/${LIBERASURECODE_TAG}.tar.gz /opt/src/liberasurecode.tar.gz
ADD https://github.com/tipabu/liberasurecode/archive/refs/heads/lib-suffix.tar.gz /opt/src/liberasurecode.tar.gz
RUN tar -C /opt/src -x -f /opt/src/liberasurecode.tar.gz -z
RUN cd /opt/src/liberasurecode*/ && \
    ./autogen.sh && \
    CFLAGS="-DLIBERASURECODE_SO_SUFFIX='"'"-pyeclib"'"'" ./configure --prefix=/usr && \
    make && \
    make install

ADD https://github.com/intel/isa-l/archive/refs/tags/${ISAL_TAG}.tar.gz /opt/src/isa-l.tar.gz
RUN tar -C /opt/src -x -f /opt/src/isa-l.tar.gz -z
RUN cd /opt/src/isa-l-* && \
    ./autogen.sh && \
    ./configure --prefix=/usr && \
    make && \
    make install

COPY . /opt/src/pyeclib/
ENTRYPOINT ["/opt/python/cp36-cp36m/bin/python", "/opt/src/pyeclib/pack_wheel.py", "/opt/src/pyeclib/", "-w", "/output"]
