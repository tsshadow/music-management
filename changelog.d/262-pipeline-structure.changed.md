- **The unit test jobs start when their own component's format and lint jobs are done, not when the whole quality stage is.** On merge requests `backend:unit`, `server:unit` and `frontend:unit` waited 206 s (median) for the slowest quality job, mostly `security:sast` or clang-tidy. A lint failure in one component no longer stops the tests of another; the pipeline is still red until every job is green. `mobile:unit` waits for `mobile:format` only, and `mobile:build-release` now names `mobile:lint` itself.
- **`security:sast` scans with a pinned semgrep version and a rule pack cached on the runner for a day.** A registry outage falls back to the cached pack instead of failing the job.
- **On a merge request, `server:lint` runs clang-tidy over the changed C++ files only**, plus the files that include a changed header. A full run took 5 to 17 minutes. develop, the release branches and a change to the build files or the baseline keep the full run.

<!-- release notes -->

- The CI pipeline starts the unit tests earlier and checks only the changed C++ files on a merge request.
