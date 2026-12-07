from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_tables: int
    occupied: int
    empty: int
    dirty: int
    clean: int
    active_cameras: int
    pending_tasks: int
