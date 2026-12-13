"""Store local catalog provenance and publish extracted pages atomically."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import text

from backend.db import SessionFactory

_FIELDS = "id, brand, edition, source_url, sha256, status, page_count, pages_without_text, created_at"


def upload_dir() -> Path:
    """Return the directory shared by the API and worker."""
    return Path(os.getenv("CATALOG_UPLOAD_DIR", "/var/lib/hardware-store/catalogs"))


def register(
    brand: str, edition: str, source_url: str, digest: str, key: str, user_id: int
) -> dict:
    """Reuse an identical upload for this brand, preserving original provenance."""
    with SessionFactory.begin() as session:
        params = dict(
            brand=brand,
            edition=edition,
            url=source_url,
            digest=digest,
            key=key,
            user=user_id,
        )
        row = (
            session.execute(
                text(f"""
            INSERT INTO catalogs (brand, edition, source_url, sha256, storage_key, uploaded_by)
            VALUES (:brand, :edition, :url, :digest, :key, :user)
            ON CONFLICT (brand, sha256) DO NOTHING
            RETURNING {_FIELDS}
        """),
                params,
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            row = (
                session.execute(
                    text(
                        f"SELECT {_FIELDS} FROM catalogs WHERE brand=:brand AND sha256=:digest"
                    ),
                    params,
                )
                .mappings()
                .one()
            )
            (upload_dir() / key).unlink()
        return dict(row)


def read_catalog(catalog_id: int) -> dict | None:
    """Return public catalog metadata without exposing filesystem paths."""
    with SessionFactory() as session:
        row = (
            session.execute(
                text(f"SELECT {_FIELDS} FROM catalogs WHERE id=:id"), {"id": catalog_id}
            )
            .mappings()
            .one_or_none()
        )
        return dict(row) if row else None


def read_page(catalog_id: int, number: int) -> str | None:
    """Return native page text, including an empty string for a blank page."""
    with SessionFactory() as session:
        return session.scalar(
            text(
                "SELECT content FROM catalog_pages WHERE catalog_id=:id AND page_number=:number"
            ),
            dict(id=catalog_id, number=number),
        )


def process_catalog() -> bool:
    """Lock one pending document only; a worker crash releases it for retry."""
    with SessionFactory.begin() as session:
        row = session.execute(
            text("""
            SELECT id, storage_key FROM catalogs WHERE status='pending'
            ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED
        """)
        ).one_or_none()
        if row is None:
            return False
        with TemporaryDirectory() as directory:
            try:
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "backend.ingestion.catalog_pdf",
                        str(upload_dir() / row.storage_key),
                        directory,
                    ],
                    timeout=120,
                    check=True,
                )
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                session.execute(
                    text("UPDATE catalogs SET status='failed' WHERE id=:id"),
                    {"id": row.id},
                )
                return True
            pages = list(Path(directory).glob("*.txt"))
            blank = 0
            for page in pages:
                content = page.read_text(encoding="utf-8")
                blank += not content
                session.execute(
                    text(
                        "INSERT INTO catalog_pages (catalog_id,page_number,content) VALUES (:id,:number,:content)"
                    ),
                    dict(id=row.id, number=int(page.stem), content=content),
                )
            session.execute(
                text("""
                UPDATE catalogs SET status='ready',page_count=:count,pages_without_text=:blank
                WHERE id=:id
            """),
                dict(id=row.id, count=len(pages), blank=blank),
            )
    return True


def recent_catalogs() -> list[dict]:
    """Fetch recent uploads in descending registration order."""
    with SessionFactory() as session:
        return [
            dict(row)
            for row in session.execute(
                text(f"SELECT {_FIELDS} FROM catalogs ORDER BY id DESC LIMIT 50")
            ).mappings()
        ]
