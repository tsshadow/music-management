- **A deleted account's stored Wrapped tabs stayed behind.** The user deletion moved the account's
  ratings and listens to `deleted-<id>`, but left its rows in `wrapped_snapshots`, so a new account
  with the same name could read the old account's year. The same transaction now deletes the
  account's User tabs; the Library tabs stay, because a rename does not change a total (#259).
<!-- release notes -->
- Deleting an account also deletes its stored Wrapped pages.
