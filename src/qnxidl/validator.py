"""
Semantic validation and analysis of ResmgrSpec.
Performs checks beyond basic schema validation.
"""

from qnxidl.schema import ResmgrSpec


def validate_spec(spec: ResmgrSpec) -> None:
    """
    Perform semantic validation of a resource manager specification.

    Raises:
        ValueError: If validation fails.
    """
    # Validate devctl command limit
    if len(spec.devctls) > 100:
        raise ValueError(
            f"Too many devctl commands ({len(spec.devctls)}), limit is 100"
        )

    # Validate unique devctl names
    devctl_names = [cmd.name for cmd in spec.devctls]
    if len(devctl_names) != len(set(devctl_names)):
        duplicates = [
            name for name in set(devctl_names)
            if devctl_names.count(name) > 1
        ]
        raise ValueError(f"Duplicate devctl command names: {duplicates}")

    # Validate unique pulse names
    pulse_names = [pulse.name for pulse in spec.pulses]
    if len(pulse_names) != len(set(pulse_names)):
        duplicates = [
            name for name in set(pulse_names)
            if pulse_names.count(name) > 1
        ]
        raise ValueError(f"Duplicate pulse names: {duplicates}")

    # Validate OCB fields
    if spec.ocb and "fields" in spec.ocb:
        ocb_names = [field.get("name") for field in spec.ocb["fields"]]
        if len(ocb_names) != len(set(ocb_names)):
            duplicates = [
                name for name in set(ocb_names)
                if ocb_names.count(name) > 1
            ]
            raise ValueError(f"Duplicate OCB field names: {duplicates}")

    # Validate device_state fields
    if spec.device_state and "fields" in spec.device_state:
        state_names = [field.get("name") for field in spec.device_state["fields"]]
        if len(state_names) != len(set(state_names)):
            duplicates = [
                name for name in set(state_names)
                if state_names.count(name) > 1
            ]
            raise ValueError(f"Duplicate device_state field names: {duplicates}")
