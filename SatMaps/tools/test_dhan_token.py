"""Token helper contract: temporary .env files and fake HTTP only."""
import base64
import datetime as dt
import io
import json
import os
import sys
import urllib.error
import urllib.parse
import warnings

import pytest

sys.path.insert(0, os.path.dirname(__file__))
import dhan_token as D

TOKEN = 'test-access-token-NEVER-PRINT'
NEW = 'replacement-access-token-NEVER-PRINT'
PIN = '931427'
CODE = '287082'
SECRET = 'GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ'
NOW = dt.datetime(2026, 10, 26, 12, tzinfo=dt.timezone.utc)


class Response:
    def __init__(self, payload, code=200):
        self.payload, self.status = payload, code

    def read(self):
        return json.dumps(self.payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeOpener:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.requests = []

    def __call__(self, req, timeout=None):
        assert timeout == 15
        self.requests.append(req)
        assert self.answers, 'unexpected request (URL withheld)'
        value = self.answers.pop(0)
        if isinstance(value, Exception):
            raise value
        return value if isinstance(value, Response) else Response(value)


@pytest.fixture(autouse=True)
def isolate(monkeypatch):
    monkeypatch.setattr(D, '_now', lambda: NOW)
    monkeypatch.setattr(D, '_warned', False)
    # A missing injection is a hard failure, never a real request.
    monkeypatch.setattr(D, '_default_open', lambda *a, **kw: pytest.fail('real network forbidden'))


def expiry(hours=24):
    return (NOW + dt.timedelta(hours=hours)).isoformat()


def profile(hours=24, **extra):
    return dict(tokenValidity=expiry(hours), dataPlan='Active', dataValidity='2026-11-01', **extra)


def env(tmp_path, extra='', token=TOKEN):
    p = tmp_path / '.env'
    p.write_bytes(f'# retained\r\nDHAN_CLIENT_ID=1000000042\r\nDHAN_ACCESS_TOKEN={token}\r\n{extra}'.encode())
    return p


def http401():
    return urllib.error.HTTPError('https://example.invalid/' + TOKEN, 401, PIN + CODE, {}, io.BytesIO(TOKEN.encode()))


def test_rfc6238_vector_and_base32_normalisation():
    assert base64.b32decode(SECRET) == b'12345678901234567890'
    assert D.totp(SECRET, 59) == CODE
    assert D.totp(' '.join(SECRET.lower().rstrip('=')), 59) == CODE


def test_env_rewrite_is_byte_preserving_and_atomic(tmp_path, monkeypatch):
    p = tmp_path / '.env'
    original = b'\xef\xbb\xbf# comment\r\nOTHER="keep # this"\n DHAN_ACCESS_TOKEN = old\r\n\r\nDHAN_TOKEN_EXPIRY=old\nLAST=unchanged'
    p.write_bytes(original)
    calls = []
    replace = os.replace

    def checked_replace(src, dst):
        assert os.path.dirname(src) == str(tmp_path)
        assert p.read_bytes() == original
        assert NEW.encode() in open(src, 'rb').read()
        calls.append((src, dst))
        replace(src, dst)

    monkeypatch.setattr(D.os, 'replace', checked_replace)
    D.write_token(p, NEW, expiry())
    expected = original.replace(b' DHAN_ACCESS_TOKEN = old', ('DHAN_ACCESS_TOKEN=' + NEW).encode()).replace(b'DHAN_TOKEN_EXPIRY=old', ('DHAN_TOKEN_EXPIRY=' + expiry()).encode())
    assert p.read_bytes() == expected
    assert len(calls) == 1
    assert list(tmp_path.iterdir()) == [p]


def test_env_append_and_failed_replace_cleanup(tmp_path, monkeypatch):
    p = tmp_path / '.env'
    p.write_bytes(b'# untouched\r\nOTHER=yes')
    D.write_token(p, NEW, expiry())
    assert p.read_bytes() == (b'# untouched\r\nOTHER=yes\r\n' + f'DHAN_ACCESS_TOKEN={NEW}\r\nDHAN_TOKEN_EXPIRY={expiry()}\r\n'.encode())
    # Renewal needs a client ID; without it the test never reaches os.replace.
    with p.open('ab') as fh:
        fh.write(b'DHAN_CLIENT_ID=1000000042\r\n')
    before = p.read_bytes()
    attempts = []
    def fail_replace(src, dst):
        assert p.read_bytes() == before
        assert os.path.exists(src)
        attempts.append((src, dst))
        raise OSError(TOKEN)
    monkeypatch.setattr(D.os, 'replace', fail_replace)
    opener = FakeOpener(profile(1), {'accessToken': TOKEN})
    result = D.renew(p, opener, quiet=True)
    assert result['status'] == 'ERROR' and TOKEN not in str(result)
    assert len(attempts) == 1 and len(opener.requests) == 2
    assert p.read_bytes() == before and list(tmp_path.iterdir()) == [p]


def test_status_prints_only_safe_profile_fields(tmp_path, capsys):
    p = env(tmp_path)
    op = FakeOpener(profile(23, accessToken=TOKEN))
    r = D.status(p, op)
    out = capsys.readouterr().out
    assert r['status'] == 'VALID' and r['hours_remaining'] == 23
    assert 'VALID' in out and '23.00' in out and 'Active' in out and '2026-11-01' in out
    assert TOKEN not in out + str(r)
    assert op.requests[0].full_url.endswith('/v2/profile')
    assert dict((k.lower(), v) for k, v in op.requests[0].header_items())['access-token'] == TOKEN


def test_renew_skips_with_plenty_of_time_and_at_boundary(tmp_path):
    p = env(tmp_path)
    before = p.read_bytes()
    for hours in (23, 20):
        op = FakeOpener(profile(hours))
        assert D.renew(p, op, quiet=True)['status'] == 'VALID'
        assert len(op.requests) == 1 and p.read_bytes() == before


@pytest.mark.parametrize('shape', ['accessToken', 'token', 'data.accessToken', 'data.token'])
@pytest.mark.parametrize('with_expiry', [False, True])
def test_renew_response_shapes(tmp_path, shape, with_expiry):
    p = env(tmp_path)
    payload = {shape.split('.')[-1]: NEW}
    if with_expiry:
        payload['expiryTime'] = expiry()
    if shape.startswith('data.'):
        payload = {'data': payload}
    op = FakeOpener(profile(19), payload)
    r = D.renew(p, op, quiet=True)
    assert r['status'] == 'RENEWED' and r['valid_until'] == expiry()
    assert D.read_env(p)['DHAN_ACCESS_TOKEN'] == NEW
    req = op.requests[-1]
    headers = {k.lower(): v for k, v in req.header_items()}
    assert req.get_method() == 'GET' and req.full_url == D.API + '/RenewToken'
    assert headers['access-token'] == TOKEN and headers['dhanclientid'] == '1000000042'


def test_unparseable_renew_reports_keys_only(tmp_path, capsys):
    p = env(tmp_path, f'DHAN_PIN={PIN}\r\nDHAN_TOTP_SECRET={SECRET}\r\n')
    before = p.read_bytes()
    r = D.renew(p, FakeOpener(profile(1), {'data': {'unexpected': NEW}, 'message': TOKEN, PIN: CODE}))
    out = capsys.readouterr().out + str(r)
    assert r['status'] == 'ERROR' and 'RENEW_UNPARSEABLE' in out
    assert 'unexpected' in out and 'data' in out and 'run login' in out
    assert all(x not in out for x in (TOKEN, NEW, PIN, CODE, SECRET))
    assert p.read_bytes() == before


@pytest.mark.parametrize('command', ['status', 'renew', 'ensure'])
def test_401_is_expired_with_plain_action(tmp_path, capsys, command):
    p = env(tmp_path)
    r = getattr(D, command)(p, FakeOpener(http401()))
    out = capsys.readouterr()
    assert r['status'] == 'EXPIRED' and r['message'] == D.EXPIRED_MESSAGE
    if command == 'renew':
        assert out.out.strip() == D.EXPIRED_MESSAGE
    elif command == 'status':
        assert out.out.strip() == 'EXPIRED\n' + D.EXPIRED_MESSAGE
    assert all(x not in out.out + out.err + str(r) for x in (TOKEN, PIN, CODE))


@pytest.mark.parametrize('command', ['renew', 'login', 'set_token', 'ensure'])
def test_network_error_leaves_env_and_output_clean(tmp_path, monkeypatch, capsys, command):
    p = env(tmp_path, f'DHAN_PIN={PIN}\r\nDHAN_TOTP_SECRET={SECRET}\r\n')
    monkeypatch.setattr(D.getpass, 'getpass', lambda *a: NEW)
    before = p.read_bytes()
    err = urllib.error.URLError('https://example.invalid/?pin=' + PIN + '&totp=' + CODE + '&token=' + TOKEN)
    r = getattr(D, command)(p, FakeOpener(err))
    captured = capsys.readouterr()
    assert r['status'] == 'ERROR' and p.read_bytes() == before
    assert all(x not in captured.out + captured.err + str(r) for x in (TOKEN, NEW, PIN, CODE, SECRET))


def test_login_hidden_prompts_query_post_and_status(tmp_path, monkeypatch, capsys):
    p = env(tmp_path)
    prompts = []
    def hidden(prompt):
        prompts.append(prompt)
        return PIN if len(prompts) == 1 else CODE
    monkeypatch.setattr(D.getpass, 'getpass', hidden)
    op = FakeOpener({'accessToken': NEW, 'expiryTime': expiry()}, profile())
    r = D.login(p, op)
    req = op.requests[0]
    assert req.get_method() == 'POST' and req.data is None
    assert urllib.parse.parse_qs(urllib.parse.urlsplit(req.full_url).query) == dict(dhanClientId=['1000000042'], pin=[PIN], totp=[CODE])
    assert len(prompts) == 2 and r['status'] == 'LOGGED_IN'
    assert D.read_env(p)['DHAN_ACCESS_TOKEN'] == NEW
    out = capsys.readouterr().out
    assert 'Logged in. Token valid until ' in out and 'VALID' in out
    assert all(x not in out + str(r) for x in (TOKEN, NEW, PIN, CODE, SECRET))


def test_optin_warning_once_and_ensure_never_prompts(tmp_path, monkeypatch, capsys):
    p = env(tmp_path, f'DHAN_PIN={PIN}\r\nDHAN_TOTP_SECRET={SECRET}\r\n')
    monkeypatch.setattr(D.getpass, 'getpass', lambda *a: pytest.fail('must not prompt'))
    op = FakeOpener(http401(), {'accessToken': NEW, 'expiryTime': expiry()}, profile())
    assert D.ensure(p, op)['status'] == 'LOGGED_IN'
    D.login(p, FakeOpener({'accessToken': NEW, 'expiryTime': expiry()}, profile()))
    assert capsys.readouterr().out.count('full account access') == 1


@pytest.mark.parametrize('hours,expected', [(23, 'VALID'), (1, 'RENEWED'), (-1, 'EXPIRED')])
def test_ensure_valid_renew_expired_without_prompts(tmp_path, monkeypatch, hours, expected):
    p = env(tmp_path)
    monkeypatch.setattr(D.getpass, 'getpass', lambda *a: pytest.fail('must not prompt'))
    op = FakeOpener(profile(hours), {'token': NEW})
    assert D.ensure(p, op)['status'] == expected


def test_missing_configuration_never_calls_network_or_prompts(tmp_path, monkeypatch):
    p = tmp_path / 'absent.env'
    monkeypatch.setattr(D.getpass, 'getpass', lambda *a: pytest.fail('must not prompt'))
    assert D.ensure(p, FakeOpener())['status'] == 'NOT_CONFIGURED'


def test_set_token_refuses_invalid_and_accepts_valid(tmp_path, monkeypatch):
    p = env(tmp_path)
    before = p.read_bytes()
    monkeypatch.setattr(D.getpass, 'getpass', lambda *a: NEW)
    assert D.set_token(p, FakeOpener(http401()))['status'] == 'EXPIRED'
    assert p.read_bytes() == before
    assert D.set_token(p, FakeOpener(profile()))['status'] == 'VALID'
    assert D.read_env(p)['DHAN_ACCESS_TOKEN'] == NEW


@pytest.mark.parametrize('command', ['login', 'set_token'])
def test_unexpected_exceptions_never_escape(tmp_path, monkeypatch, capsys, command):
    p = env(tmp_path)
    before = p.read_bytes()
    monkeypatch.setattr(D.getpass, 'getpass', lambda *a: (_ for _ in ()).throw(RuntimeError(TOKEN + PIN + CODE)))
    r = getattr(D, command)(p, FakeOpener())
    captured = capsys.readouterr()
    assert r['status'] == 'ERROR' and p.read_bytes() == before
    assert all(x not in captured.out + captured.err + str(r) for x in (TOKEN, PIN, CODE))


def test_cli_exit_codes(tmp_path):
    p = env(tmp_path)
    assert D.main(['status'], env_path=p, opener=FakeOpener(profile())) == 0
    assert D.main(['status'], env_path=p, opener=FakeOpener(http401())) == 2
    assert D.main(['status'], env_path=p, opener=FakeOpener(TimeoutError(TOKEN))) == 1
    assert D.main(['status'], env_path=tmp_path / 'missing', opener=FakeOpener()) == 2


def test_login_profile_network_failure_does_not_commit(tmp_path, monkeypatch, capsys):
    p = env(tmp_path, f'DHAN_PIN={PIN}\r\nDHAN_TOTP_SECRET={SECRET}\r\n')
    before = p.read_bytes()
    monkeypatch.setattr(D.getpass, 'getpass', lambda *a: pytest.fail('must not prompt'))
    op = FakeOpener({'accessToken': NEW, 'expiryTime': expiry()}, TimeoutError(NEW + PIN + CODE))
    assert D.login(p, op)['status'] == 'ERROR'
    captured = capsys.readouterr()
    assert p.read_bytes() == before
    assert all(x not in captured.out + captured.err for x in (TOKEN, NEW, PIN, CODE, SECRET))


def test_echoed_profile_values_and_cli_arguments_are_redacted(tmp_path, monkeypatch, capsys):
    p = env(tmp_path)
    monkeypatch.setattr(D.getpass, 'getpass', lambda prompt: PIN if 'PIN' in prompt else CODE)
    payload = profile()
    payload.update(dataPlan=PIN, dataValidity=CODE)
    assert D.login(p, FakeOpener({'accessToken': NEW}, payload))['status'] == 'LOGGED_IN'
    with pytest.raises(SystemExit) as exc:
        D.main(['login', TOKEN], env_path=p, opener=FakeOpener())
    assert exc.value.code == 1
    captured = capsys.readouterr()
    assert all(x not in captured.out + captured.err for x in (TOKEN, NEW, PIN, CODE, SECRET))


def test_getpass_echo_fallback_is_refused(tmp_path, monkeypatch, capsys):
    p = env(tmp_path)
    def echo_fallback(prompt):
        warnings.warn(TOKEN, D.getpass.GetPassWarning)
        pytest.fail('must stop before an echoed read')
    monkeypatch.setattr(D.getpass, 'getpass', echo_fallback)
    assert D.login(p, FakeOpener())['status'] == 'ERROR'
    captured = capsys.readouterr()
    assert TOKEN not in captured.out + captured.err


@pytest.mark.parametrize('payload', [[], None, 'not an object'])
def test_non_object_renew_is_unparseable(tmp_path, payload):
    p = env(tmp_path)
    before = p.read_bytes()
    r = D.renew(p, FakeOpener(profile(1), payload), quiet=True)
    assert r['status'] == 'ERROR' and 'RENEW_UNPARSEABLE' in r['message']
    assert p.read_bytes() == before


def test_default_transport_refuses_redirects():
    req = D.urllib.request.Request(D.AUTH + '?pin=' + PIN + '&totp=' + CODE)
    with pytest.raises(urllib.error.URLError) as exc:
        D._NoRedirect().redirect_request(req, None, 302, TOKEN, {}, 'https://example.invalid')
    assert all(x not in str(exc.value) for x in (TOKEN, PIN, CODE))


def test_ensure_can_log_in_without_an_initial_token(tmp_path, monkeypatch):
    p = env(tmp_path, f'DHAN_PIN={PIN}\r\nDHAN_TOTP_SECRET={SECRET}\r\n', token='')
    monkeypatch.setattr(D.getpass, 'getpass', lambda *a: pytest.fail('must not prompt'))
    op = FakeOpener({'accessToken': NEW, 'expiryTime': expiry()}, profile())
    assert D.ensure(p, op)['status'] == 'LOGGED_IN'
    assert D.read_env(p)['DHAN_ACCESS_TOKEN'] == NEW


def test_ensure_can_log_in_after_renewal_401(tmp_path, monkeypatch):
    p = env(tmp_path, f'DHAN_PIN={PIN}\r\nDHAN_TOTP_SECRET={SECRET}\r\n')
    monkeypatch.setattr(D.getpass, 'getpass', lambda *a: pytest.fail('must not prompt'))
    op = FakeOpener(profile(1), http401(), {'accessToken': NEW}, profile())
    assert D.ensure(p, op)['status'] == 'LOGGED_IN'


@pytest.mark.parametrize('bad_pin,bad_code', [('not-digits', CODE), (PIN, '12345'), (PIN, '１２３４５６')])
def test_invalid_login_fields_do_not_call_network(tmp_path, monkeypatch, capsys, bad_pin, bad_code):
    p = env(tmp_path)
    before = p.read_bytes()
    monkeypatch.setattr(D.getpass, 'getpass', lambda prompt: bad_pin if 'PIN' in prompt else bad_code)
    op = FakeOpener()
    assert D.login(p, op)['status'] == 'ERROR'
    assert not op.requests and p.read_bytes() == before
    captured = capsys.readouterr()
    assert bad_pin not in captured.out + captured.err and bad_code not in captured.out + captured.err


def test_invalid_totp_secret_exception_does_not_echo_input():
    invalid = SECRET + '-invalid-' + PIN
    with pytest.raises(ValueError) as exc:
        D.totp(invalid, 59)
    assert invalid not in str(exc.value) and PIN not in str(exc.value)


def test_freshness_keeps_safe_token_source_on_success_and_failure(tmp_path, monkeypatch):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'web', 'tools'))
    import stamps as S
    monkeypatch.setattr(S, 'source_dates', lambda data_dir: {})
    monkeypatch.setattr(S, 'FILES', {})
    monkeypatch.setattr(S, 'SCREENS', {})
    day = dt.date(2026, 10, 26)
    S.write_dhan_token(str(tmp_path), {'status': 'EXPIRED', 'message': TOKEN, 'accessToken': NEW, 'valid_until': PIN})
    result = S.write_freshness(str(tmp_path), day, 'test')
    source = result['sources']['dhanToken']
    assert source['label'] == 'Dhan token' and source['message'] == D.EXPIRED_MESSAGE
    assert source['token_status'] == 'EXPIRED' and source['status'] == 'stale'
    S.write_failure(str(tmp_path), day, 'failure', 'fake price failure')
    result = S.read_freshness(str(tmp_path))
    assert result['sources']['dhanToken'] == source
    assert all(x not in json.dumps(result) for x in (TOKEN, NEW, PIN))


def test_nightly_calls_ensure_and_survives_secret_bearing_exceptions(tmp_path, monkeypatch, capsys):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'web', 'tools'))
    import refresh_all as R
    monkeypatch.setattr(R, 'DATA', str(tmp_path))
    monkeypatch.setattr(R, 'log', print)
    calls = []
    def fake_ensure():
        calls.append(1)
        return dict(status='VALID', valid_until=expiry(), message=TOKEN)
    monkeypatch.setattr(D, 'ensure', fake_ensure)
    R.refresh_dhan_token()
    assert len(calls) == 1
    assert R.stamps.read_freshness(str(tmp_path))['sources']['dhanToken']['token_status'] == 'VALID'
    monkeypatch.setattr(D, 'ensure', lambda: (_ for _ in ()).throw(RuntimeError(TOKEN + PIN + CODE)))
    R.refresh_dhan_token()
    result = R.stamps.read_freshness(str(tmp_path))
    assert result['sources']['dhanToken']['token_status'] == 'ERROR'
    captured = capsys.readouterr()
    assert all(x not in captured.out + captured.err + json.dumps(result) for x in (TOKEN, PIN, CODE))

