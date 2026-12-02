- **The Artiesten page filters by genre and label.** The filter bar has a genre and a label choice
  (labels with 10 or more tracks); together they keep the artists with one track in that genre on
  that label. LMS `getArtistList` takes the new optional `genre`, `label` and `form` parameters, and
  the sets view sends `form=set,liveset,podcast`, so it lists only artists with a set.
- **An artist tile shows its track and release count, and a tag when curation has not trusted the
  name.** Pending names are yellow, rejected names red, as in Beheer. The tags come from the new
  `POST /api/rules/artists/status` (200 names per call); when it fails, the tiles show without tags.

<!-- release notes -->
- Filter the artists by genre and label, and see in the sets view only the artists with a set.
- Each artist shows how many tracks and releases it has, and a tag when it is not yet approved.
