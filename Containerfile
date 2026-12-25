# The whole operating system is defined here. Every build is a complete,
# versioned OS image; PCs download the new image and switch to it on reboot.
ARG BASE_IMAGE=quay.io/fedora/fedora-kinoite
ARG FEDORA_VERSION=45

FROM scratch AS ctx
COPY build /build
COPY system /system
COPY keys /keys

FROM ${BASE_IMAGE}:${FEDORA_VERSION}
ARG OS_NAME="Hearth OS"
ARG OS_ID=hearth
ARG OS_VERSION=0.1
ARG IMAGE_REF=ghcr.io/change-me/hearth

RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=tmpfs,target=/tmp \
    OS_NAME="${OS_NAME}" OS_ID="${OS_ID}" OS_VERSION="${OS_VERSION}" IMAGE_REF="${IMAGE_REF}" \
    bash /ctx/build/build.sh

RUN bootc container lint
