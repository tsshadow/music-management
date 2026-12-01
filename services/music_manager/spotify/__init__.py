"""Copying a MuMa playlist to the listener's own Spotify account (docs/designs/spotify-playlist-export/).

`client` talks to the Web API, `accounts` holds the sign-in and the tokens, `matching` decides which
Spotify track a library track is, `sources` reads the playlist to export, and `export` runs the job.
"""
