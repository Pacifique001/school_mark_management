from typing import Dict, Optional
import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.audit import log_audit_event


class SettingsService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_settings(self) -> Dict:
        stmt = text("SELECT id, school_code, school_name, logo_object_key, settings FROM ops.school_settings WHERE id = 1")
        res = await self.db.execute(stmt)
        row = res.mappings().first()
        if not row:
            # Seed default if missing
            insert_stmt = text("""
                INSERT INTO ops.school_settings (id, school_code, school_name, settings)
                VALUES (1, '221311', 'TTC SAVE', '{"selection.allow_per_student_override": false, "workflow.require_principal_approval": true}')
                RETURNING id, school_code, school_name, logo_object_key, settings
            """)
            res = await self.db.execute(insert_stmt)
            await self.db.commit()
            row = res.mappings().first()
        return dict(row)

    async def update_settings(self, data: Dict, user_id: Optional[str] = None) -> Dict:
        current = await self.get_settings()
        school_name = data.get("school_name") or current["school_name"]
        new_settings = current["settings"]
        if "settings" in data and data["settings"] is not None:
            new_settings.update(data["settings"])

        stmt = text("""
            UPDATE ops.school_settings
            SET school_name = :name, settings = CAST(:s AS jsonb)
            WHERE id = 1
            RETURNING id, school_code, school_name, logo_object_key, settings
        """)
        res = await self.db.execute(stmt, {"name": school_name, "s": json.dumps(new_settings)})
        await log_audit_event(
            self.db,
            user_id=None,
            action="UPDATE_SETTINGS",
            resource_type="SETTINGS",
            resource_id="1",
            payload_before=current,
            payload_after={"school_name": school_name, "settings": new_settings},
        )
        await self.db.commit()
        return dict(res.mappings().first())
