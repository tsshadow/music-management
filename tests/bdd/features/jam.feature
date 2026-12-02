Feature: A guest adds a song to a jam, and the host plays it with the guest's name
  A jam lets people without an account add songs to the queue that plays on the
  owner's phone. The phone stays the truth: music-manager only passes commands to
  it and keeps a copy of what it reports. So the walk that matters crosses every
  hop: a PIN lets the guest in, the guest's song search reads the library, the
  add resolves the song in LMS's own database, the host device gets the command
  with the guest's nickname, and its report puts the song in what every guest sees.

  The end matters as much as the start. A guest secret is a credential, and it
  must stop working the moment the owner ends the jam
  (docs/designs/jam/technical.md, acceptance criterion 11).

  Background:
    Given the test stack is running
    And music-manager has scanned the fixture track
    And LMS has scanned its library

  Scenario: A guest's song reaches the host device and the queue, until the jam ends
    Given a listener "jam-owner" who is signed in
    When the listener starts a jam on their phone
    And a guest joins with the PIN as "Ann"
    And the guest searches for the fixture track and adds it
    Then the host device gets the song to play, added by "Ann"
    When the host device reports the song in its queue
    Then the guest sees the song in the queue, added by "Ann"
    When the listener ends the jam
    Then the guest is told the jam has ended
