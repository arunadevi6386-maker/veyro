from services.database_backend import detect_database_backend


def test_database_backend_defaults_to_sqlite():
    assert detect_database_backend("") == "sqlite"


def test_database_backend_detects_postgresql():
    assert (
        detect_database_backend(
            "postgresql://user:password@localhost:5432/veyro"
        )
        == "postgresql"
    )


def test_database_backend_accepts_legacy_postgres_scheme():
    assert (
        detect_database_backend(
            "postgres://user:password@localhost:5432/veyro"
        )
        == "postgresql"
    )


def test_database_backend_does_not_treat_random_url_as_postgresql():
    assert detect_database_backend("https://example.com/database") == "sqlite"