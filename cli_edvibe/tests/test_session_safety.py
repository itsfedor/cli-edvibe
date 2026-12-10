"""Offline regression tests for session preservation and ambiguous RPC timeouts."""
import json

import pytest
from click.testing import CliRunner

from cli_edvibe import edvibe_cli
from cli_edvibe.core import client


def test_failed_login_keeps_existing_cache(tmp_path, monkeypatch):
    path = tmp_path / 'session.json'
    original = json.dumps({'token': 'old', 'user': {'Id': 1}})
    path.write_text(original)
    monkeypatch.setattr(client.EdvibeSession, '_mint_token', lambda self: 'new')
    def fail(*args, **kwargs):
        raise client.EdvibeError('simulated failed login')
    monkeypatch.setattr(client.EdvibeSession, 'rpc', fail)
    result = CliRunner().invoke(edvibe_cli.cli, ['--session', str(path), '--email', 'example@example.invalid', '--password', 'fake', 'login'])
    assert result.exit_code == 1
    assert path.exists() and path.read_text() == original


def test_forced_login_replaces_cache_after_success(tmp_path, monkeypatch):
    path = tmp_path / 'session.json'
    path.write_text(json.dumps({'token': 'old', 'user': {'Id': 1}}))
    monkeypatch.setattr(client.EdvibeSession, '_mint_token', lambda self: setattr(self, 'token', 'new') or 'new')
    def rpc(self, controller, method, project, value=None):
        if method == 'GetAccountRoles':
            return {'IsSuccess': True, 'Value': [1]}
        assert method == 'Login'
        return {'IsSuccess': True, 'Value': {'Id': 2, 'FullName': 'New'}}
    monkeypatch.setattr(client.EdvibeSession, 'rpc', rpc)
    result = CliRunner().invoke(edvibe_cli.cli, ['--session', str(path), '--email', 'example@example.invalid', '--password', 'fake', 'login'])
    assert result.exit_code == 0, result.output
    assert json.loads(path.read_text()) == {'token': 'new', 'user': {'Id': 2, 'FullName': 'New'}}


def test_silent_rpc_is_not_replayed(tmp_path, monkeypatch):
    session = client.EdvibeSession(session_path=str(tmp_path / 'session.json'))
    session.token = 'test'
    sent = []
    class Socket:
        def send(self, payload): sent.append(payload)
        def recv(self): raise client.websocket.WebSocketTimeoutException('timeout')
    monkeypatch.setattr(session, '_connect', lambda: Socket())
    monkeypatch.setattr(session._pacer, 'wait', lambda: None)
    with pytest.raises(client.EdvibeError, match='no reply'):
        session.rpc('SomeController', 'SomeWrite', 'Test')
    assert len(sent) == 1


def test_silent_cached_session_does_not_trigger_login(tmp_path, monkeypatch):
    path = tmp_path / 'session.json'
    original = json.dumps({'token': 'old', 'user': {'Id': 1}})
    path.write_text(original)
    session = client.EdvibeSession(email='x', password='y', session_path=str(path))
    def no_reply():
        raise client.EdvibeNoReply('no reply')
    monkeypatch.setattr(session, 'get_current_user', no_reply)
    monkeypatch.setattr(session, '_mint_token', lambda: pytest.fail('must not log in'))
    with pytest.raises(client.EdvibeNoReply):
        session.authenticate()
    assert path.read_text() == original


def test_doctor_does_not_recommend_login_for_no_reply(tmp_path, monkeypatch):
    path = tmp_path / 'session.json'
    path.write_text('{}')
    def no_reply(self):
        raise client.EdvibeNoReply('no reply')
    monkeypatch.setattr(client.EdvibeSession, 'authenticate', no_reply)
    result = CliRunner().invoke(edvibe_cli.cli, ['--session', str(path), 'doctor'])
    assert result.exit_code == 1
    assert 'no reply' in result.output
    assert 'run `cli-edvibe login`' not in result.output


def test_importer_requires_valid_tls_certificates():
    import ssl
    from cli_edvibe.core import test_english
    assert test_english.SSL_CTX.check_hostname is True
    assert test_english.SSL_CTX.verify_mode == ssl.CERT_REQUIRED


def test_json_errors_are_machine_readable_without_tracebacks(monkeypatch):
    def fail(self):
        raise client.EdvibeNoReply('no reply')
    monkeypatch.setattr(client.EdvibeSession, 'authenticate', fail)
    result = CliRunner().invoke(edvibe_cli.cli, ['--json', 'whoami'])
    assert result.exit_code == 1
    assert json.loads(result.output) == {'ok': False, 'error': 'no reply'}
    assert 'Traceback' not in result.output
