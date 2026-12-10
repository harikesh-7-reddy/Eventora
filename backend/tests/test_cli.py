import sys
from unittest.mock import patch
import pytest
from eventora.cli import main
from eventora.db import Database


def test_create_admin_and_seed_demo(tmp_path, monkeypatch):
    path = tmp_path / 'cli.sqlite3'
    monkeypatch.setenv('EVENTORA_DB', str(path))
    monkeypatch.setattr(sys, 'argv', ['eventora.cli', 'create-admin', 'admin@example.com'])
    with patch('getpass.getpass', side_effect=['AdminPass123!', 'AdminPass123!']):
        main()
    with Database(path).connect() as conn:
        assert conn.execute('SELECT role FROM users').fetchone()['role'] == 'admin'
    monkeypatch.setattr(sys, 'argv', ['eventora.cli', 'seed-demo'])
    main(); main()
    with Database(path).connect() as conn:
        assert conn.execute('SELECT COUNT(*) FROM events').fetchone()[0] == 6


def test_create_admin_password_mismatch(tmp_path, monkeypatch):
    monkeypatch.setenv('EVENTORA_DB', str(tmp_path / 'cli.sqlite3'))
    monkeypatch.setattr(sys, 'argv', ['eventora.cli', 'create-admin', 'admin@example.com'])
    with patch('getpass.getpass', side_effect=['one', 'two']), pytest.raises(SystemExit):
        main()
