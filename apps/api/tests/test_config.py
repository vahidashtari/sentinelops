from sentinelops_api.config import Settings


def test_database_url_can_be_loaded_from_environment(monkeypatch) -> None:
    database_url = "postgresql+psycopg://user:password@database:5432/test"
    monkeypatch.setenv("DATABASE_URL", database_url)

    settings = Settings(_env_file=None)

    assert settings.database_url == database_url
