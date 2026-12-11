"""Check that import schemas enforce the public preview and status contracts."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from backend.models.import_run import ImportRun
from backend.schemas.inventory import ImportPreview, ImportRunRead, ImportStatus


def test_preview_rejects_negative_counts():
    with pytest.raises(ValidationError, match=r"counts\.zero_quantity"):
        ImportPreview.model_validate(
            {
                "import_run_id": 1,
                "counts": {
                    "new": 2,
                    "updated": 3,
                    "missing": 4,
                    "zero_quantity": -1,
                    "negative_quantity": 0,
                },
            }
        )


def test_import_status_keeps_internal_storage_details_private():
    run = ImportRun(
        id=1,
        filename="inventory.xls",
        file_hash="internal-hash",
        status=ImportStatus.PENDING,
        temporary_path="/tmp/upload.xls",
        user_id=2,
        started_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )

    response = ImportRunRead.model_validate(run).model_dump(mode="json")

    assert response["status"] == "pending"
    assert response["counts"] is None
    assert "file_hash" not in response
    assert "temporary_path" not in response
