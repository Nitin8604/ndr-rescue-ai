from sqlalchemy import inspect, text

from database import engine


def test_database_connection():

    with engine.connect() as connection:

        result = connection.execute(
            text("SELECT 1")
        )

        assert result.scalar() == 1


def test_required_tables():

    inspector = inspect(engine)

    tables = set(
        inspector.get_table_names(schema="public")
    )

    expected_tables = {
        "shipments",
        "ndr_events",
        "conversations",
        "messages",
        "tms_actions",
        "audit_logs"
    }

    assert expected_tables.issubset(tables)


def test_idempotency_constraint():

    inspector = inspect(engine)

    constraints = inspector.get_unique_constraints(
        "tms_actions",
        schema="public"
    )

    assert any(
        constraint["column_names"] == ["idempotency_key"]
        for constraint in constraints
    )


def test_row_level_security():

    with engine.connect() as connection:

        result = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM pg_tables
                WHERE schemaname = 'public'
                AND rowsecurity = true
                AND tablename IN (
                    'shipments',
                    'ndr_events',
                    'conversations',
                    'messages',
                    'tms_actions',
                    'audit_logs'
                )
            """)
        )

        assert result.scalar() == 6
