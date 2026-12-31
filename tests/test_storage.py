from dnsbot import storage


def test_database_initializes(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATABASE_PATH", tmp_path / "test.db")
    storage.initialize()
    assert storage.dns_servers()
    assert storage.sites()
