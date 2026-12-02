- **A jam guest can browse instead of guessing a title.** The song picker on `/jam` shows the
  newest songs before anyone types, has a Genre and a Label filter, and matches every typed word
  in the title or the artist ("angerfist raise" finds Raise Your Fist). Each row has the cover and
  the length, and "More songs" loads the next 25, up to 200. New endpoint
  `GET /api/jams/{id}/guest/facets`; `guest/search` takes `genre_id`, `label_id` and `offset`
  and answers an empty `q`.
<!-- release notes -->
- Jam guests can now browse the newest songs, filter on genre and label, and search on artist and
  title together.
