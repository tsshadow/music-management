- **`backend:unit` runs in four pytest-xdist workers, and the slowest tests no longer wait for nothing.** The suite took 202 s in one process on CI. The rate-limit tests skip the throwaway bcrypt check they never looked at (45 s), the deploy tests no longer wait a full second per fallback dump (42 s to 18 s), and the outage contract tests share one outage between the listen and the last rating. `scripts/lint.sh` runs pylint in six processes (125 s to 31 s on the workstation). `scripts/deploy.sh` looks at the fallback dump ten times a second while it waits, so a dump that ends early is seen at once; the stall limit is still counted in whole seconds.

<!-- release notes -->

- The CI test jobs are faster.
