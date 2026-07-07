from enum import Enum

class SystemState(Enum):
    NORMAL = "normal"
    SAFE_STOP = "safe_stop"
    DANGEROUS = "dangerous"