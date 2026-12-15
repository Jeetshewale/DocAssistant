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
