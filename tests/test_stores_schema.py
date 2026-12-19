"""B8 regression tests: SQLite schema versioning + WAL mode.

Databases are versioned via PRAGMA user_version. Opening a database
written by a NEWER schema version fails closed (StoreSchemaError); a
legacy database (version 0) is stamped with the current version. WAL
mode and busy_timeout are set on every connection.
"""

import sqlite3

import pytest


class TestSchemaVersioning:
    def test_new_db_is_stamped_with_current_version(self, tmp_path):
        from ucies.models import MemoryClass
        from ucies.stores import SCHEMA_VERSION, STORE_CONFIGS, BaseStore

        store = BaseStore(STORE_CONFIGS[MemoryClass.MEM_W], base_dir=tmp_path)
        with store._connection() as conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
        assert version == SCHEMA_VERSION

    def test_older_db_is_upgraded_and_usable(self, tmp_path):
        from ucies.models import MemoryClass
        from ucies.stores import SCHEMA_VERSION, STORE_CONFIGS, BaseStore

        config = STORE_CONFIGS[MemoryClass.MEM_W]
        db_path = tmp_path / config.db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)

        # Create a legacy database with version 0 (pre-versioning)
        conn = sqlite3.connect(db_path)
        conn.executescript(config.schema)
        conn.commit()
        conn.close()

        store = BaseStore(config, base_dir=tmp_path)
        with store._connection() as conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
        assert version == SCHEMA_VERSION

    def test_newer_db_is_refused(self, tmp_path):
        from ucies.models import MemoryClass
        from ucies.stores import SCHEMA_VERSION, STORE_CONFIGS, BaseStore, StoreSchemaError

        config = STORE_CONFIGS[MemoryClass.MEM_W]
        db_path = tmp_path / config.db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)

        # Create a database with a newer schema version
        conn = sqlite3.connect(db_path)
        conn.executescript(config.schema)
        conn.execute(
            f"PRAGMA user_version = {SCHEMA_VERSION + 1}"
        )  # euron: ignore-security - test constant
        conn.commit()
        conn.close()

        with pytest.raises(StoreSchemaError, match="schema version"):
            BaseStore(config, base_dir=tmp_path)

    def test_version_mismatch_message_is_clear(self, tmp_path):
        from ucies.models import MemoryClass
        from ucies.stores import STORE_CONFIGS, BaseStore, StoreSchemaError

        config = STORE_CONFIGS[MemoryClass.MEM_E]
        db_path = tmp_path / config.db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(db_path)
        conn.executescript(config.schema)
        conn.execute("PRAGMA user_version = 999")
        conn.commit()
        conn.close()

        with pytest.raises(StoreSchemaError, match="999"):
            BaseStore(config, base_dir=tmp_path)


class TestWALMode:
    def test_wal_mode_is_set(self, tmp_path):
        from ucies.models import MemoryClass
        from ucies.stores import STORE_CONFIGS, BaseStore

        store = BaseStore(STORE_CONFIGS[MemoryClass.MEM_W], base_dir=tmp_path)
        with store._connection() as conn:
            mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        assert mode.lower() == "wal"

    def test_busy_timeout_is_set(self, tmp_path):
        from ucies.models import MemoryClass
        from ucies.stores import STORE_CONFIGS, BaseStore

        store = BaseStore(STORE_CONFIGS[MemoryClass.MEM_W], base_dir=tmp_path)
        with store._connection() as conn:
            timeout = conn.execute("PRAGMA busy_timeout").fetchone()[0]
        assert timeout == 5000
