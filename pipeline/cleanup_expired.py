"""Set is_active = false on listings whose expires_at has passed."""
from __future__ import annotations

import sys

from sqlalchemy import text

from pipeline.common import db_session, get_logger


log = get_logger("cleanup_expired")


def main() -> int:
    with db_session() as db:
        result = db.execute(
            text(
                """
                UPDATE listings
                SET is_active = FALSE
                WHERE is_active = TRUE AND expires_at IS NOT NULL AND expires_at < NOW()
                """
            )
        )
        log.info("Cleaned up expired listings: %d", result.rowcount)
    return 0


if __name__ == "__main__":
    sys.exit(main())
