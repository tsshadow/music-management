from services.downloader.telegram_channels import env_channels, telegram_channels


def test_the_env_variable_is_split_on_commas():
    assert env_channels(' a, b ,,c ') == ['a', 'b', 'c']


def test_an_empty_table_falls_back_to_the_env_variable():
    assert telegram_channels('a,b', load=lambda: []) == ['a', 'b']


def test_the_table_wins_over_the_env_variable():
    assert telegram_channels('a,b', load=lambda: [('c', True)]) == ['c']


def test_paused_channels_are_left_out():
    assert telegram_channels('a', load=lambda: [('c', True), ('d', False)]) == ['c']


def test_a_table_of_only_paused_channels_does_not_fall_back():
    assert telegram_channels('a', load=lambda: [('d', False)]) == []


def test_a_database_error_falls_back_to_the_env_variable():
    def broken():
        raise RuntimeError('down')

    assert telegram_channels('a', load=broken) == ['a']
