"""A jam: guests without an account share the queue of one host device (docs/designs/jam/).

`tokens` makes and hashes the ids, PINs and secrets, `limits` holds the in-memory rate limits,
`settings` reads the Jam group of the config store, `state` builds the State answer and compares
queues, `store` reads and writes the jam tables, `library` finds a guest's song and its LMS id,
`auth` checks a guest secret, and `expiry` ends jams that ran out of time or lost their host.
"""
