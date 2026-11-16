#!/bin/bash
# scripts/ci/test-images.sh
#
# Builds the test-stack images once per pipeline, or removes them again
# (issue #263).
#
#   ./scripts/ci/test-images.sh build    muma:test-images
#   ./scripts/ci/test-images.sh remove   muma:test-images-cleanup (.post stage)
#
# `build` runs `docker compose build` over docker/compose.test.yml with the
# prebuilt override, which tags music-manager and LMS as
# `muma-test-p<pipeline id>/<service>:ci` on this runner's Docker daemon.
# scripts/lib/test-images.sh then lets every stack job of the pipeline start
# from those tags. An unchanged tree is a layer-cache hit, so the tag points at
# the image of an earlier pipeline and costs no disk.
#
# `remove` deletes the tags at the end of the pipeline. An image that a tag of
# another pipeline still names stays. A pipeline that is cancelled skips the
# .post stage; the disk janitor removes what it leaves (the `muma-test-` prefix
# in scripts/ci/disk_janitor_plan.py).

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=scripts/lib/test-images.sh
source "$ROOT_DIR/scripts/lib/test-images.sh"

: "${CI_PIPELINE_ID:?test-images.sh runs in a pipeline: CI_PIPELINE_ID names the images}"
MUMA_TEST_IMAGE_NAMESPACE="$(test_images_namespace)"
export MUMA_TEST_IMAGE_NAMESPACE

case "${1:-}" in
    build)
        echo "--- Building the test-stack images as $MUMA_TEST_IMAGE_NAMESPACE/*:ci ---"
        # The project name only labels the build; nothing is started.
        # shellcheck disable=SC2086 # the -f arguments are separate words
        docker compose -f "$TEST_IMAGES_BASE_FILE" -f "$TEST_IMAGES_PREBUILT_FILE" \
            -p "$MUMA_TEST_IMAGE_NAMESPACE" build $TEST_IMAGES_SERVICES
        # shellcheck disable=SC2046 # one reference per word
        docker image inspect $(test_images_refs "$MUMA_TEST_IMAGE_NAMESPACE") \
            --format '{{index .RepoTags 0}} {{.Id}} {{.Size}} bytes'
        ;;
    remove)
        for ref in $(test_images_refs "$MUMA_TEST_IMAGE_NAMESPACE"); do
            # No -f: an image a running container still uses stays, and the janitor gets it later.
            if docker rmi "$ref" >/dev/null 2>&1; then
                echo "removed $ref"
            else
                echo "kept $ref (absent, or still in use)"
            fi
        done
        ;;
    *)
        echo "usage: $0 build|remove" >&2
        exit 2
        ;;
esac
