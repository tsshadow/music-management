#!/bin/bash
# scripts/lib/test-images.sh
#
# Picks the images a test stack (docker/compose.test.yml) starts from: the ones
# muma:test-images built for this pipeline, or a build of its own.
#
# muma:test-images builds music-manager and the LMS image once per pipeline and
# tags them `muma-test-p<pipeline id>/<service>:ci` on the runner's Docker daemon
# (scripts/ci/test-images.sh, issue #263). muma:e2e, muma:contracts and
# frontend:e2e start from those tags, so LMS is compiled once instead of once per
# job. The tags exist only on the daemon that built them. The build job and its
# consumers are untagged, and only the always-on LXC runner takes untagged jobs,
# so they share one daemon. If the tags are missing anyway (a run outside CI, a
# janitor sweep, a job retried after the cleanup), the stack builds its own
# images, as it always did: slower, never wrong.
#
# Usage:
#
#   source "$ROOT_DIR/scripts/lib/test-images.sh"
#   test_images_select
#   COMPOSE="docker compose $TEST_IMAGES_COMPOSE_FILES -p $COMPOSE_PROJECT_NAME"
#   $COMPOSE up -d $TEST_IMAGES_UP_FLAG
#
# The teardown keeps `down --rmi local`: it removes the images compose built
# under the project name, and leaves the pipeline's named tags for the next job.

TEST_IMAGES_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TEST_IMAGES_BASE_FILE="$TEST_IMAGES_ROOT/docker/compose.test.yml"
TEST_IMAGES_PREBUILT_FILE="$TEST_IMAGES_ROOT/docker/compose.test.prebuilt.yml"
TEST_IMAGES_SERVICES="music-manager music-management-server"

# test_images_namespace: the repository prefix of this pipeline's test images.
# Prints nothing outside a pipeline: a local run always builds its own.
test_images_namespace() {
    if [ -n "${CI_PIPELINE_ID:-}" ]; then
        echo "muma-test-p${CI_PIPELINE_ID}"
    fi
}

# test_images_refs <namespace>: the image references muma:test-images tags.
test_images_refs() {
    local namespace="$1" service
    for service in $TEST_IMAGES_SERVICES; do
        echo "$namespace/$service:ci"
    done
}

# test_images_select: sets TEST_IMAGES_COMPOSE_FILES (the -f arguments) and
# TEST_IMAGES_UP_FLAG (--no-build or --build), and exports
# MUMA_TEST_IMAGE_NAMESPACE when the prebuilt images are used.
# shellcheck disable=SC2034 # the sourcing script reads both variables
test_images_select() {
    local namespace
    namespace="$(test_images_namespace)"
    TEST_IMAGES_COMPOSE_FILES="-f $TEST_IMAGES_BASE_FILE"
    TEST_IMAGES_UP_FLAG="--build"
    [ -n "$namespace" ] || return 0

    # shellcheck disable=SC2046 # one reference per word is the point
    if docker image inspect $(test_images_refs "$namespace") >/dev/null 2>&1; then
        MUMA_TEST_IMAGE_NAMESPACE="$namespace"
        export MUMA_TEST_IMAGE_NAMESPACE
        TEST_IMAGES_COMPOSE_FILES="$TEST_IMAGES_COMPOSE_FILES -f $TEST_IMAGES_PREBUILT_FILE"
        TEST_IMAGES_UP_FLAG="--no-build"
        echo "--- Starting from this pipeline's test images ($namespace/*:ci, built by muma:test-images) ---"
    else
        echo "--- No test images of pipeline $CI_PIPELINE_ID on this Docker daemon: building them in this job ---"
    fi
}
