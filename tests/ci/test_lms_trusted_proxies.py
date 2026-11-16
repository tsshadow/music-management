"""LMS looks behind the same proxies nginx does, and no others (issue #13).

LMS reads `behind-reverse-proxy` and `trusted-proxies` from LMS_BEHIND_REVERSE_PROXY and
LMS_TRUSTED_PROXIES (core/impl/Config.cpp). The lms stack sets them so LMS trusts loopback, the
Docker networks and NGINX_TRUSTED_PROXY: the set nginx's `location /muma/api/` trusts. A LAN
range or a /0 there would let any client name its own address to the login throttles.
"""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
LMS_STACK = ROOT / 'services' / 'music-management-server' / 'docker-compose.yml'
TEST_STACK = ROOT / 'docker' / 'compose.test.yml'
CONF = ROOT / 'services' / 'music-management-server' / 'nginx' / 'reverse-proxy.conf'
NGINX_VARIABLE = '${NGINX_TRUSTED_PROXY:-}'


def _environment(compose_file, service):
    """The environment of one service as a dict, whether the file writes a list or a mapping."""
    env = yaml.safe_load(compose_file.read_text(encoding='utf-8'))['services'][service]['environment']
    if isinstance(env, dict):
        return {key: str(value) for key, value in env.items()}
    return dict(item.split('=', 1) for item in env)


def _nginx_trusted():
    """The set_real_ip_from entries of nginx's `location /muma/api/` block."""
    text = CONF.read_text(encoding='utf-8')
    match = re.search(r'location /muma/api/ \{(.*?)\n    \}', text, re.S)
    assert match, 'no location /muma/api/ block in reverse-proxy.conf'
    return re.findall(r'set_real_ip_from\s+([^;]+);', match.group(1))


def _entries(value):
    """The non-empty comma separated entries, the way Config::visitStrings splits them."""
    return [entry.strip() for entry in value.split(',') if entry.strip()]


def test_lms_stack_looks_behind_a_proxy_by_default():
    assert _environment(LMS_STACK, 'lms')['LMS_BEHIND_REVERSE_PROXY'] == '${LMS_BEHIND_REVERSE_PROXY:-true}'


def test_lms_stack_trusts_what_nginx_trusts():
    value = _environment(LMS_STACK, 'lms')['LMS_TRUSTED_PROXIES']
    entries = _entries(value)
    assert entries[-1] == NGINX_VARIABLE
    assert entries[:-1] == _nginx_trusted() == ['127.0.0.1', '::1', '172.16.0.0/12']


def test_lms_stack_uses_flat_interpolation_only():
    # docker-compose v1, which production runs, renders ${A:-${B}} as the literal "${B}".
    value = _environment(LMS_STACK, 'lms')['LMS_TRUSTED_PROXIES']
    assert not re.search(r'\$\{[^}]*\$\{', value)


def test_no_lan_range_or_every_peer_is_trusted():
    for compose_file, service in ((LMS_STACK, 'lms'), (TEST_STACK, 'music-management-server')):
        for entry in _entries(_environment(compose_file, service)['LMS_TRUSTED_PROXIES']):
            assert not entry.endswith('/0'), entry
            assert not re.match(r'(10|192\.168)\.', entry), entry


def test_test_stack_runs_with_the_setting_on():
    env = _environment(TEST_STACK, 'music-management-server')
    assert env['LMS_BEHIND_REVERSE_PROXY'] == 'true'
    assert _entries(env['LMS_TRUSTED_PROXIES']) == ['127.0.0.1', '::1', '172.16.0.0/12']
