from docassist.config import Settings


def test_database_url_is_built_from_parts_and_hides_password():
    s = Settings(
        _env_file=None,
        gemini_api_key="k",
        gemini_model="m",
        embedding_model="e",
        postgres_user="u",
        postgres_password="secret",
        postgres_db="d",
    )
    assert s.database_url.password == "secret"
    assert "secret" not in str(s.database_url)


def test_sslmode_is_added_to_the_database_url():
    from docassist.config import Settings

    settings = Settings(
        _env_file=None,
        gemini_api_key="x",
        gemini_model="m",
        embedding_model="e",
        postgres_user="u",
        postgres_password="p",
        postgres_db="d",
        postgres_sslmode="require",
    )
    assert "sslmode=require" in str(settings.database_url)
