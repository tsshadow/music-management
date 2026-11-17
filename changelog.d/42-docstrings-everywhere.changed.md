- **Every public function and class outside the tests now has a docstring, and `scripts/lint.sh` keeps it that way.** The check used to run only on the modules on the strict type-check list, so 365 functions and classes in production code had no description. They have one now, and pylint fails the run on a new one without, whatever the score (issue #42). Test files stay exempt: the plugin `muma_test_layout` turns the two checks off there, because a test's name says what it checks.

<!-- release notes -->

- The lint check now makes sure every function and class in the backend says what it is for.
