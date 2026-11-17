- **The BPM analyzer failed every refold pass since 0.99.0, so 310,605 old measurements never got the new octave rules.** The query that reads a track's evidence looked up the artist name with a subquery on the primary artist id. MariaDB caches such a subquery in a table with a unique key, and the 10,845 tracks without a primary artist made it fail with `Duplicate entry 'NULL' for key 'key0'`, about every 5 minutes. The artist name now comes from a join (bug report 163).

<!-- release notes -->

- The BPM analyzer can again apply its newest tempo rules to tracks it measured earlier.
