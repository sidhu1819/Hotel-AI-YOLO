import enum


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    STAFF = "staff"


class TableStatus(str, enum.Enum):
    OCCUPIED = "OCCUPIED"
    EMPTY = "EMPTY"
    DIRTY = "DIRTY"
    CLEAN = "CLEAN"


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
