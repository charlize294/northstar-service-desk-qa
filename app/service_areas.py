from typing import Literal

SERVICE_AREAS = (
    "identity_access",
    "network_remote_work",
    "devices_peripherals",
    "collaboration_tools",
    "workplace_technology",
)
SERVICE_AREA_DEFAULT = "identity_access"
SERVICE_AREA_LABELS = {
    "identity_access": "Identity and Access",
    "network_remote_work": "Network and Remote Work",
    "devices_peripherals": "Devices and Peripherals",
    "collaboration_tools": "Collaboration Tools",
    "workplace_technology": "Workplace Technology",
}
SERVICE_AREA_CHECK_CONSTRAINT = (
    "service_area IN (" + ",".join(f"'{service_area}'" for service_area in SERVICE_AREAS) + ")"
)

type ServiceArea = Literal[
    "identity_access",
    "network_remote_work",
    "devices_peripherals",
    "collaboration_tools",
    "workplace_technology",
]
