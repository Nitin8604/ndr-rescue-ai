from sqlalchemy import inspect, text

from database import engine, Base

import models


def initialize_database():

    print("Initializing database...")

    with engine.begin() as connection:

        Base.metadata.create_all(bind=connection)

        # Prevent public API access to internal tables
        for table in Base.metadata.sorted_tables:

            connection.execute(
                text(
                    f'ALTER TABLE public."{table.name}" '
                    'ENABLE ROW LEVEL SECURITY'
                )
            )

            connection.execute(
                text(
                    f'REVOKE ALL ON TABLE public."{table.name}" '
                    'FROM anon, authenticated'
                )
            )

    inspector = inspect(engine)

    tables = inspector.get_table_names(
        schema="public"
    )

    print("\nDatabase tables created successfully!")

    for table in sorted(tables):
        print("-", table)

    print("\nTotal public tables:", len(tables))


if __name__ == "__main__":

    initialize_database()

    engine.dispose()
