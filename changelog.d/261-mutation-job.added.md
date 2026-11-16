- **A weekly mutation run shows which changes to `services/common` and the BPM analyzer no test notices.** The new CI job `backend:mutation` runs mutmut from a schedule with `MUTATION=true` and publishes the score per module and the list of survivors in `mutation-report/`. It is report only and never a merge gate. In the pilot, three modules with close to 100% line coverage had 97 such gaps. `config_storeTest.py` now imports the store by its module name, because mutmut could not link the tests it loaded from a file path to `config_store.py`, and all 2,868 of its mutants counted as missed.

<!-- release notes -->

- A weekly test run looks for gaps in the tests of the shared backend code.
