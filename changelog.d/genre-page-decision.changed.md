- **A genre that is not approved can be approved on its own page.** The genre page used to show
  only "review it first under Management → Genre curation" for a rejected or undecided genre. It
  now says what the tagger does with the name (for example "Replaced by Uptempo Hardcore") and has
  an Approve button, plus Reject while nobody has decided. Approving clears a replacement, and the
  page says so before the click. `GET /api/curation/genres/{name}` also returns
  `canonical_targets`.
<!-- release notes -->
- A genre that is not approved has an Approve button on its own page, so you no longer have to
  look it up under Management → Genre curation.
