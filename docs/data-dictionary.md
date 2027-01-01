# Bambu Printer Manager - Data Dictionary

## Overview

This comprehensive data dictionary documents all attributes manifested in the bambu-printer-manager library. Each attribute includes its ancestry (parent class), telemetry source (MQTT JSON path), type information, valid ranges, and purpose.

### Related Documentation

- **[MQTT Protocol Reference](mqtt-protocol-reference.md)** — Details how to control printer attributes via MQTT commands with field breakdowns, example JSON payloads, and usage patterns
- **[Code Reference](reference/bpm/bambuprinter.md)** — API/class/function reference generated from source modules
- **[API Reference](api-reference.md)** — REST API endpoints and client container implementation
- **[Container Setup](container.md)** — Docker deployment guide with authentication configuration

## Reference Implementations

Attributes are validated against these authoritative public repositories:

- **[BambuStudio](https://github.com/bambulab/BambuStudio)** - Official Bambu Lab client implementation with complete telemetry mapping and protocol definitions
- **[OrcaSlicer](https://github.com/OrcaSlicer/OrcaSlicer)** - Community fork with enhanced telemetry handling and data structure examples
- **[ha-bambulab](https://github.com/greghesp/ha-bambulab)** - Home Assistant integration with comprehensive MQTT topic and payload documentation
- **[ha-bambulab pybambu](https://github.com/greghesp/ha-bambulab/tree/main/custom_components/bambu_lab/pybambu)** - Low-level Python MQTT client implementation and message parsing
- **[Bambu-HomeAssistant-Flows](https://github.com/WolfwithSword/Bambu-HomeAssistant-Flows)** - Workflow patterns and integration examples using Bambu Lab printers
- **[OpenBambuAPI](https://github.com/Doridian/OpenBambuAPI)** - Alternative API implementation with detailed protocol documentation
- **[X1Plus](https://github.com/X1Plus/X1Plus)** - Community firmware and protocol analysis for extended printer capabilities
- **[bambu-node](https://github.com/THE-SIMPLE-MARK/bambu-node)** - Node.js implementation providing cross-language verification and alternative patterns

## Dataclass Hierarchy

```
BambuPrinter (runtime root / orchestration)
├── config: BambuConfig
├── printer_state: BambuState
└── active_job_info: ActiveJobInfo

BambuConfig (configuration root)
├── hostname, access_code, serial_number
├── mqtt_port, mqtt_client_id, mqtt_username
├── mqtt_connection_timeout, ftps_connection_timeout
├── watchdog_timeout, external_chamber, external_exhaust_fan
├── bpm_cache_path, printer_model
├── firmware_version, ams_firmware_version
└── capabilities: PrinterCapabilities
    ├── has_ams, has_lidar, has_camera
    ├── has_dual_extruder, has_air_filtration
    └── has_chamber_temp, has_chamber_door_sensor

BambuState (telemetry root)
├── gcode_state, active_tool, etc.
├── active_nozzle: NozzleCharacteristics (the active extruder's nozzle)
├── ams_units: list[AMSUnitState]
│   ├── ams_id, model, temp_actual, humidity_index, humidity_raw, tray_exists
│   └── dryer: AMSDryerState | None (AMS 2 Pro and AMS HT only)
│       ├── state, sub_status, fan1/2_status, remaining_minutes
│       ├── temp_target, duration_target_hours, filament_target
│       └── refusals, refusal_message, fail_code/message/count
├── extruders: list[ExtruderState]
│   ├── id, temps, state, status, nozzle: NozzleCharacteristics
│   └── active_tray_id, active_ams_id, target_tray_id, target_ams_id, tray_state
├── spools: list[BambuSpool]
│   └── Filament properties, color, temps, remaining
├── extension_tool: ExtensionToolState (H2-series toolhead accessory)
│   └── tool_type, mount_state, calibration_raw, type_raw
└── climate: BambuClimate
    ├── bed_temp, chamber_temp
    ├── fans: part_cooling, aux, exhaust, heatbreak, circulation, enhanced_cooling_fan_target
    └── doors: chamber_door, lid, top_vent

ActiveJobInfo (project root)
├── project_info: ProjectInfo
│   ├── id, name, size, timestamp, md5
│   └── plate_num, metadata, plates, partial
├── project_file_command
├── stage_id, stage_name
├── current_layer, total_layers
├── print_percentage
├── elapsed_minutes, remaining_minutes
├── wall_start_time
└── subtask_name, gcode_file, print_type, plate_num, plate_type
```

---

## Data Dictionary Index

Quick alphabetical reference to all documented fields. Fields marked with * appear in multiple classes.

| Field | Class | Description | Source Material |
|-------|-------|-------------|-----------------|
| [access_code](#access_code) | BambuConfig | 8-character LAN-only access code for MQTT authentication | [Field Definition](#access_code) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [info_bits](#info_bits) | ExtruderState | Raw bitmask containing filament sensor states | [Field Definition](#info_bits) · [ExtruderState](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState) |
| [active_ams_id](#active_ams_id) | BambuState, ExtruderState | Currently active AMS unit ID | [Field Definition](#active_ams_id) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState), [ExtruderState](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState) |
| [is_chamber_door_open](#is_chamber_door_open) | BambuClimate | Chamber door open sensor (H2 series) | [Field Definition](#is_chamber_door_open) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [active_nozzle_temp](#active_nozzle_temp) | BambuState | Current nozzle temperature | [Field Definition](#active_nozzle_temp) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [is_chamber_lid_open](#is_chamber_lid_open) | BambuClimate | Chamber lid open sensor (H2 series) | [Field Definition](#is_chamber_lid_open) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [active_nozzle_temp_target](#active_nozzle_temp_target) | BambuState | Target nozzle temperature | [Field Definition](#active_nozzle_temp_target) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [is_external_spool_active](#is_external_spool_active) | BambuState | Indicates external spool usage | [Field Definition](#is_external_spool_active) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [active_tool](#active_tool) | BambuState | Currently active extruder in dual-extruder systems | [Field Definition](#active_tool) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [active_tray_id](#active_tray_id) | BambuState, ExtruderState | Currently active tray for this extruder | [Field Definition](#active_tray_id) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState), [ExtruderState](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState) |
| [k](#k) | BambuSpool | K-Factor for linear advance (flow rate) | [Field Definition](#k) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [active_tray_state](#active_tray_state) | BambuState | Filament loading operational state | [Field Definition](#active_tray_state) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [active_tray_state_name](#active_tray_state_name) | BambuState | Human-readable tray state | [Field Definition](#active_tray_state_name) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [md5](#md5) | ProjectInfo | The MD5 checksum of this 3MF file | [Field Definition](#md5) · [ProjectInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ProjectInfo) |
| [air_conditioning_mode](#air_conditioning_mode) | BambuClimate | Chamber climate control mode | [Field Definition](#air_conditioning_mode) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [metadata](#metadata) | ProjectInfo | The associated metadata of this 3MF file | [Field Definition](#metadata) · [ProjectInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ProjectInfo) |
| [airduct_mode](#airduct_mode) | BambuClimate | Raw airduct mode value | [Field Definition](#airduct_mode) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [model](#model) | AMSUnitState | AMS hardware model type | [Field Definition](#model) · [AMSUnitState](reference/bpm/bambustate.md#bpm.bambustate.AMSUnitState) |
| [airduct_sub_mode](#airduct_sub_mode) | BambuClimate | Raw airduct sub-mode value | [Field Definition](#airduct_sub_mode) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [wall_start_time](#wall_start_time) | ActiveJobInfo | Wall-clock timestamp of when this job started | [Field Definition](#wall_start_time) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [ams_connected_count](#ams_connected_count) | BambuState | Number of connected AMS units | [Field Definition](#ams_connected_count) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [mqtt_client_id](#mqtt_client_id) | BambuConfig | Stored on the paho client as its user data (`user_data_set`); it is not sent in the MQTT handshake | [Field Definition](#mqtt_client_id) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [ams_exist_bits](#ams_exist_bits) | BambuState | Bitmask of connected AMS units | [Field Definition](#ams_exist_bits) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [mqtt_port](#mqtt_port) | BambuConfig | Network port for the SSL-encrypted MQTT broker | [Field Definition](#mqtt_port) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [ams_firmware_version](#ams_firmware_version) | BambuConfig | Semantic version string of the primary AMS controller | [Field Definition](#ams_firmware_version) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [mqtt_username](#mqtt_username) | BambuConfig | Authentication username for the local MQTT broker | [Field Definition](#mqtt_username) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [ams_id](#ams_id) | AMSUnitState, BambuSpool | Associated AMS unit | [Field Definition](#ams_id) · [AMSUnitState](reference/bpm/bambustate.md#bpm.bambustate.AMSUnitState), [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [ams_info](#ams_info) | AMSUnitState | Raw AMS info bitmask containing all drying/assignment data | [Field Definition](#ams_info) · [AMSUnitState](reference/bpm/bambustate.md#bpm.bambustate.AMSUnitState) |
| [name](#name) | BambuSpool, ProjectInfo | The filename portion of the 3MF id | [Field Definition](#name) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool), [ProjectInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ProjectInfo) |
| [ams_status_raw](#ams_status_raw) | BambuState | Raw AMS status bitmask | [Field Definition](#ams_status_raw) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [nozzle_temp_max](#nozzle_temp_max) | BambuSpool | Maximum safe nozzle temperature | [Field Definition](#nozzle_temp_max) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [ams_status_text](#ams_status_text) | BambuState | Human-readable AMS status | [Field Definition](#ams_status_text) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [filament_step](#filament_step) | BambuState | The running load or unload step, as Bambu Studio names it | [Field Definition](#filament_step) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [hw_switch_state](#hw_switch_state) | BambuState | Filament-at-extruder switch | [Field Definition](#hw_switch_state) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [nozzle_temp_min](#nozzle_temp_min) | BambuSpool | Minimum safe nozzle temperature | [Field Definition](#nozzle_temp_min) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [ams_units](#ams_units) | BambuState | Complete state of all connected AMS units | [Field Definition](#ams_units) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [assigned_to_ams_id](#assigned_to_ams_id) | ExtruderState | AMS unit assigned to this extruder | [Field Definition](#assigned_to_ams_id) · [ExtruderState](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState) |
| [part_cooling_fan_speed_percent](#part_cooling_fan_speed_percent) | BambuClimate | Part cooling fan speed | [Field Definition](#part_cooling_fan_speed_percent) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [assigned_to_extruder](#assigned_to_extruder) | AMSUnitState | Target extruder for H2D dual-extruder systems | [Field Definition](#assigned_to_extruder) · [AMSUnitState](reference/bpm/bambustate.md#bpm.bambustate.AMSUnitState) |
| [part_cooling_fan_speed_target_percent](#part_cooling_fan_speed_target_percent) | BambuClimate | Target part cooling fan speed | [Field Definition](#part_cooling_fan_speed_target_percent) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [auto_recovery](#auto_recovery) | BambuConfig | Firmware-level toggle for resuming prints after step-loss | [Field Definition](#auto_recovery) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [plate_num](#plate_num) | ProjectInfo, ActiveJobInfo | The plate number this job is targeting | [Field Definition](#plate_num) · [ProjectInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ProjectInfo), [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [auto_switch_filament](#auto_switch_filament) | BambuConfig | Enables automatic AMS failover to redundant spools | [Field Definition](#auto_switch_filament) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [plate_type](#plate_type) | ActiveJobInfo | The plate type associated with the job | [Field Definition](#plate_type) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [bpm_cache_path](#bpm_cache_path) | BambuConfig | The underlying directory BPM uses for managing cache/metadata | [Field Definition](#bpm_cache_path) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [plates](#plates) | ProjectInfo | The set of plate numbers discovered in the 3MF package | [Field Definition](#plates) · [ProjectInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ProjectInfo) |
| [partial](#partial) | ProjectInfo | True when the project came from the running job over the file tunnel and carries only a thumbnail and filaments | [Field Definition](#partial) · [ProjectInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ProjectInfo) |
| [aux_fan_speed_percent](#aux_fan_speed_percent) | BambuClimate | Auxiliary fan speed | [Field Definition](#aux_fan_speed_percent) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [print_error](#print_error) | BambuState | Main error code (32-bit HMS error) | [Field Definition](#print_error) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [print_percentage](#print_percentage) | ActiveJobInfo | Overall print completion percentage | [Field Definition](#print_percentage) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [bed_temp](#bed_temp) | BambuClimate, BambuSpool | Recommended bed temperature | [Field Definition](#bed_temp) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate), [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [print_type](#print_type) | ActiveJobInfo | Indicates whether this is a cloud or local job | [Field Definition](#print_type) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [bed_temp_target](#bed_temp_target) | BambuClimate | Target bed temperature | [Field Definition](#bed_temp_target) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [printer_model](#printer_model) | BambuConfig | Classification of the printer hardware (e.g., A1, H2D) derived from the serial number prefix | [Field Definition](#printer_model) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [buildplate_marker_detector](#buildplate_marker_detector) | BambuConfig | Toggles the AI vision ArUco marker scanning system used to verify build surface compatibility | [Field Definition](#buildplate_marker_detector) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [project_file_command](#project_file_command) | ActiveJobInfo | The project_file command that triggered this job (if one did) | [Field Definition](#project_file_command) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [calibrate_remain_flag](#calibrate_remain_flag) | BambuConfig | Toggles the AMS remaining-filament calibration setting | [Field Definition](#calibrate_remain_flag) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [project_info](#project_info) | ActiveJobInfo | The 3MF details for the active job | [Field Definition](#project_info) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [capabilities](#capabilities) | BambuConfig | Pre-defined or discovered hardware feature set | [Field Definition](#capabilities) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [remaining_minutes](#remaining_minutes_1) | ActiveJobInfo | Time remaining in minutes for the current job | [Field Definition](#remaining_minutes_1) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [chamber_temp](#chamber_temp) | BambuClimate | Current chamber temperature | [Field Definition](#chamber_temp) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [remaining_percent](#remaining_percent) | BambuSpool | Estimated remaining filament | [Field Definition](#remaining_percent) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [chamber_temp_target](#chamber_temp_target) | BambuClimate | Target chamber temperature | [Field Definition](#chamber_temp_target) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [chip_id](#chip_id) | AMSUnitState | Hardware serial number | [Field Definition](#chip_id) · [AMSUnitState](reference/bpm/bambustate.md#bpm.bambustate.AMSUnitState) |
| [serial_number](#serial_number) | BambuConfig | Unique hardware identifier used to derive the printer model | [Field Definition](#serial_number) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [climate](#climate) | BambuState | All temperature, fan, and environmental data | [Field Definition](#climate) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [size](#size) | ProjectInfo | The size of this 3MF file | [Field Definition](#size) · [ProjectInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ProjectInfo) |
| [color](#color) | BambuSpool | Filament color | [Field Definition](#color) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [slot_id](#slot_id) | BambuSpool | Physical slot number | [Field Definition](#slot_id) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [current_layer](#current_layer) | ActiveJobInfo | Current layer index during print | [Field Definition](#current_layer) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [sound_enable](#sound_enable) | BambuConfig | Controls the machine's internal speaker for user notifications | [Field Definition](#sound_enable) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [spools](#spools) | BambuState | All filament spools with properties | [Field Definition](#spools) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [stage_id](#stage_id) | ActiveJobInfo | Current Stage numeric ID | [Field Definition](#stage_id) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [stage_name](#stage_name) | ActiveJobInfo | Current Stage human-readable name | [Field Definition](#stage_name) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [startup_read_option](#startup_read_option) | BambuConfig | Configures whether the AMS unit performs a full RFID scan of all slots upon printer power-on | [Field Definition](#startup_read_option) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [stat](#stat) | BambuState | Raw status bitmask (hex string) - contains chamber door/lid sensor bits | [Field Definition](#stat) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [state](#state) | ExtruderState, BambuSpool | Spool operational state | [Field Definition](#state) · [ExtruderState](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState), [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [drying_temp](#drying_temp) | BambuSpool | Recommended drying temperature | [Field Definition](#drying_temp) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [status](#status) | ExtruderState | Operational extruder state | [Field Definition](#status) · [ExtruderState](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState) |
| [drying_time](#drying_time) | BambuSpool | Recommended drying duration | [Field Definition](#drying_time) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [sub_brands](#sub_brands) | BambuSpool | Filament variant/specialization | [Field Definition](#sub_brands) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [subtask_name](#subtask_name) | ActiveJobInfo | The subtask name for this job | [Field Definition](#subtask_name) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [elapsed_minutes](#elapsed_minutes) | ActiveJobInfo | The elapsed time in minutes for this (or the last) job | [Field Definition](#elapsed_minutes) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [exhaust_fan_speed_percent](#exhaust_fan_speed_percent) | BambuClimate | Exhaust/chamber fan speed | [Field Definition](#exhaust_fan_speed_percent) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [target_ams_id](#target_ams_id) | ExtruderState | AMS unit the target tray is in | [Field Definition](#target_ams_id) · [ExtruderState](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState) |
| [target_tray_id](#target_tray_id) | BambuState, ExtruderState | Target tray for this extruder | [Field Definition](#target_tray_id) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState), [ExtruderState](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState) |
| [external_chamber](#external_chamber) | BambuConfig | If True, the `chamber_temper` field is not read, so a value injected with `BambuPrinter.set_chamber_temp()` stays; a `device.ctc` block is still read | [Field Definition](#external_chamber) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [external_exhaust_fan](#external_exhaust_fan) | BambuConfig | If True, ignores the printer's exhaust fan telemetry and commands so an external exhaust fan can be injected | [Field Definition](#external_exhaust_fan) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [temp](#temp) | ExtruderState | Current extruder temperature | [Field Definition](#temp) · [ExtruderState](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState) |
| [extruders](#extruders) | BambuState | State of all physical extruders | [Field Definition](#extruders) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [temp_actual](#temp_actual) | AMSUnitState | Current AMS internal temperature | [Field Definition](#temp_actual) · [AMSUnitState](reference/bpm/bambustate.md#bpm.bambustate.AMSUnitState) |
| [temp_target](#temp_target) | ExtruderState, AMSDryerState | Target temperature (nozzle; or a dry's ordered temperature) | [Field Definition](#temp_target) · [ExtruderState](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState), [AMSDryerState](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) |
| [dryer](#dryer) | AMSUnitState | The unit's dryer; `None` without one | [Field Definition](#dryer) · [AMSUnitState](reference/bpm/bambustate.md#bpm.bambustate.AMSUnitState) |
| [filament_tangle_detect](#filament_tangle_detect) | BambuConfig | Master switch for AMS tension-based monitor logic | [Field Definition](#filament_tangle_detect) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [timestamp](#timestamp) | ProjectInfo | The epoch timestamp of this 3MF file | [Field Definition](#timestamp) · [ProjectInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ProjectInfo) |
| [firmware_version](#firmware_version) | BambuConfig | Semantic version string of the main printer firmware | [Field Definition](#firmware_version) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [total_layers](#total_layers) | ActiveJobInfo | The total number of layers for this job | [Field Definition](#total_layers) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [fun](#fun) | BambuState | Raw function bitmask (hex string) - contains capability flags | [Field Definition](#fun) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [total_length](#total_length) | BambuSpool | Total filament length on spool | [Field Definition](#total_length) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [state](#amsdryerstate) | AMSDryerState | Dryer heater state | [Field Definition](#amsdryerstate) · [AMSDryerState](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) |
| [sub_status](#amsdryerstate) | AMSDryerState | Drying phase | [Field Definition](#amsdryerstate) · [AMSDryerState](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) |
| [fan1_status](#amsdryerstate) | AMSDryerState | Drying fan 1 state | [Field Definition](#amsdryerstate) · [AMSDryerState](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) |
| [fan2_status](#amsdryerstate) | AMSDryerState | Drying fan 2 state | [Field Definition](#amsdryerstate) · [AMSDryerState](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) |
| [remaining_minutes](#amsdryerstate) | AMSDryerState | Minutes left in the dry | [Field Definition](#amsdryerstate) · [AMSDryerState](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) |
| [duration_target_hours](#amsdryerstate) | AMSDryerState | Running dry's ordered duration | [Field Definition](#amsdryerstate) · [AMSDryerState](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) |
| [filament_target](#amsdryerstate) | AMSDryerState | Running dry's ordered filament | [Field Definition](#amsdryerstate) · [AMSDryerState](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) |
| [refusals](#amsdryerstate) | AMSDryerState | Why a dry cannot start now | [Field Definition](#amsdryerstate) · [AMSDryerState](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) |
| [refusal_message](#amsdryerstate) | AMSDryerState | Studio's text for the refusal | [Field Definition](#amsdryerstate) · [AMSDryerState](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) |
| [fail_code](#amsdryerstate) | AMSDryerState | Last refused drying command reply | [Field Definition](#amsdryerstate) · [AMSDryerState](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) |
| [fail_message](#amsdryerstate) | AMSDryerState | Text for the last refused reply | [Field Definition](#amsdryerstate) · [AMSDryerState](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) |
| [fail_count](#amsdryerstate) | AMSDryerState | Count of refused drying replies | [Field Definition](#amsdryerstate) · [AMSDryerState](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) |
| [tray_exists](#tray_exists) | AMSUnitState | Which tray slots have filament present | [Field Definition](#tray_exists) · [AMSUnitState](reference/bpm/bambustate.md#bpm.bambustate.AMSUnitState) |
| [gcode_file](#gcode_file) | ActiveJobInfo | The underlying G-code filename from this job feeding the printer | [Field Definition](#gcode_file) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [tray_info_idx](#tray_info_idx) | BambuSpool | Filament preset index in Bambu Studio | [Field Definition](#tray_info_idx) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [gcode_state](#gcode_state) | BambuState | Current G-code execution state | [Field Definition](#gcode_state) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [tray_read_option](#tray_read_option) | BambuConfig | Toggles the automatic RFID identification sequence when a new filament spool is inserted or detected | [Field Definition](#tray_read_option) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [tray_state](#tray_state) | ExtruderState | Loading state for this extruder's tray | [Field Definition](#tray_state) · [ExtruderState](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState) |
| [has_air_filtration](#has_air_filtration) | PrinterCapabilities | Indicates the motorized airduct and filtration subsystem is physically installed | [Field Definition](#has_air_filtration) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [tray_weight](#tray_weight) | BambuSpool | Current spool weight | [Field Definition](#tray_weight) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [has_ams](#has_ams) | PrinterCapabilities | Indicates an active AMS unit is detected on the hardware bus via the `ams` block | [Field Definition](#has_ams) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [type](#type) | BambuSpool | Filament material type | [Field Definition](#type) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [has_camera](#has_camera) | PrinterCapabilities | Verified availability of the onboard AI camera module | [Field Definition](#has_camera) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [has_chamber_door_sensor](#has_chamber_door_sensor) | PrinterCapabilities | Verification that the front glass enclosure is equipped with a hall-effect sensor | [Field Definition](#has_chamber_door_sensor) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [verbose](#verbose) | BambuConfig | Provides an additional log level for dumping all messages | [Field Definition](#verbose) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [has_chamber_temp](#has_chamber_temp) | PrinterCapabilities | Confirmed presence of the Chamber Thermal Controller (CTC) ambient sensor | [Field Definition](#has_chamber_temp) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [has_dual_extruder](#has_dual_extruder) | PrinterCapabilities | Identifies the H2D dual-path architecture where independent hotend monitoring is required | [Field Definition](#has_dual_extruder) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [watchdog_timeout](#watchdog_timeout) | BambuConfig | Duration before a connection is flagged as stale | [Field Definition](#watchdog_timeout) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [has_lidar](#has_lidar) | PrinterCapabilities | Confirmed presence of the Micro LiDAR sensor based on `xcam` telemetry existence | [Field Definition](#has_lidar) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [wifi_signal_strength](#wifi_signal_strength) | BambuState | Wi-Fi signal strength indicator | [Field Definition](#wifi_signal_strength) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [heatbreak_fan_speed_percent](#heatbreak_fan_speed_percent) | BambuClimate | Heatbreak cooling fan speed | [Field Definition](#heatbreak_fan_speed_percent) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [zone_aux_percent](#zone_aux_percent) | BambuClimate | Auxiliary fan zone control | [Field Definition](#zone_aux_percent) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [hms_errors](#hms_errors) | BambuState | List of decoded HMS errors | [Field Definition](#hms_errors) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [zone_exhaust_percent](#zone_exhaust_percent) | BambuClimate | Exhaust fan zone control | [Field Definition](#zone_exhaust_percent) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [hostname](#hostname) | BambuConfig | IP address or DNS name of the printer on the local subnet | [Field Definition](#hostname) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [circulation_fan_speed_percent](#circulation_fan_speed_percent) | BambuClimate | Chamber Heat Circulation Fan speed (H2 series) | [Field Definition](#circulation_fan_speed_percent) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [humidity_index](#humidity_index) | AMSUnitState | Humidity level index | [Field Definition](#humidity_index) · [AMSUnitState](reference/bpm/bambustate.md#bpm.bambustate.AMSUnitState) |
| [zone_part_fan_percent](#zone_part_fan_percent) | BambuClimate | Internal part fan zone control | [Field Definition](#zone_part_fan_percent) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [humidity_raw](#humidity_raw) | AMSUnitState | Raw humidity percentage | [Field Definition](#humidity_raw) · [AMSUnitState](reference/bpm/bambustate.md#bpm.bambustate.AMSUnitState) |
| [zone_top_vent_open](#zone_top_vent_open) | BambuClimate | Top vent open state (derived) | [Field Definition](#zone_top_vent_open) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [id](#id) | ExtruderState, BambuSpool, ProjectInfo | The unique identifier for this project (3MF storage location) | [Field Definition](#id) · [ExtruderState](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState), [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool), [ProjectInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ProjectInfo) |
| [ams](#ams) | BambuState (raw print field) | AMS aggregate payload root used for AMS unit parsing and spool reconstruction | [Field Definition](#ams) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [mc_percent](#mc_percent) | BambuState (raw print field) | Raw print completion percentage from firmware | [Field Definition](#mc_percent) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [ams_rfid_status](#ams_rfid_status) | BambuState (raw print field) | Raw AMS RFID subsystem status code | [Field Definition](#ams_rfid_status) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [mc_remaining_time](#mc_remaining_time) | BambuState (raw print field) | Raw remaining-time estimate from firmware | [Field Definition](#mc_remaining_time) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [cooling_fan_speed](#cooling_fan_speed) | BambuState (raw print field) | Raw part-cooling fan signal used by fallback fan mapping logic | [Field Definition](#cooling_fan_speed) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [net](#net) | BambuState (raw print field) | Raw network configuration/status block | [Field Definition](#net) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [device](#device) | BambuState (raw print field) | Device subsystem container for dual-extruder, CTC, and airduct telemetry blocks | [Field Definition](#device) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [device_airduct](#device_airduct) | BambuState (raw print field) | Airduct/HVAC payload used for mode and per-zone actuator state | [Field Definition](#device_airduct) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [device_ctc](#device_ctc) | BambuState (raw print field) | Chamber Thermal Controller payload used for chamber current/target temperatures | [Field Definition](#device_ctc) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [device_extruder](#device_extruder) | BambuState (raw print field) | Multi-extruder status block with active tool and per-extruder telemetry list | [Field Definition](#device_extruder) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [fail_reason](#fail_reason) | BambuState (raw print field) | Raw firmware failure reason code/string | [Field Definition](#fail_reason) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [online](#online) | BambuState (raw print field) | Raw subsystem online/offline status block (e.g. `ahb`, `rfid`, `version`) | [Field Definition](#online) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [fan_gear](#fan_gear) | BambuState (raw print field) | Firmware fan profile/gear indicator for diagnostics and UI parity | [Field Definition](#fan_gear) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [upgrade_state](#upgrade_state) | BambuState (raw print field) | Firmware upgrade state block including status/progress and module details | [Field Definition](#upgrade_state) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [force_upgrade](#force_upgrade) | BambuState (raw print field) | Indicates forced-upgrade requirement state from firmware | [Field Definition](#force_upgrade) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [upload](#upload) | BambuState (raw print field) | Raw file upload status block including progress and status text | [Field Definition](#upload) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [home_flag](#home_flag) | BambuState (raw print field) | Packed option bitfield for device behavior toggles | [Field Definition](#home_flag) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [vir_slot](#vir_slot) | BambuState (raw print field) | Virtual external tray entries (typically IDs `254`/`255`) used to construct spool entries | [Field Definition](#vir_slot) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [ipcam](#ipcam) | BambuState (raw print field) | Camera service/configuration block (recording, mode bits, stream capabilities) | [Field Definition](#ipcam) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [vt_tray](#vt_tray) | BambuState (raw print field) | External/manual tray payload block used to construct spool entries | [Field Definition](#vt_tray) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [lights_report](#lights_report) | BambuState (raw print field) | Light status report entries (for example chamber light mode) | [Field Definition](#lights_report) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [xcam](#xcam) | BambuState (raw print field) | AI camera/inspection status and feature flags | [Field Definition](#xcam) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [stg](#stg) | BambuState (raw print field) | Firmware stage sequence/state vector | [Field Definition](#stg) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [s_obj](#s_obj) | BambuState (raw print field) | Skipped-object payload list consumed by runtime skipped-object cache | [Field Definition](#s_obj) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [filam_bak](#filam_bak) | BambuState (raw print field) | Firmware filament backup/alternate list block | [Field Definition](#filam_bak) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [active_nozzle](#active_nozzle) | BambuState | Normalized characteristics of the currently active nozzle | [Field Definition](#active_nozzle) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [nozzle](#nozzle) | ExtruderState | Normalized nozzle characteristics for this extruder | [Field Definition](#nozzle) · [ExtruderState](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState) |
| [material](#material) | NozzleCharacteristics | Canonical nozzle material | [Field Definition](#material) · [NozzleCharacteristics](reference/bpm/bambustate.md#bpm.bambustate.NozzleCharacteristics) |
| [diameter_mm](#diameter_mm) | NozzleCharacteristics | Nozzle diameter in millimeters | [Field Definition](#diameter_mm) · [NozzleCharacteristics](reference/bpm/bambustate.md#bpm.bambustate.NozzleCharacteristics) |
| [flow](#flow) | NozzleCharacteristics | Nozzle flow family | [Field Definition](#flow) · [NozzleCharacteristics](reference/bpm/bambustate.md#bpm.bambustate.NozzleCharacteristics) |
| [encoded_id](#encoded_id) | NozzleCharacteristics | Raw encoded nozzle identifier | [Field Definition](#encoded_id) · [NozzleCharacteristics](reference/bpm/bambustate.md#bpm.bambustate.NozzleCharacteristics) |
| [telemetry_type_raw](#telemetry_type_raw) | NozzleCharacteristics | Raw `nozzle_type` telemetry string | [Field Definition](#telemetry_type_raw) · [NozzleCharacteristics](reference/bpm/bambustate.md#bpm.bambustate.NozzleCharacteristics) |
| [extension_tool](#extension_tool) | BambuState | Toolhead extension-tool interface state | [Field Definition](#extension_tool) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [tool_type](#tool_type) | ExtensionToolState | Attached extension tool type | [Field Definition](#tool_type) · [ExtensionToolState](reference/bpm/bambustate.md#bpm.bambustate.ExtensionToolState) |
| [mount_state](#mount_state) | ExtensionToolState | Extension tool mount state | [Field Definition](#mount_state) · [ExtensionToolState](reference/bpm/bambustate.md#bpm.bambustate.ExtensionToolState) |
| [calibration_raw](#calibration_raw) | ExtensionToolState | Raw extension tool calibration value | [Field Definition](#calibration_raw) · [ExtensionToolState](reference/bpm/bambustate.md#bpm.bambustate.ExtensionToolState) |
| [type_raw](#type_raw) | ExtensionToolState | Raw extension tool type code | [Field Definition](#type_raw) · [ExtensionToolState](reference/bpm/bambustate.md#bpm.bambustate.ExtensionToolState) |
| [is_enhanced_cooling_fan_mounted](#is_enhanced_cooling_fan_mounted) | ExtensionToolState | Whether the Enhanced Cooling Fan is mounted and connected | [Field Definition](#is_enhanced_cooling_fan_mounted) · [ExtensionToolState](reference/bpm/bambustate.md#bpm.bambustate.ExtensionToolState) |
| [enhanced_cooling_fan_target_percent](#enhanced_cooling_fan_target_percent) | BambuClimate | Commanded Toolhead Enhanced Cooling Fan speed | [Field Definition](#enhanced_cooling_fan_target_percent) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [mqtt_connection_timeout](#mqtt_connection_timeout) | BambuConfig | MQTT connection timeout | [Field Definition](#mqtt_connection_timeout) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [ftps_connection_timeout](#ftps_connection_timeout) | BambuConfig | FTPS connection timeout | [Field Definition](#ftps_connection_timeout) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [spaghetti_detector](#spaghetti_detector) | BambuConfig | Toggles the spaghetti detector | [Field Definition](#spaghetti_detector) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [spaghetti_detector_sensitivity](#spaghetti_detector_sensitivity) | BambuConfig | Spaghetti detector sensitivity | [Field Definition](#spaghetti_detector_sensitivity) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [purgechutepileup_detector](#purgechutepileup_detector) | BambuConfig | Toggles the purge-chute pile-up detector | [Field Definition](#purgechutepileup_detector) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [purgechutepileup_detector_sensitivity](#purgechutepileup_detector_sensitivity) | BambuConfig | Purge-chute pile-up detector sensitivity | [Field Definition](#purgechutepileup_detector_sensitivity) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [nozzleclumping_detector](#nozzleclumping_detector) | BambuConfig | Toggles the nozzle clumping detector | [Field Definition](#nozzleclumping_detector) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [nozzleclumping_detector_sensitivity](#nozzleclumping_detector_sensitivity) | BambuConfig | Nozzle clumping detector sensitivity | [Field Definition](#nozzleclumping_detector_sensitivity) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [airprinting_detector](#airprinting_detector) | BambuConfig | Toggles the air-printing detector | [Field Definition](#airprinting_detector) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [airprinting_detector_sensitivity](#airprinting_detector_sensitivity) | BambuConfig | Air-printing detector sensitivity | [Field Definition](#airprinting_detector_sensitivity) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [nozzle_blob_detect](#nozzle_blob_detect) | BambuConfig | Legacy firmware nozzle blob detection | [Field Definition](#nozzle_blob_detect) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [air_print_detect](#air_print_detect) | BambuConfig | Legacy firmware air-print detection | [Field Definition](#air_print_detect) · [BambuConfig](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) |
| [has_sound_enable_support](#has_sound_enable_support) | PrinterCapabilities | Sound control support flag | [Field Definition](#has_sound_enable_support) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [has_auto_recovery_support](#has_auto_recovery_support) | PrinterCapabilities | Auto-recovery support flag | [Field Definition](#has_auto_recovery_support) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [has_auto_switch_filament_support](#has_auto_switch_filament_support) | PrinterCapabilities | AMS auto-switch support flag | [Field Definition](#has_auto_switch_filament_support) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [has_filament_tangle_detect_support](#has_filament_tangle_detect_support) | PrinterCapabilities | Filament tangle detect support flag | [Field Definition](#has_filament_tangle_detect_support) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [has_nozzle_blob_detect_support](#has_nozzle_blob_detect_support) | PrinterCapabilities | Nozzle blob detect support flag | [Field Definition](#has_nozzle_blob_detect_support) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [has_air_print_detect_support](#has_air_print_detect_support) | PrinterCapabilities | Air-print detect support flag | [Field Definition](#has_air_print_detect_support) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [has_buildplate_marker_detector_support](#has_buildplate_marker_detector_support) | PrinterCapabilities | Buildplate marker detector support flag | [Field Definition](#has_buildplate_marker_detector_support) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [has_spaghetti_detector_support](#has_spaghetti_detector_support) | PrinterCapabilities | Spaghetti detector support flag | [Field Definition](#has_spaghetti_detector_support) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [has_purgechutepileup_detector_support](#has_purgechutepileup_detector_support) | PrinterCapabilities | Purge-chute pile-up detector support flag | [Field Definition](#has_purgechutepileup_detector_support) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [has_nozzleclumping_detector_support](#has_nozzleclumping_detector_support) | PrinterCapabilities | Nozzle clumping detector support flag | [Field Definition](#has_nozzleclumping_detector_support) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [has_airprinting_detector_support](#has_airprinting_detector_support) | PrinterCapabilities | Air-printing detector support flag | [Field Definition](#has_airprinting_detector_support) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [has_cooling_filter](#has_cooling_filter) | PrinterCapabilities | Cooling-mode filter switch support flag | [Field Definition](#has_cooling_filter) · [PrinterCapabilities](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) |
| [filament_step_type](#filament_step) | BambuState | Load, unload or external-holder load | [Field Definition](#filament_step) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [filament_step_name](#filament_step) | BambuState | `filament_step` as a string | [Field Definition](#filament_step) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [filament_step_text](#filament_step) | BambuState | Studio's label for the step | [Field Definition](#filament_step) · [BambuState](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| [air_filtration_on](#air_filtration_on) | BambuClimate | Cooling-mode filter switch state | [Field Definition](#air_filtration_on) · [BambuClimate](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) |
| [cali_idx](#cali_idx) | BambuSpool | Saved extrusion calibration row the tray uses | [Field Definition](#cali_idx) · [BambuSpool](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) |
| [project_info_fetch_attempted](#project_info_fetch_attempted) | ActiveJobInfo | A fallback project fetch has been tried | [Field Definition](#project_info_fetch_attempted) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| [plate_num_assumed](#plate_num_assumed) | ActiveJobInfo | The plate shown is the file's first, assumed | [Field Definition](#plate_num_assumed) · [ActiveJobInfo](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |

---

## BambuConfig

Main configuration class for [`BambuPrinter`](reference/bpm/bambuprinter.md#bpm.bambuprinter.BambuPrinter) containing connection parameters, behavioral settings, and hardware capabilities.

**Source**: `src/bpm/bambuconfig.py`

### Required Parameters

#### hostname
- **Type**: `str`
- **Purpose**: IP address or DNS name of the printer on the local subnet
- **Example**: `"192.168.1.100"` or `"bambu-h2d-printer"`
- **Reference**: MQTT broker connection endpoint

#### access_code
- **Type**: `str`
- **Purpose**: 8-character LAN-only access code for MQTT authentication
- **Valid Format**: 8 alphanumeric characters
- **Security**: Never log or transmit outside local network
- **Reference**: Found in printer LCD Settings → LAN Access

#### serial_number
- **Type**: `str`
- **Purpose**: Unique hardware identifier used to derive the printer model
- **Format**: Varies by model (e.g., H2D starts with specific prefix)
- **Usage**: Automatically determines `printer_model` in `__post_init__`
- **Reference**: BambuStudio device identification

### Network Configuration

#### mqtt_port
- **Type**: `int`
- **Default**: `8883`
- **Purpose**: Network port for the SSL-encrypted MQTT broker
- **Reference**: Standard Bambu Lab MQTT TLS port

#### mqtt_client_id
- **Type**: `str`
- **Default**: `"studio_client_id:0c1f"`
- **Purpose**: Stored on the paho client as its user data (`user_data_set`); it is not sent in the MQTT handshake

#### mqtt_username
- **Type**: `str`
- **Default**: `"bblp"`
- **Purpose**: Authentication username for the local MQTT broker
- **Reference**: Bambu Lab Printer username constant

#### mqtt_connection_timeout
- **Type**: `int`
- **Default**: `10`
- **Unit**: seconds
- **Purpose**: Duration to wait for the MQTT connection to be established before timing out
- **Reference**: MQTT connection handshake

#### ftps_connection_timeout
- **Type**: `int`
- **Default**: `15`
- **Unit**: seconds
- **Purpose**: Duration to wait for the FTPS control connection to be established before timing out
- **Reference**: `BambuPrinter.ftp_connection()` passes this as the `IoTFTPSClient` timeout

### Operational Settings

#### watchdog_timeout
- **Type**: `int`
- **Default**: `30`
- **Unit**: seconds
- **Purpose**: Duration before a connection is flagged as stale
- **Reference**: Connection health monitoring

#### external_chamber
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: If True, the `chamber_temper` field is not read, so a value injected with `BambuPrinter.set_chamber_temp()` stays; a `device.ctc` block is still read
- **Use Case**: Custom chamber temperature monitoring with external sensors
- **Reference**: CTC (Chamber Thermal Controller) override

#### external_exhaust_fan
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: If True, ignores the printer's exhaust fan telemetry and commands so an external exhaust fan can be injected
- **Use Case**: An enclosure exhaust fan switched outside the printer, such as a smart plug, shown as 0% or 100%
- **Behavior**: the state parser keeps [`exhaust_fan_speed_percent`](#exhaust_fan_speed_percent) and [`zone_exhaust_percent`](#zone_exhaust_percent) as they were; `BambuPrinter.set_exhaust_fan_speed(value)` sets both; `set_exhaust_fan_speed_target_percent` only stores the value and publishes nothing
- **Reference**: the container's External Exhaust Fan section in [container.md](container.md)

#### capabilities
- **Type**: `PrinterCapabilities`
- **Default**: `field(default_factory=PrinterCapabilities)` — a fresh default-valued instance; **not** `None`, and `__post_init__` never touches it (it only sets `printer_model` and creates `bpm_cache_path`)
- **Purpose**: Pre-defined or discovered hardware feature set
- **Reference**: See [PrinterCapabilities](#printercapabilities) section

#### bpm_cache_path
- **Type**: `Path | None`
- **Default**: `None` (defaults to `~/.bpm` in `__post_init__`)
- **Purpose**: The underlying directory BPM uses for managing cache/metadata
- **Auto-Creation**: Creates the root on initialization; subdirectories are created lazily on first write
- **Reference**: Project metadata and 3MF caching location; also holds `<serial>/elapsed/<job_key>.json` and `<serial>/job/active.json` (the persisted job record, see [project_info](#project_info))

### Read-Only Attributes

#### printer_model
- **Type**: `PrinterModel` (Enum, string values)
- **Default**: `PrinterModel.UNKNOWN`
- **Purpose**: Classification of the printer hardware (e.g., A1, H2D) derived from the serial number prefix
- **Initialization**: Set in `__post_init__` via `getPrinterModelBySerial()`
- **Reference**: BambuStudio printer type detection

#### firmware_version
- **Type**: `str`
- **Default**: `""`
- **Purpose**: Semantic version string of the main printer firmware
- **Example**: `"01.09.00.00"`
- **Reference**: Retrieved from telemetry during connection

#### ams_firmware_version
- **Type**: `str`
- **Default**: `""`
- **Purpose**: Semantic version string of the primary AMS controller
- **Example**: `"00.00.06.60"`
- **Reference**: Retrieved from AMS telemetry

### Feature Flags

#### auto_recovery
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Firmware-level toggle for resuming prints after step-loss
- **MQTT Control**: [Set Print Options](mqtt-protocol-reference.md#set-print-options)
- **Reference**: BambuStudio recovery settings

#### filament_tangle_detect
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Master switch for AMS tension-based filament tangle monitor logic. Only meaningful when an AMS unit is present and actively feeding — has no effect during external spool or standalone prints.
- **MQTT Control**: [Set Print Options](mqtt-protocol-reference.md#set-print-options)
- **Reference**: AMS filament runout/tangle detection

#### sound_enable
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Controls the machine's internal speaker for user notifications
- **MQTT Control**: [Set Print Options](mqtt-protocol-reference.md#set-print-options)
- **Reference**: Printer audio feedback system

#### auto_switch_filament
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Enables automatic AMS failover when the active spool runs out, switching to another AMS slot loaded with the **same filament type AND color**. Both conditions (type and color) must match. Applies to AMS-hosted spools only — the external spool holder is not eligible.
- **MQTT Control**: [Set Print Options](mqtt-protocol-reference.md#set-print-options)
- **Reference**: AMS automatic spool switching

#### startup_read_option
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Configures whether the AMS unit performs a full RFID scan of all slots upon printer power-on
- **MQTT Control**: [AMS User Settings](mqtt-protocol-reference.md#ams-user-settings)
- **Reference**: AMS initialization behavior

#### tray_read_option
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Toggles the automatic RFID identification sequence when a new filament spool is inserted or detected
- **MQTT Control**: [AMS User Settings](mqtt-protocol-reference.md#ams-user-settings)
- **Reference**: AMS hot-swap RFID reading

#### calibrate_remain_flag
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Toggles the AMS remaining-filament calibration setting. It is not weight-sensor based: no source shows a load cell in any AMS, and the remaining value is an estimate from the filament odometer and the RFID tag. Which AMS models honour the flag is unverified.
- **MQTT Control**: [AMS User Settings](mqtt-protocol-reference.md#ams-user-settings)
- **Reference**: AMS filament remaining calculation

#### buildplate_marker_detector
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Toggles the AI vision ArUco marker scanning system used to verify build surface compatibility
- **MQTT Control**: [Buildplate Marker Detection](mqtt-protocol-reference.md#buildplate-marker-detection)
- **Reference**: Camera-based plate detection feature

#### spaghetti_detector
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Toggles the X-Cam AI spaghetti / failed-print detector; halts the print on a detected anomaly
- **MQTT Control**: `BambuPrinter.set_spaghetti_detector(enabled, sensitivity)`
- **Reference**: Support is reported by `PrinterCapabilities.has_spaghetti_detector_support`; the setter does not check it.

#### spaghetti_detector_sensitivity
- **Type**: `str`
- **Default**: `"medium"`
- **Purpose**: Sensitivity level for spaghetti detection pause behavior (`low`|`medium`|`high`)
- **Reference**: See [DetectorSensitivity](#detectorsensitivity)

#### purgechutepileup_detector
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Toggles the X-Cam AI purge-chute pile-up detector; halts the print to prevent purge waste blocking the toolhead
- **MQTT Control**: `BambuPrinter.set_purgechutepileup_detector(enabled, sensitivity)`
- **Reference**: Support is reported by `PrinterCapabilities.has_purgechutepileup_detector_support`; the setter does not check it.

#### purgechutepileup_detector_sensitivity
- **Type**: `str`
- **Default**: `"medium"`
- **Purpose**: Sensitivity level for purge-chute pile-up pause behavior (`low`|`medium`|`high`)
- **Reference**: See [DetectorSensitivity](#detectorsensitivity)

#### nozzleclumping_detector
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Toggles the X-Cam AI nozzle clumping detector; halts the print to prevent damage from filament build-up on the nozzle
- **MQTT Control**: `BambuPrinter.set_nozzleclumping_detector(enabled, sensitivity)`
- **Reference**: Support is reported by `PrinterCapabilities.has_nozzleclumping_detector_support`; the setter does not check it.

#### nozzleclumping_detector_sensitivity
- **Type**: `str`
- **Default**: `"medium"`
- **Purpose**: Sensitivity level for nozzle clumping pause behavior (`low`|`medium`|`high`)
- **Reference**: See [DetectorSensitivity](#detectorsensitivity)

#### airprinting_detector
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Toggles the X-Cam AI air-printing / no-extrusion detector; halts the print when the nozzle is detected extruding into open air
- **MQTT Control**: `BambuPrinter.set_airprinting_detector(enabled, sensitivity)`
- **Reference**: Support is reported by `PrinterCapabilities.has_airprinting_detector_support`; the setter does not check it.

#### airprinting_detector_sensitivity
- **Type**: `str`
- **Default**: `"medium"`
- **Purpose**: Sensitivity level for air-printing pause behavior (`low`|`medium`|`high`)
- **Reference**: See [DetectorSensitivity](#detectorsensitivity)

#### nozzle_blob_detect
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Legacy firmware-level (`home_flag`) nozzle blob/clump detection. On supported printers, prefer the X-Cam AI `set_nozzleclumping_detector()` (adds sensitivity control)
- **MQTT Control**: `PrintOption.NOZZLE_BLOB_DETECT` via `BambuPrinter.set_print_option()`
- **Reference**: Support is reported by `PrinterCapabilities.has_nozzle_blob_detect_support`; the setter does not check it.

#### air_print_detect
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Legacy firmware-level (`home_flag`) air-printing / no-extrusion detection. On supported printers, prefer the X-Cam AI `set_airprinting_detector()` (adds sensitivity control)
- **MQTT Control**: `PrintOption.AIR_PRINT_DETECT` via `BambuPrinter.set_print_option()`
- **Reference**: Support is reported by `PrinterCapabilities.has_air_print_detect_support`; the setter does not check it.

#### verbose
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Provides an additional log level for dumping all messages
- **MQTT Control**: None (local configuration only)
- **Reference**: Debug logging control

---

## PrinterCapabilities

Hardware capabilities discovered during the initial handshake or telemetry analysis.

**Source**: `src/bpm/bambuconfig.py`

### Hardware Detection Attributes

#### has_ams
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates an active AMS unit is detected on the hardware bus via the `ams` block
- **Detection**: Presence of `ams` telemetry data
- **Reference**: AMS (Automatic Material System) availability

#### has_lidar
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Confirmed presence of the Micro LiDAR sensor based on `xcam` telemetry existence
- **Detection**: `print.xcam.first_layer_inspector` when an `xcam` block is present; otherwise the previous value is kept
- **Reference**: First-layer inspection and spaghetti detection feature

#### has_camera
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Verified availability of the onboard AI camera module
- **Detection**: Set unconditionally to `True` on every parsed frame — bpm assumes every supported printer has a camera
- **Reference**: Time-lapse and monitoring capabilities

#### has_dual_extruder
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Identifies the H2D dual-path architecture where independent hotend monitoring is required
- **Detection**: `len(print.device.extruder.info) > 1` — more than one entry in the extruder telemetry list; not derived from the printer model, so it is `False` until the first status report. Commands that name an external spool holder use `bpm.bambuconfig.has_two_nozzles(config)`, which also accepts a known two-nozzle model (`DUAL_NOZZLE_MODELS`)
- **Reference**: Multi-material printing support

#### has_air_filtration
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates the motorized airduct and filtration subsystem is physically installed
- **Detection**: Presence of a `print.device.airduct` block
- **Reference**: Active carbon filter and VOC management

#### has_cooling_filter
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates the printer has the cooling-mode filter switch ("Use cooling filter" in Bambu Studio). Gates `BambuPrinter.set_air_filtration`
- **Detection**: `print.device.airduct.subMode` is present and `>= 0`. An H2D reports `0` or `1`. A P2S reports `-1` and does not get the switch. Sticky once true
- **Reference**: BambuStudio `DevFan.h` `m_support_cooling_filter`

#### has_chamber_temp
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Confirmed presence of the Chamber Thermal Controller (CTC) ambient sensor
- **Detection**: Presence of a `print.device.ctc` block. `chamber_temper` is the *fallback* telemetry field read when there is no CTC (and `BambuConfig.external_chamber` is not set), not the detection signal itself
- **Reference**: Enclosed chamber temperature monitoring
- **Override**: [`BambuConfig.external_chamber`](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig.external_chamber) does not change this flag or the CTC reading; it only stops the `chamber_temper` fallback

#### has_chamber_door_sensor
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Verification that the front glass enclosure is equipped with a hall-effect sensor
- **Detection**: Bit 12 of the `print.fun` capability bitmask
- **Reference**: Safety interlock and environmental control; see [is_chamber_door_open](#is_chamber_door_open) for the sensor reading itself

#### has_sound_enable_support
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates whether prompt sound control is supported by firmware telemetry flags
- **Detection**: Bit 18 of `print.home_flag`
- **Reference**: Reports support for `BambuConfig.sound_enable` / `PrintOption.SOUND_ENABLE`

#### has_auto_recovery_support
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates whether auto-recovery control is supported by explicit support telemetry keys
- **Detection**: Set `True` whenever `print.home_flag` is present
- **Reference**: Reports support for `BambuConfig.auto_recovery` / `PrintOption.AUTO_RECOVERY`

#### has_auto_switch_filament_support
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates whether AMS auto-switch control is supported by explicit support telemetry keys
- **Detection**: Mirrors `has_ams` — set `True` whenever `print.ams`/`print.ams.ams` telemetry is present
- **Reference**: Reports support for `BambuConfig.auto_switch_filament` / `PrintOption.AUTO_SWITCH_FILAMENT`

#### has_filament_tangle_detect_support
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates whether filament tangle detection control is supported by firmware telemetry flags
- **Detection**: Bit 19 of `print.home_flag`
- **Reference**: Reports support for `BambuConfig.filament_tangle_detect` / `PrintOption.FILAMENT_TANGLE_DETECT`

#### has_nozzle_blob_detect_support
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates whether nozzle blob detection control is supported by firmware telemetry flags
- **Detection**: Bit 25 of `print.home_flag`
- **Reference**: Reports support for `BambuConfig.nozzle_blob_detect` / `PrintOption.NOZZLE_BLOB_DETECT`

#### has_air_print_detect_support
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates whether air-print detection control is supported by firmware telemetry flags
- **Detection**: Bit 29 of `print.home_flag`
- **Reference**: Reports support for `BambuConfig.air_print_detect` / `PrintOption.AIR_PRINT_DETECT`

#### has_buildplate_marker_detector_support
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates whether buildplate marker detector control is supported by xcam telemetry
- **Detection**: Set `True` the first time `print.xcam.buildplate_marker_detector` is reported
- **Reference**: Reports support for `BambuConfig.buildplate_marker_detector`

#### has_spaghetti_detector_support
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates whether spaghetti detector control is supported by xcam telemetry
- **Detection**: Bit 42 of `print.fun` (older firmware without `fun`: set `True` on the legacy `print.xcam.spaghetti_detector` key or the packed `print.xcam.cfg` form)
- **Reference**: Reports support for `BambuConfig.spaghetti_detector`

#### has_purgechutepileup_detector_support
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates whether purge-chute pile-up detector control is supported by xcam telemetry
- **Detection**: Bit 43 of `print.fun` (older firmware: legacy `print.xcam.pileup_detector` key or packed `print.xcam.cfg`)
- **Reference**: Reports support for `BambuConfig.purgechutepileup_detector`

#### has_nozzleclumping_detector_support
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates whether nozzle-clumping detector control is supported by xcam telemetry
- **Detection**: Bit 44 of `print.fun` (older firmware: legacy `print.xcam.clump_detector` key or packed `print.xcam.cfg`)
- **Reference**: Reports support for `BambuConfig.nozzleclumping_detector`

#### has_airprinting_detector_support
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Indicates whether air-printing detector control is supported by xcam telemetry
- **Detection**: Bit 45 of `print.fun` (older firmware: legacy `print.xcam.airprint_detector` key or packed `print.xcam.cfg`)
- **Reference**: Reports support for `BambuConfig.airprinting_detector`

---

## BambuState

Root state object representing complete printer telemetry.

**Source**: `src/bpm/bambustate.py`
**Telemetry Root**: `data.get("print", {})`

### Core State Attributes

#### gcode_state
- **Type**: `str`
- **Telemetry**: `print.gcode_state`
- **Valid Values**: `IDLE`, `PREPARE`, `RUNNING`, `PAUSE`, `FINISH`, `FAILED`, `UNKNOWN`
- **Purpose**: Current G-code execution state
- **Reference**: BambuStudio `GCodeState` enum
- **MQTT Structure**: [MQTT Protocol Reference](mqtt-protocol-reference.md)

#### active_tool
- **Type**: `ActiveTool` (IntEnum)
- **Telemetry**: `print.device.extruder.state` (bits 4-7)
- **Valid Values**:
  - `SINGLE_EXTRUDER (-1)`: X1/P1/A1 single toolhead
  - `RIGHT_EXTRUDER (0)`: H2D primary toolhead
  - `LEFT_EXTRUDER (1)`: H2D secondary toolhead
  - `NOT_ACTIVE (15)`: Transitional state
- **Purpose**: Currently active extruder in dual-extruder systems
- **Reference**: BambuStudio `ActiveTool` mapping
- **MQTT Control**: [Select Active Extruder](mqtt-protocol-reference.md#select-active-extruder-dual-extruder)

#### active_ams_id
- **Type**: `int`
- **Telemetry**:
  - Single-extruder (X1/P1/A1): `active_tray_id >> 2`, or the tray id itself for an AMS HT, 128 and up
  - Multi-extruder (H2D): the active extruder's own [active_ams_id](#active_ams_id_1)
- **Valid Range**: `-1` (no AMS), `0-3` (standard AMS), `128-131` (AMS HT)
- **Purpose**: Currently active AMS unit ID
- **Reference**: AMS slot addressing scheme

#### active_tray_id
- **Type**: `int`
- **Telemetry**:
  - Multi-extruder (H2D): Computed via `parseExtruderTrayState` from extruder info
  - Single-extruder (X1/P1/A1): `print.ams.tray_now`; value `255` normalized to `-1`
- **Valid Range**:
  - `0-15`: Standard AMS slots (4 trays × 4 units)
  - `128-135`: AMS HT on a single-extruder printer, the unit's own id
  - `254-255`: External spool
  - `-1`: No tray
- **Purpose**: Current filament tray identifier
- **Reference**: BambuStudio tray indexing
- **MQTT Structure**: [MQTT Protocol Reference](mqtt-protocol-reference.md)

#### active_tray_state
- **Type**: `TrayState` (IntEnum)
- **Telemetry**:
  - Multi-extruder (H2D): Computed from extruder info/status
  - Single-extruder (X1/P1/A1): Computed from `stage_id` — stage 24 → `LOADING`, stage 22 → `UNLOADING`, an AMS tray → `LOADED`, no tray or an external holder (254/255) → `UNLOADED`
- **Valid Values**:
  - `UNLOADED (0)`
  - `LOADED (1)`
  - `LOADING (2)`
  - `UNLOADING (3)`
- **Purpose**: Filament loading operational state
- **Reference**: BambuStudio `TrayState`

#### active_tray_state_name
- **Type**: `str`
- **Telemetry**: Derived from `active_tray_state.name`
- **Purpose**: Human-readable tray state
- **Reference**: N/A (convenience attribute)

#### target_tray_id
- **Type**: `int`
- **Telemetry**: `print.ams.tray_tar`; value `255` normalized to `-1`
- **Valid Range**: Same as `active_tray_id`
- **Purpose**: Next tray to be loaded
- **Reference**: BambuStudio tray targeting

#### is_external_spool_active
- **Type**: `bool`
- **Telemetry**: Computed from `active_tray_id in [254, 255]`
- **Purpose**: Indicates external spool usage
- **Reference**: N/A (derived)

#### active_nozzle_temp
- **Type**: `float`
- **Telemetry**: `print.nozzle_temper` or active extruder temp
- **Unit**: °C
- **Purpose**: Current nozzle temperature
- **Reference**: BambuStudio thermal monitoring
- **MQTT Structure**: [MQTT Protocol Reference](mqtt-protocol-reference.md)

#### active_nozzle_temp_target
- **Type**: `int`
- **Telemetry**: `print.nozzle_target_temper` or extruder target
- **Unit**: °C
- **Purpose**: Target nozzle temperature
- **Reference**: BambuStudio thermal control
- **MQTT Control**: [Set Nozzle Temperature Target](mqtt-protocol-reference.md#set-nozzle-temperature-target)
- **MQTT Structure**: [MQTT Protocol Reference](mqtt-protocol-reference.md)

#### active_nozzle
- **Type**: `NozzleCharacteristics`
- **Telemetry**: The active extruder's `nozzle` (multi-extruder), or built from `print.nozzle_type` / `print.nozzle_diameter` / `print.nozzle_id` (single-extruder)
- **Purpose**: Normalized characteristics (material, diameter, flow family) of the currently active nozzle
- **Reference**: See [NozzleCharacteristics](#nozzlecharacteristics) section. The deprecated `BambuPrinter.nozzle_diameter` / `.nozzle_type` properties are superseded by `active_nozzle.diameter_mm` / `.material`

### AMS Status Attributes

#### ams_status_raw
- **Type**: `int`
- **Telemetry**: `print.ams_status`
- **Purpose**: Raw AMS status bitmask
- **Reference**: BambuStudio AMS status codes
- **MQTT Structure**: [MQTT Protocol Reference](mqtt-protocol-reference.md)

#### ams_status_text
- **Type**: `str`
- **Telemetry**: Parsed from `ams_status_raw`
- **Valid Values**: `Idle`, `Filament Changing`, `RFID Identifying`, `Assist/Engaged`, `Calibration`, `Self Check`, `Debug`, `Unknown`
- **Purpose**: Human-readable AMS status
- **Reference**: BambuStudio AMS state machine

#### filament_step
- **Type**: `FilamentStep` (IntEnum), with `filament_step_type: FilamentStepType`, `filament_step_name: str` and `filament_step_text: str`
- **Telemetry**: Derived from `ams_status_raw`, `target_tray_id` and `hw_switch_state` by `parseFilamentStep`
- **Rule**: only while the `ams_status` high byte is 1 (filament change); otherwise `IDLE`. The low byte is the step code. A target of 254 or 255 is an external-holder load (`VT_LOAD`: 0x02 heat, 0x05 push, 0x06 confirm extruded, 0x07 purge, anything else `IDLE`). A target of -1 is an unload. Otherwise it is an AMS load (0x02 heat, 0x03 cut, 0x04 pull back, 0x05 and 0x06 push, 0x07 purge, 0x08 and 0x0B check position). Code 0x09 is a wait and keeps the step before. With `hw_switch_state` 0 an AMS load names 0x05 "Cut filament" and 0x07 "Pull back current filament", as Studio does.
- **Text**: Studio's labels, e.g. "Heat the nozzle", "Push new filament into extruder", "Confirm extruded"; empty when `IDLE`
- **Reference**: BambuStudio `StatusPanel.cpp` (the filament step update) and `Widgets/FilamentLoad.cpp`

#### hw_switch_state
- **Type**: `int`
- **Telemetry**: `print.hw_switch_state`
- **Valid Values**: 1 filament at the extruder, 0 none, -1 not reported (read as filament present, Studio's default)
- **Purpose**: Chooses Studio's step names for an AMS load (`filament_step`)

#### ams_exist_bits
- **Type**: `int`
- **Telemetry**: `print.ams.ams_exist_bits`
- **Purpose**: Bitmask of connected AMS units
- **Reference**: BambuStudio AMS detection

#### ams_connected_count
- **Type**: `int`
- **Telemetry**: Computed from `bin(ams_exist_bits).count("1")`
- **Valid Range**: `0-4` standard, `0-8` with AMS HT
- **Purpose**: Number of connected AMS units
- **Reference**: N/A (derived)

### Error Handling Attributes

#### print_error
- **Type**: `int`
- **Telemetry**: `print.print_error`
- **Purpose**: Main error code (32-bit HMS error)
- **Decoding**: `decodeError(print_error)` extracts module, severity, message
- **Reference**: BambuStudio HMS error handling
- **MQTT Structure**: [MQTT Protocol Reference](mqtt-protocol-reference.md)

#### hms_errors
- **Type**: `list[dict]`
- **Telemetry**: `print.hms` + decoded `print_error`
- **Structure**: Each error contains `code`, `msg`, `module`, `severity`, `is_critical`, `type`, `url`. `type` is `device_error` (from `print_error`), `device_hms` (from `print.hms`) or `command_error` (a refused command reply, which also carries `command`, `ams_id` and `timestamp`, the epoch second bpm received it). `url`: a `device_hms` entry links `https://e.bambulab.com/?e=<16 hex>`, which redirects to that code's wiki page; a `device_error` (8-digit) entry links Bambu's table of those codes, `https://wiki.bambulab.com/en/hms/error-code`, since the redirector has no page for them.
- **Schema** (`print.hms[]`):

| Field | Type | Description |
| ----- | ---- | ----------- |
| `attr` | int | [Raw HMS attribute/status payload from firmware](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L589) |
| `code` | int | [HMS event/error code](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L589) |
| `action` | int | [Firmware action indicator for the HMS event](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L589) |
| `timestamp` | int | [Event timestamp (epoch seconds)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1914) |
- **Purpose**: List of decoded HMS errors. bpm does not split active from historical entries: `severity` and `is_critical` come from the mask byte alone, so a stale code can read `Fatal`. A consumer that needs "active now" must apply its own rule (bambu-mcp keeps a `device_error` plus the first `device_hms` as active and marks the rest Historical).
- **Update rule**: a `print` frame with no `hms` key (a `gcode_line` ACK, a partial `push_status`) keeps the previous entries. Only an explicit `"hms": []` clears the list. The `print_error` entry (`type: device_error`) is re-derived on every frame.
- **Refused commands**: the printer refuses a load or unload in its `ams_change_filament` reply (`result: fail`, `err_code`), not in `print_error` or `hms`. bpm decodes the `err_code` with `decodeError` into a `command_error` entry, e.g. `HMS_0500-C04F` "The AMS is drying and cannot perform this operation at the moment." It survives the frames that rebuild the list, and goes when `load_filament` / `unload_filament` sends that command again, when the printer replies `result: success` to it (an accepted reply has not been captured yet), or when `clear_command_errors()` is called (BPA calls it when the user dismisses the alert). A reply with no `err_code` gives an entry with an empty `code` and the message "The printer refused the filament change."
- **Buttons**: the `device_error` entry also carries `actions`, the buttons Bambu Studio shows for that `print_error` on this printer, in order: `[{"id", "name", "label", "command"}]` (`bambutools.hmsActions`). They come from `HMS_ACTIONS` in `bambucommands.py`, Studio's per-printer table (`hms_action_<first 3 of serial>.json`), generated by `bambu-mqtt/get_hms_actions.py`. It holds a table for each of the 15 serial prefixes in [`PrinterModel`](#printermodel), at ver `202611031719` (`32X` at `202611031725`). A printer with no table gets `[]`. Studio's retry codes (`HMS_RETRY_CODES`: `0701-8004`, `0701-8005`, `0701-8007`, `0701-8012`, `0702-8012`, `0703-8012`, `07FF-8012`, `07FF-8013`) get Retry (`resume`) and Confirm (`clean_print_error`) on any printer instead of the table, and `0300-8002`/`8003`/`800A` add View Liveview. Ids Studio does not know are dropped. `command` is `resume`, `done` or `abort` (an `ams_control` param), `clean_print_error`, `assistant` (open the error's `url`) or `close` (send nothing), and empty for a button whose command bpm does not send (e.g. `RESUME_PRINTING_PROBELM_SOLVED`, which Studio sends as `command_hms_resume`). Press one with `BambuPrinter.send_hms_action(id)`. Examples: `07FFC006` gives `CONTINUE`; `07FF8007` gives `FILAMENT_EXTRUDED` and `RETRY_FILAMENT_EXTRUDED` (on an H3C: `RETRY_PROBLEM_SOLVED` and `CHECK_ASSISTANT`).
- **Reference**: BambuStudio HMS system, ha-bambulab error decoding
- **MQTT Structure**: [MQTT Protocol Reference](mqtt-protocol-reference.md)

### Network Attributes

#### wifi_signal_strength
- **Type**: `str`
- **Telemetry**: `print.wifi_signal`
- **Unit**: dBm
- **Purpose**: Wi-Fi signal strength indicator
- **Reference**: BambuStudio network monitoring
- **MQTT Structure**: [MQTT Protocol Reference](mqtt-protocol-reference.md)

### Extension Tool Attributes

#### extension_tool
- **Type**: `ExtensionToolState`
- **Telemetry**: `print.device.ext_tool`
- **Purpose**: Toolhead extension-tool interface state — the Toolhead Enhanced Cooling Fan, cutting module, and laser module all report through this one block (H2-series only)
- **Reference**: See [ExtensionToolState](#extensiontoolstate) section

### Top-Level MQTT Fields (Raw)

These fields appear in `print.push_status` payloads. bpm reads some of them; `fan_gear`, `stg`, `filam_bak`, `ams_rfid_status`, `fail_reason`, `online`, `upgrade_state`, `force_upgrade`, `ipcam`, `net` and `upload` are listed for reference and not read.

#### ams
- **Type**: `dict`
- **Telemetry**: `print.ams`
- **Purpose**: AMS aggregate payload root used for AMS unit parsing and spool reconstruction
- **Mapped To**: [ams_units](#ams_units), [ams_exist_bits](#ams_exist_bits), [active_tray_id](#active_tray_id), [spools](#spools)
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `ams` | list[dict] | [AMS unit list (`print.ams.ams[]`)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L220) |
| `ams_exist_bits` | string \| int | [Connected AMS bitmask](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L526) |
| `tray_exist_bits` | string \| int | [Per-slot tray presence bitmask](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L455) |
| `tray_is_bbl_bits` | string \| int | [Bambu tray bitmask](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L220) |
| `tray_tar` | string \| int | [Target tray identifier](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L220) |
| `tray_now` | string \| int | [Active tray identifier](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L500) |
| `tray_pre` | string \| int | [Previous tray identifier](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L220) |
| `tray_read_done_bits` | string \| int | [Tray-read completion bitmask](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L220) |
| `tray_reading_bits` | string \| int | [Tray-read in-progress bitmask](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L220) |
| `version` | int | [AMS payload version marker](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L220) |
| `insert_flag` | bool | [Tray insertion behavior flag](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1714) |
| `power_on_flag` | bool | [Startup tray-read behavior flag](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1712) |
- **`ams[]` Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `id` | string \| int | [AMS unit identifier](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L423) |
| `chip_id` | string | [AMS hardware serial](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L418) |
| `check` | int | [AMS check/status code](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L422) |
| `humidity` | string \| int | [Humidity index](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L426) |
| `humidity_raw` | string \| int | [Raw humidity value](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L427) |
| `temp` | string \| float | [AMS temperature](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L218) |
| `dry_time` | int | [Remaining dry time (minutes)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L428) |
| `dry_sf_reason` | list[int] | Why a dry cannot start now (`AMSDryerRefusal`); `[]` when it can, `[6]` while one runs |
| `dry_setting` | dict | The running dry's order: `dry_temperature` (°C), `dry_duration` (hours), `dry_filament`; -1 / "" when idle |
| `info` | string | [AMS info bitfield (hex string)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L208) |
| `tray` | list[dict] | [Tray list for this AMS unit](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1717) |
- **`ams[].tray[]` Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `id` | string | [Slot ID](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1726) |
| `state` | int | [Tray state code](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1746) |
| `remain` | int | [Remaining filament estimate](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1745) |
| `k` | float \| None | [Pressure advance K; None when there is no reading](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1739) |
| `n` | int | [N coefficient paired with K-factor](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1717) |
| `cali_idx` | int | [Selected calibration profile index](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1281) |
| `total_len` | int | [Total filament length](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1747) |
| `tag_uid` | string | [RFID tag UID](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1717) |
| `tray_id_name` | string | [Human-readable/user tray name](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1004) |
| `tray_info_idx` | string | [Filament preset index](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1002) |
| `tray_type` | string | [Filament material/type](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1005) |
| `tray_sub_brands` | string | [Filament sub-brand/family](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1736) |
| `tray_color` | string | [Filament color code](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1013) |
| `tray_weight` | string | [Tray/spool weight metadata](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1748) |
| `tray_diameter` | string | [Filament diameter metadata](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1717) |
| `tray_temp` | string | [Tray-level temperature metadata](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1717) |
| `tray_time` | string | [Tray-level time metadata](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1717) |
| `bed_temp_type` | string | [Bed temperature profile type selector](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1717) |
| `bed_temp` | string | [Recommended bed temperature](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L957) |
| `nozzle_temp_min` | string | [Recommended minimum nozzle temperature](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1015) |
| `nozzle_temp_max` | string | [Recommended maximum nozzle temperature](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1016) |
| `drying_temp` | string | Recommended drying temperature — maps to [`BambuSpool.drying_temp`](#drying_temp) (`src/bpm/bambuprinter.py` spool construction) |
| `drying_time` | string | Recommended drying duration — maps to [`BambuSpool.drying_time`](#drying_time) (`src/bpm/bambuprinter.py` spool construction) |
| `xcam_info` | string | [Camera/inspection metadata blob](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1717) |
| `tray_uuid` | string | [Tray UUID](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1717) |
| `ctype` | int | [Color type indicator](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1717) |
| `cols` | list[string] | [Additional color palette values](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1717) |

#### device
- **Type**: `dict`
- **Telemetry**: `print.device`
- **Purpose**: Device subsystem container for dual-extruder, CTC, and airduct telemetry blocks
- **Mapped To**: [extruders](#extruders), [active_tool](#active_tool), [chamber_temp](#chamber_temp), [chamber_temp_target](#chamber_temp_target), [airduct_mode](#airduct_mode), [airduct_sub_mode](#airduct_sub_mode)
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `extruder` | dict | [Extruder subsystem block (`print.device.extruder`)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L223) |
| `ctc` | dict | [Chamber thermal controller block (`print.device.ctc`)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L224) |
| `airduct` | dict | [Airduct subsystem block (`print.device.airduct`)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L225) |
| `nozzle` | dict | Nozzle block; `info[]` gives each nozzle's `id`, `type`, `diameter` |
| `ext_tool` | dict | Toolhead extension-tool block: `type`, `mount_3d`, `calib` |

#### device_extruder
- **Type**: `dict`
- **Telemetry**: `print.device.extruder`
- **Purpose**: Multi-extruder status block with active tool and per-extruder telemetry list
- **Mapped To**: [extruders](#extruders), [active_tool](#active_tool)
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `state` | int | [Active extruder/tool selector bitfield](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L399) |
| `info` | list[dict] | [Per-extruder telemetry list (`print.device.extruder.info[]`)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L208) |

#### device_ctc
- **Type**: `dict`
- **Telemetry**: `print.device.ctc`
- **Purpose**: Chamber Thermal Controller payload used for chamber current/target temperatures
- **Mapped To**: [chamber_temp](#chamber_temp), [chamber_temp_target](#chamber_temp_target)
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `info` | dict | [CTC data container](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L208) |
| `info.temp` | int \| float | [Packed current/target chamber temperature value parsed by [`unpackTemperature()`](reference/bpm/bambutools.md#bpm.bambutools.unpackTemperature)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L208) |

#### device_airduct
- **Type**: `dict`
- **Telemetry**: `print.device.airduct`
- **Purpose**: Airduct/HVAC payload used for mode and per-zone actuator state
- **Mapped To**: [airduct_mode](#airduct_mode), [airduct_sub_mode](#airduct_sub_mode), [zone_part_fan_percent](#zone_part_fan_percent), [zone_aux_percent](#zone_aux_percent), [zone_exhaust_percent](#zone_exhaust_percent), [circulation_fan_speed_percent](#circulation_fan_speed_percent), [zone_top_vent_open](#zone_top_vent_open)
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `modeCur` | int | [Current airduct mode](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L272) |
| `subMode` | int | [Current airduct sub-mode](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L275) |
| `parts` | list[dict] | [Per-zone actuator state list](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L288) |
| `parts[].id` | int | [Zone/actuator identifier (`16`, `32`, `48`, `96`)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L288) |
| `parts[].state` | int | [Zone actuator value](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L288) |

#### mc_percent
- **Type**: `int`
- **Telemetry**: `print.mc_percent`
- **Purpose**: Raw print completion percentage from firmware
- **Mapped To**: [print_percentage](#print_percentage)

#### mc_remaining_time
- **Type**: `int`
- **Telemetry**: `print.mc_remaining_time`
- **Unit**: minutes
- **Purpose**: Raw remaining-time estimate from firmware
- **Mapped To**: [remaining_minutes](#remaining_minutes_1)

#### cooling_fan_speed
- **Type**: `str | int`
- **Telemetry**: `print.cooling_fan_speed`
- **Purpose**: Raw part-cooling fan signal used by fallback fan mapping logic
- **Mapped To**: [part_cooling_fan_speed_percent](#part_cooling_fan_speed_percent)

#### fan_gear
- **Type**: `int`
- **Telemetry**: `print.fan_gear`
- **Purpose**: Firmware fan profile/gear indicator for diagnostics and UI parity

#### stg
- **Type**: `list[int]`
- **Telemetry**: `print.stg`
- **Purpose**: Firmware stage sequence/state vector

#### s_obj
- **Type**: `list[Any]`
- **Telemetry**: `print.s_obj`
- **Purpose**: Skipped-object payload list consumed by runtime skipped-object cache

#### filam_bak
- **Type**: `list[Any]`
- **Telemetry**: `print.filam_bak`
- **Purpose**: Firmware filament backup/alternate list block

#### ams_rfid_status
- **Type**: `int`
- **Telemetry**: `print.ams_rfid_status`
- **Purpose**: Raw AMS RFID subsystem status code

#### vt_tray
- **Type**: `dict`
- **Telemetry**: `print.vt_tray`
- **Purpose**: External/manual tray payload block used to construct spool entries
- **Effect on spools**: Replaces the holder (254 or 255) it names in `spools`; the other entries stay, and a frame without `vt_tray` never drops them.
- **Mapped To**: [spools](#spools)
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `id` | string | [External tray identifier (typically `254`/`255`)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1767) |
| `state` | int | [Tray state code](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1780) |
| `remain` | int | [Remaining filament estimate](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1745) |
| `k` | float \| None | [Pressure advance K; None when there is no reading](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1739) |
| `n` | int | [N coefficient paired with K-factor](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1757) |
| `cali_idx` | int | [Selected calibration profile index](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1281) |
| `total_len` | int | Total filament length |
| `tag_uid` | string | [RFID tag UID](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1757) |
| `tray_id_name` | string | [Human-readable/user tray name](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1004) |
| `tray_info_idx` | string | [Filament preset index](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1002) |
| `tray_type` | string | [Filament material/type](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1005) |
| `tray_sub_brands` | string | [Filament sub-brand/family](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1736) |
| `tray_color` | string | [Filament color code](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1013) |
| `tray_weight` | string | [Tray/spool weight metadata](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1748) |
| `tray_diameter` | string | [Filament diameter metadata](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1757) |
| `tray_temp` | string | [Tray-level temperature metadata](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1757) |
| `tray_time` | string | [Tray-level time metadata](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1757) |
| `bed_temp_type` | string | [Bed temperature profile type selector](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1757) |
| `bed_temp` | string | [Recommended bed temperature](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L957) |
| `nozzle_temp_min` | string | [Recommended minimum nozzle temperature](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1015) |
| `nozzle_temp_max` | string | [Recommended maximum nozzle temperature](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1016) |
| `drying_temp` | string | Recommended drying temperature — maps to [`BambuSpool.drying_temp`](#drying_temp) (`src/bpm/bambuprinter.py` spool construction) |
| `drying_time` | string | Recommended drying duration — maps to [`BambuSpool.drying_time`](#drying_time) (`src/bpm/bambuprinter.py` spool construction) |
| `xcam_info` | string | [Camera/inspection metadata blob](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1757) |
| `tray_uuid` | string | [Tray UUID](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1757) |

#### vir_slot
- **Type**: `list[dict]`
- **Telemetry**: `print.vir_slot[]`
- **Purpose**: Virtual external tray entries (typically IDs `254`/`255`) used to construct spool entries
- **Effect on spools**: Replaces each holder (254 and 255) it names in `spools`; an unnamed holder keeps its entry, and a holder never seen before gets one blank `BambuSpool` entry.
- **Mapped To**: [spools](#spools)
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `id` | string | [Virtual tray identifier (typically `254` or `255`)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1804) |
| `state` | int | [Tray state code](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1826) |
| `remain` | int | [Remaining filament estimate](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1745) |
| `k` | float \| None | [Pressure advance K; None when there is no reading](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1739) |
| `n` | int | [N coefficient paired with K-factor](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1798) |
| `cali_idx` | int | [Selected calibration profile index](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1281) |
| `total_len` | int | [Total filament length for this tray profile](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1747) |
| `tag_uid` | string | [RFID tag UID](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1798) |
| `tray_id_name` | string | [Human-readable/user tray name](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1004) |
| `tray_info_idx` | string | [Filament preset index](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1002) |
| `tray_type` | string | [Filament material/type](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1005) |
| `tray_sub_brands` | string | [Filament sub-brand/family](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1736) |
| `tray_color` | string | [Filament color code](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1013) |
| `tray_weight` | string | [Tray/spool weight metadata](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1748) |
| `tray_diameter` | string | [Filament diameter metadata](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1798) |
| `tray_temp` | string | [Tray-level temperature metadata](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1798) |
| `tray_time` | string | [Tray-level time metadata](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1798) |
| `bed_temp_type` | string | [Bed temperature profile type selector](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1798) |
| `bed_temp` | string | [Recommended bed temperature](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L957) |
| `nozzle_temp_min` | string | [Recommended minimum nozzle temperature](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1015) |
| `nozzle_temp_max` | string | [Recommended maximum nozzle temperature](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1016) |
| `drying_temp` | string | Recommended drying temperature — maps to [`BambuSpool.drying_temp`](#drying_temp) (`src/bpm/bambuprinter.py` spool construction) |
| `drying_time` | string | Recommended drying duration — maps to [`BambuSpool.drying_time`](#drying_time) (`src/bpm/bambuprinter.py` spool construction) |
| `xcam_info` | string | [Camera/inspection metadata blob](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1798) |
| `tray_uuid` | string | [Tray UUID](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1798) |
| `ctype` | int | [Color type indicator](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1798) |
| `cols` | list[string] | [Additional color palette values](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1798) |

#### fail_reason
- **Type**: `str | int`
- **Telemetry**: `print.fail_reason`
- **Purpose**: Raw firmware failure reason code/string

#### home_flag
- **Type**: `int`
- **Telemetry**: `print.home_flag`
- **Purpose**: Packed option bitfield for device behavior toggles
- **Mapped To**: [sound_enable](#sound_enable), [auto_recovery](#auto_recovery), [auto_switch_filament](#auto_switch_filament), [filament_tangle_detect](#filament_tangle_detect), [calibrate_remain_flag](#calibrate_remain_flag), [nozzle_blob_detect](#nozzle_blob_detect), [air_print_detect](#air_print_detect), and the matching `has_*_support` flags in [PrinterCapabilities](#printercapabilities)

#### online
- **Type**: `dict`
- **Telemetry**: `print.online`
- **Purpose**: Raw subsystem online/offline status block (e.g. `ahb`, `rfid`, `version`)
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `ahb` | bool | [Online state for `ahb` subsystem](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `rfid` | bool | [Online state for RFID subsystem](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `version` | int | [Online payload version/revision marker](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |

#### upgrade_state
- **Type**: `dict`
- **Telemetry**: `print.upgrade_state`
- **Purpose**: Firmware upgrade state block including status/progress and module details
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `sequence_id` | string \| int | [Upgrade event sequence identifier](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `progress` | string \| int | [Upgrade progress value](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `status` | string | [Upgrade state label](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `consistency_request` | bool | [Consistency-check request flag](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `dis_state` | int | [Device/dispatcher state code](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `err_code` | int | [Upgrade error code](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `force_upgrade` | bool | [Forced-upgrade requirement flag](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `message` | string | [Upgrade status/error message](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `module` | string | [Active module target label](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L227) |
| `new_version_state` | int | [New-version availability state](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `cur_state_code` | int | [Current upgrade state code](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `idx2` | int | [Firmware-provided opaque index/value](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `new_ver_list` | list[Any] | [Firmware-provided version list](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `mc_for_ams_firmware` | dict | [AMS firmware grouping block](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `mc_for_ams_firmware.current_run_firmware_id` | int | [Current running AMS firmware target ID](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `mc_for_ams_firmware.current_firmware_id` | int | [Current AMS firmware ID](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `mc_for_ams_firmware.status` | string | [AMS firmware upgrade state label](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `mc_for_ams_firmware.firmware` | list[dict] | [AMS firmware target list](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |

  | `mc_for_ams_firmware.firmware[]` Field | Type | Description |
  |-----------------------------------------|------|-------------|
  | `id` | int | Firmware target identifier |
  | `name` | string | Firmware target display name |

#### force_upgrade
- **Type**: `bool`
- **Telemetry**: `print.force_upgrade`
- **Purpose**: Indicates forced-upgrade requirement state from firmware

#### ipcam
- **Type**: `dict`
- **Telemetry**: `print.ipcam`
- **Purpose**: Camera service/configuration block (recording, mode bits, stream capabilities)
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `ipcam_dev` | string | [Camera device enabled/disabled flag](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `ipcam_record` | string | [Recording mode](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `timelapse` | string | [Timelapse mode](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L637) |
| `resolution` | string | [Stream/recording resolution](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `tutk_server` | string | [TUTK relay mode](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `mode_bits` | int | [Camera capability/mode bitfield](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |

#### lights_report
- **Type**: `list[dict]`
- **Telemetry**: `print.lights_report`
- **Purpose**: Light status report entries (for example chamber light mode)
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `node` | string | [Light node identifier (for example `chamber_light`)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `mode` | string | [Current node mode/state (for example `on`/`off`)](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1132) |

#### xcam
- **Type**: `dict`
- **Telemetry**: `print.xcam`
- **Purpose**: AI camera/inspection status and feature flags
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `buildplate_marker_detector` | bool | [Buildplate marker detector state](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambuprinter.py#L1855) |
| `first_layer_inspector` | bool | [First-layer inspector/lidar capability state](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L247) |
| `cfg` | int | Packed detector enable and sensitivity bits |
| `spaghetti_detector`, `pileup_detector`, `clump_detector`, `airprint_detector` | bool | Detector state when there is no `cfg` |
| `print_halt` | bool | Without `cfg`, sets that detector's sensitivity to `medium` |

#### net
- **Type**: `dict`
- **Telemetry**: `print.net`
- **Purpose**: Raw network configuration/status block
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `conf` | int | [Network configuration/status code](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `info` | list[dict] | [Interface/address info list](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L208) |

  | `info[]` Field | Type | Description |
  |----------------|------|-------------|
  | `ip` | int | IPv4 address value (integer encoded) |
  | `mask` | int | IPv4 subnet mask value (integer encoded) |

#### upload
- **Type**: `dict`
- **Telemetry**: `print.upload`
- **Purpose**: Raw file upload status block including progress and status text
- **Schema**:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `status` | string | [Upload status/state text](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `progress` | int | [Upload progress value](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |
| `message` | string | [Upload status/error message](https://github.com/synman/bambu-printer-manager/blob/devel/src/bpm/bambustate.py#L200) |

### Collections

#### ams_units
- **Type**: `list[AMSUnitState]`
- **Telemetry**: `print.ams.ams[]` + `info.module[]`
- **Purpose**: Complete state of all connected AMS units
- **Reference**: See [AMSUnitState](#amsunitstate) section
- **MQTT Structure**: [MQTT Protocol Reference](mqtt-protocol-reference.md)

#### extruders
- **Type**: `list[ExtruderState]`
- **Telemetry**: `print.device.extruder.info[]`
- **Purpose**: State of all physical extruders
- **Reference**: See [ExtruderState](#extruderstate) section

#### spools
- **Type**: `list[BambuSpool]`
- **Telemetry**: Aggregated from AMS trays and external spools
- **Purpose**: All filament spools with properties. The list holds the AMS spools in frame order, then external holders 254 and 255, each at most once. AMS spools are rebuilt only from a frame whose `ams_exist_bits` names at least one unit.
- **Reference**: See [BambuSpool](#bambuspool) section / [Code Reference](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool)
- **MQTT Structure**: [MQTT Protocol Reference](mqtt-protocol-reference.md)

#### climate
- **Type**: [`BambuClimate`](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate)
- **Telemetry**: Multiple sources (see BambuClimate section)
- **Purpose**: All temperature, fan, and environmental data
- **Reference**: See [BambuClimate](#bambuclimate) section / [Code Reference](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate)

### Internal/Debug Attributes

#### stat
- **Type**: `str`
- **Telemetry**: `print.stat`
- **Purpose**: Raw status bitmask (hex string) - contains chamber door/lid sensor bits
- **Reference**: BambuStudio status flags

#### fun
- **Type**: `str`
- **Telemetry**: `print.fun`
- **Purpose**: Raw function bitmask (hex string) - contains capability flags
- **Reference**: BambuStudio feature detection

---

## ExtruderState

Physical extruder/toolhead state.

**Source**: `src/bpm/bambustate.py`
**Telemetry Root**: `print.device.extruder.info[id]`

### Identification

#### id
- **Type**: `int`
- **Telemetry**: `extruder.info[].id`
- **Valid Values**: `0` (right/primary), `1` (left/secondary); `-1` (`ActiveTool.SINGLE_EXTRUDER`) on the single-extruder placeholder built for X1/P1/A1 printers, which carry no `extruder.info[]` block at all
- **Purpose**: Physical extruder identifier
- **Reference**: BambuStudio extruder indexing

### Temperature Attributes

#### temp
- **Type**: `float`
- **Telemetry**: `extruder.info[].temp` (unpacked via [`unpackTemperature()`](reference/bpm/bambutools.md#bpm.bambutools.unpackTemperature)); `print.nozzle_temper` on single-extruder printers
- **Unit**: °C
- **Purpose**: Current extruder temperature
- **Reference**: BambuStudio thermal monitoring

#### temp_target
- **Type**: `int`
- **Telemetry**: `extruder.info[].temp` (high 16 bits); `print.nozzle_target_temper` on single-extruder printers
- **Unit**: °C
- **Purpose**: Target extruder temperature
- **MQTT Control**: [Set Nozzle Temperature Target](mqtt-protocol-reference.md#set-nozzle-temperature-target)
- **Reference**: BambuStudio thermal control

### State Attributes

#### info_bits
- **Type**: `int`
- **Telemetry**: `extruder.info[].info`
- **Purpose**: Raw bitmask containing filament sensor states
- **Bit Structure**:
  - Bit 3: Nozzle present
  - Bit 2: Buffer loaded
  - Bit 1: Filament loaded
- **Reference**: BambuStudio `ExtruderInfo` parsing

#### state
- **Type**: `ExtruderInfoState` (IntEnum)
- **Telemetry**: Parsed from `info_bits`
- **Valid Values**:
  - `NO_NOZZLE (0)`: No nozzle detected
  - `EMPTY (1)`: Nozzle present, no filament
  - `BUFFER_LOADED (2)`: Filament in buffer
  - `LOADED (3)`: Filament fully loaded
  - `NOT_AVAILABLE (4)`: Single-extruder printer placeholder — no `extruder.info[]` block exists to parse
- **Purpose**: Filament presence state
- **Reference**: BambuStudio `parseExtruderInfo()`

#### status
- **Type**: `ExtruderStatus` (IntEnum)
- **Telemetry**: `extruder.info[].stat` (parsed)
- **Valid Values**:
  - `IDLE (0)`: Not active
  - `HEATING (1)`: Heating in progress
  - `ACTIVE (2)`: Actively extruding
  - `SUCCESS (3)`: Operation completed
  - `NOT_AVAILABLE (4)`: Single-extruder printer placeholder — no `extruder.info[]` block exists to parse
- **Purpose**: Operational extruder state
- **Reference**: BambuStudio `BBL_EXTRUDER_STATE` enum

### Nozzle Attributes

#### nozzle
- **Type**: `NozzleCharacteristics`
- **Telemetry**: `device.nozzle.info[]`, matched to this extruder by `hnow`/id (multi-extruder), or `print.nozzle_type` / `print.nozzle_diameter` / `print.nozzle_id` (single-extruder)
- **Purpose**: Normalized nozzle characteristics (material, diameter, flow family) for this extruder
- **Reference**: See [NozzleCharacteristics](#nozzlecharacteristics) section

### Tray Assignment Attributes

#### active_tray_id
- **Type**: `int`
- **Telemetry**:
  - Multi-extruder (H2D): Computed from `extruder.info[].hnow`, `extruder.info[].snow`
  - Single-extruder (id == SINGLE_EXTRUDER): `print.ams.tray_now`
- **Valid Range**: `-1`, `0-15`, `128-135` (AMS HT, single-extruder only), `254-255`
- **Purpose**: Currently active tray for this extruder
- **Reference**: BambuStudio tray tracking algorithm

#### active_ams_id
- **Type**: `int`
- **Telemetry**:
  - Multi-extruder (H2D): the high byte of `extruder.info[].snow`
  - Single-extruder (id == SINGLE_EXTRUDER): not set, `-1`
- **Valid Range**: `-1` (no tray, external holder), `0-3`, `128-135` (AMS HT)
- **Purpose**: AMS unit the active tray is in. Two units can feed one extruder, so it can differ from `assigned_to_ams_id`
- **Reference**: BambuStudio extruder parsing

#### target_ams_id
- **Type**: `int`
- **Telemetry**:
  - Multi-extruder (H2D): the high byte of `extruder.info[].star`
  - Single-extruder (id == SINGLE_EXTRUDER): not set, `-1`
- **Valid Range**: Same as [active_ams_id](#active_ams_id_1)
- **Purpose**: AMS unit the target tray is in
- **Reference**: BambuStudio extruder parsing

#### target_tray_id
- **Type**: `int`
- **Telemetry**:
  - Multi-extruder (H2D): Computed from `extruder.info[].htar`, `extruder.info[].star`
  - Single-extruder (id == SINGLE_EXTRUDER): `print.ams.tray_tar`
- **Valid Range**: Same as `active_tray_id`
- **Purpose**: Target tray for this extruder
- **Reference**: BambuStudio tray targeting

#### tray_state
- **Type**: `TrayState` (IntEnum)
- **Telemetry**:
  - Multi-extruder (H2D): Computed from `state` + `status` combination. An idle, empty extruder is `UNLOADED`. Any other idle extruder keeps the previous state of the extruder with the same `id`, and a fresh default when there is none, so the single-extruder placeholder a partial first frame builds is never inherited.
  - Single-extruder (id == SINGLE_EXTRUDER): Computed from `stage_id` — stage 24 → `LOADING`, stage 22 → `UNLOADING`, an AMS tray → `LOADED`, no tray or an external holder (254/255) → `UNLOADED`
- **Purpose**: Loading state for this extruder's tray
- **Reference**: State machine derived from BambuStudio

#### assigned_to_ams_id
- **Type**: `int`
- **Telemetry**:
  - Multi-extruder (H2D): Set when AMS unit reports H2D extruder assignment
  - Single-extruder: `active_tray_id >> 2`, or the tray id itself for an AMS HT, when a valid tray is loaded; `-1` when no tray (external spool or idle)
- **Valid Range**: `-1`, `0-3`, `128-131`
- **Purpose**: AMS unit assigned to this extruder
- **Reference**: BambuStudio dual-extruder AMS routing

---

## NozzleCharacteristics

Normalized nozzle material, diameter, and flow-family metadata, built from either raw telemetry fields or an encoded nozzle identifier (e.g. `HS00-0.4`). Held in [`ExtruderState.nozzle`](#nozzle) (per-extruder) and [`BambuState.active_nozzle`](#active_nozzle) (the currently active extruder's nozzle). Frozen dataclass — built fresh each frame via `NozzleCharacteristics.from_telemetry()`.

**Source**: `src/bpm/bambustate.py`
**Telemetry Root**: `print.device.nozzle.info[]` (matched to an extruder by `hnow`/id), or `print.nozzle_type` / `print.nozzle_diameter` / `print.nozzle_id` on single-extruder printers

### Identification

#### material
- **Type**: `NozzleType` (Enum)
- **Default**: `NozzleType.UNKNOWN`
- **Telemetry**: `nozzle.info[].type` (e.g. `"hardened_steel"`), or parsed from an encoded identifier's material code when the telemetry string is absent or unrecognized
- **Purpose**: Canonical nozzle material
- **Reference**: See [NozzleType](#nozzletype)

#### diameter_mm
- **Type**: `float`
- **Default**: `0.0`
- **Telemetry**: `nozzle.info[].diameter`
- **Unit**: mm
- **Purpose**: Nozzle diameter

#### flow
- **Type**: `NozzleFlowType` (Enum)
- **Default**: `NozzleFlowType.UNKNOWN`
- **Telemetry**: Parsed from the encoded identifier in `nozzle.info[].type` / `print.nozzle_type` or `nozzle_id`; `NozzleFlowType.STANDARD` is the default on the single-extruder fallback path when neither carries a flow code
- **Purpose**: Nozzle flow family (standard / high-flow / TPU high-flow)
- **Reference**: See [NozzleFlowType](#nozzleflowtype)

#### encoded_id
- **Type**: `str`
- **Default**: `""`
- **Telemetry**: `print.nozzle_id` on single-extruder printers (e.g. `"HS00-0.4"`). On multi-extruder printers it holds `nozzle.info[].id`, the integer nozzle id, as text
- **Purpose**: Raw encoded nozzle identifier, when the printer reports one

#### telemetry_type_raw
- **Type**: `str`
- **Default**: `""`
- **Telemetry**: `nozzle.info[].type` / `print.nozzle_type`, verbatim
- **Purpose**: The original raw `nozzle_type` telemetry string, preserved even when it does not map to a known `NozzleType`

### Methods

- **`from_telemetry(nozzle_type, nozzle_diameter, nozzle_id=None, flow_type=NozzleFlowType.UNKNOWN)`**: builds an instance from raw telemetry fields, resolving `material` from `nozzle_type` first and, when still unknown, from a parseable `nozzle_id`; a flow code in `nozzle_id` overrides one from `nozzle_type`.
- **`to_identifier()`**: returns `encoded_id` when present; otherwise builds one from `material`/`flow`/`diameter_mm` via [`build_nozzle_identifier()`](reference/bpm/bambutools.md#bpm.bambutools.build_nozzle_identifier). Returns `""` when `flow` is `UNKNOWN`.

---

## ExtensionToolState

State of the toolhead extension-tool interface (H2-series only): the Toolhead Enhanced Cooling Fan, the cutting module, and the laser module all report through this one block. Held in [`BambuState.extension_tool`](#extension_tool). Frozen dataclass.

**Source**: `src/bpm/bambustate.py`
**Telemetry Root**: `print.device.ext_tool`

### Fields

#### tool_type
- **Type**: `ExtensionToolType` (Enum)
- **Default**: `ExtensionToolType.NONE`
- **Telemetry**: `device.ext_tool.type`
- **Purpose**: Attached tool type
- **Note**: On cable loss the printer reports `type` as `""` (`NONE`) with `mount_state` `NO_CABLE` — key presence checks use `mount_state`, not `tool_type` alone
- **Reference**: See [ExtensionToolType](#extensiontooltype)

#### mount_state
- **Type**: `ExtensionToolMountState` (IntEnum)
- **Default**: `ExtensionToolMountState.UNKNOWN`
- **Telemetry**: `device.ext_tool.mount_3d`
- **Purpose**: Mount state; `MOUNTED` is the only healthy attached state
- **Reference**: See [ExtensionToolMountState](#extensiontoolmountstate)

#### calibration_raw
- **Type**: `int`
- **Default**: `-1`
- **Telemetry**: `device.ext_tool.calib`
- **Purpose**: Raw calibration value (`0`=none, `1`=first, `2`=mount, per BambuStudio's `CalibState`)

#### type_raw
- **Type**: `str`
- **Default**: `""`
- **Telemetry**: `device.ext_tool.type`, verbatim
- **Purpose**: Raw type code from telemetry, preserved for unrecognized tools

### Computed Properties

#### is_enhanced_cooling_fan_mounted
- **Type**: `bool` (property)
- **Purpose**: `True` when the Toolhead Enhanced Cooling Fan is mounted with its cable connected (`tool_type == ENHANCED_COOLING_FAN and mount_state == MOUNTED`)

---

## AMSUnitState

Individual AMS unit state and drying control.

**Source**: `src/bpm/bambustate.py`
**Telemetry Root**: `print.ams.ams[id]`

### Identification

#### ams_id
- **Type**: `int`
- **Telemetry**: `ams[].id`
- **Valid Range**:
  - `0-3`: Standard AMS units
  - `128-131`: AMS HT units
- **Purpose**: Unique AMS unit identifier
- **Reference**: BambuStudio AMS addressing

#### chip_id
- **Type**: `str`
- **Telemetry**: `info.module[].sn` where module name starts with `n3f/`, `n3s/`, or `ams`
- **Purpose**: Hardware serial number
- **Reference**: BambuStudio module enumeration

#### model
- **Type**: `AMSModel` (IntEnum)
- **Telemetry**: Parsed from `ams[].info` bits 0-3, or derived from `chip_id` prefix
- **Valid Values**:
  - `UNKNOWN (0)`
  - `AMS_1 (1)`: First generation (SN: 006xxx)
  - `AMS_LITE (2)`: Lite variant (SN: 03Cxxx)
  - `AMS_2_PRO (3)`: Second gen Pro / N3F (SN: 19Cxxx)
  - `AMS_HT (4)`: High-Temp / N3S (SN: 19Fxxx)
- **Purpose**: AMS hardware model type
- **Reference**: BambuStudio `AMSModel` enum, serial prefix mapping

### Temperature Attributes

#### temp_actual
- **Type**: `float`
- **Telemetry**: `ams[].temp`
- **Unit**: °C
- **Purpose**: Current AMS internal temperature
- **Reference**: BambuStudio thermal monitoring

### Humidity Attributes

#### humidity_index
- **Type**: `int`
- **Telemetry**: `ams[].humidity`
- **Valid Range**: `1-5` (levels)
- **Purpose**: Humidity level index
- **Reference**: BambuStudio humidity display

#### humidity_raw
- **Type**: `int`
- **Telemetry**: `ams[].humidity_raw`
- **Valid Range**: `0-100` (%)
- **Purpose**: Raw humidity percentage
- **Reference**: BambuStudio sensor data

### AMS Info Bit Field Attributes

All attributes below are extracted from the 32-bit `ams[].info` hex value.

**Reference**: BambuStudio `DevFilaSystem.cpp` `ParseAmsInfo()` function

#### ams_info
- **Type**: `int`
- **Telemetry**: `ams[].info` (hex string converted to int)
- **Purpose**: Raw AMS info bitmask containing all drying/assignment data
- **Reference**: BambuStudio AMS telemetry

#### dryer
- **Type**: `AMSDryerState | None`
- **Purpose**: The unit's filament dryer. Set on an AMS 2 Pro or AMS HT the first time its model is known, from `info.module[].sn` (a version reply alone is enough) or `ams[].info`, before that frame's dryer fields are read. A serial whose prefix bpm does not know leaves an already-known model unchanged. `None` with `model` `UNKNOWN` means the unit has not reported yet; `None` with any other model means the unit has no dryer. Serialized as a nested object, or `null`.
- **Reference**: see [AMSDryerState](#amsdryerstate)

### Tray Management

#### tray_exists
- **Type**: `list[bool]`
- **Telemetry**: `print.ams.tray_exist_bits` (parsed per-AMS)
- **Size**: `4` for standard AMS, `1` for AMS HT
- **Bit Mapping**:
  - Standard AMS (id 0-3): shift = `4 * id`, check 4 bits
  - AMS HT (id 128-131): shift = `16 + (id - 128)`, check 1 bit
- **Purpose**: Which tray slots have filament present
- **Reference**: BambuStudio tray existence detection

#### assigned_to_extruder
- **Type**: `ActiveTool` (IntEnum)
- **Telemetry**: `ams[].info` bits 8-11 (extruder_id)
- **Purpose**: Target extruder for H2D dual-extruder systems
- **Reference**: BambuStudio H2D AMS routing

---

## AMSDryerState

The filament dryer of an AMS 2 Pro or AMS HT, held in `AMSUnitState.dryer`. Measured values are plain; values the printer was ordered to use end in `_target`.

**Source**: `src/bpm/bambustate.py`
**Telemetry Root**: `print.ams.ams[id]`, and the `ams_filament_drying` command reply

### Heater And Fans

All four are extracted from the 32-bit `ams[].info` hex value (BambuStudio `DevFilaSystem.cpp` `ParseAmsInfo()`).

#### state
- **Type**: `AMSHeatingState` (IntEnum)
- **Telemetry**: `ams[].info` bits 4-7
- **Valid Values**:
  - `OFF (0)`: No drying active
  - `CHECKING (1)`: Checking drying status
  - `DRYING (2)`: Active drying phase
  - `COOLING (3)`: Cooling after drying
  - `STOPPING (4)`: Stopping drying process
  - `ERROR (5)`: Error state
  - `CANNOT_STOP_HEAT_OOC (6)`: Heat control out of control
  - `PRODUCT_TEST (7)`: Product testing mode
  - `UNKNOWN_<code>`: Any other code the printer reports, kept with its raw value
- **Purpose**: The dryer's heater state
- **Reference**: BambuStudio `DryStatus` enum

#### sub_status
- **Type**: `AMSDryerSubStatus` (IntEnum)
- **Telemetry**: `ams[].info` bits 22-25
- **Valid Values**:
  - `OFF (0)`: No active drying phase
  - `HEATING (1)`: Heating phase
  - `DEHUMIDIFY (2)`: Dehumidification phase
  - `UNKNOWN_<code>`: Any other code the printer reports (for example `UNKNOWN_4`), kept with its raw value
- **Purpose**: Specific drying cycle phase
- **Reference**: BambuStudio `DrySubStatus` enum

#### fan1_status, fan2_status
- **Type**: `AMSDryerFanStatus` (IntEnum)
- **Telemetry**: `ams[].info` bits 18-19 and 20-21
- **Valid Values**: `OFF (0)`, `ON (1)`, or `UNKNOWN_<code>` for any other code, kept with its raw value
- **Purpose**: Drying fan states
- **Reference**: BambuStudio `DryFanStatus` enum

### Time And Order

#### remaining_minutes
- **Type**: `int`
- **Telemetry**: `ams[].dry_time`
- **Unit**: Minutes
- **Purpose**: Time left in the running dry

#### temp_target, duration_target_hours, filament_target
- **Type**: `int`, `int`, `str`
- **Telemetry**: `ams[].dry_setting.dry_temperature` / `.dry_duration` / `.dry_filament`; an accepted `ams_filament_drying` start reply (`mode` 1) also sets `temp_target` from its `temp`, and an accepted stop reply (`mode` 0) sets it to -1
- **Unit**: °C, hours
- **Purpose**: The running dry's order; `-1` / `""` when idle. `temp_target` is the order, never a measured temperature (`AMSUnitState.temp_actual` is)

### Refusals

#### refusals
- **Type**: `list[int]` (values of `AMSDryerRefusal`; unknown values are kept)
- **Telemetry**: `ams[].dry_sf_reason`
- **Valid Values**:
  - `TASK_OCCUPIED (0)`, `INSUFFICIENT_POWER (1)`, `AMS_BUSY (2)` (calibrating, reading RFID, loading or unloading)
  - `FILAMENT_AT_OUTLET (3)`: filament fed past the AMS outlet; unload before drying
  - `INITIATING_DRYING (4)`, `NOT_SUPPORTED_IN_2D_MODE (5)`, `DRYING_IN_PROGRESS (6)`, `UPGRADING (7)`
  - `INSUFFICIENT_POWER_PLUG_IN (8)`, `FILAMENT_AT_OUTLET_MANUAL_UNLOAD (10)`
- **Purpose**: Why the dryer cannot start now. An empty list means a dry can start; `[6]` alone means one is running. Kept when a frame omits the key.
- **Reference**: BambuStudio `DevAms::CannotDryReason` (`DevFilaSystem.h`)

#### refusal_message
- **Type**: `str`
- **Source**: `dryerRefusalMessage(refusals)`
- **Purpose**: BambuStudio's explanation, one line per reason shown; empty when a dry can start
- **Reference**: BambuStudio `AMSDryControl.cpp` `organize_cannot_reasons_text`

#### fail_code, fail_message, fail_count
- **Type**: `str`, `str`, `int`
- **Telemetry**: the `ams_filament_drying` command reply with `result: fail` and its `err_code`
- **Purpose**: Why the printer refused the last drying command (e.g. `HMS_0500-C04B`, filament in AMS outlet), decoded from `HMS_STATUS`. Code and message clear on the next accepted reply; the count only grows, so a consumer can tell a new refusal from an old one.

---

## BambuClimate

All environmental, thermal, and fan control data.

**Source**: `src/bpm/bambustate.py`
**Telemetry Root**: Multiple sources

### Bed Temperature

#### bed_temp
- **Type**: `float`
- **Telemetry**: `print.bed_temper`
- **Unit**: °C
- **Purpose**: Current bed temperature
- **Reference**: BambuStudio thermal monitoring

#### bed_temp_target
- **Type**: `int`
- **Telemetry**: `print.bed_target_temper`
- **Unit**: °C
- **Purpose**: Target bed temperature
- **Reference**: BambuStudio thermal control
- **MQTT Control**: [Set Bed Temperature Target](mqtt-protocol-reference.md#set-bed-temperature-target)

### Chamber Temperature

#### chamber_temp
- **Type**: `float`
- **Telemetry**: `print.device.ctc.info.temp` (unpacked) or `print.chamber_temper`
- **Unit**: °C
- **Purpose**: Current chamber temperature
- **Override**: with no CTC block, `chamber_temper` is ignored when [`BambuConfig.external_chamber`](#external_chamber) is True; `BambuPrinter.set_chamber_temp(value)` injects the reading
- **Reference**: BambuStudio CTC decoding

#### chamber_temp_target
- **Type**: `int`
- **Telemetry**: `print.device.ctc.info.temp` (high 16 bits) or set via `set_ctt` command
- **Unit**: °C
- **Purpose**: Target chamber temperature
- **Reference**: BambuStudio chamber control
- **MQTT Control**: [Set Chamber Temperature Target](mqtt-protocol-reference.md#set-chamber-temperature-target)

### Air Conditioning Control

#### air_conditioning_mode
- **Type**: `AirConditioningMode` (IntEnum)
- **Telemetry**: Derived from `print.device.airduct.modeCur`
- **Valid Values**:
  - `NOT_SUPPORTED (-1)`: No AC system
  - `COOL_MODE (0)`: Cooling/vent mode
  - `HEAT_MODE (1)`: Heating/recirculation mode
- **Purpose**: Chamber climate control mode
- **Reference**: BambuStudio airduct mode mapping

#### airduct_mode
- **Type**: `int`
- **Telemetry**: `print.device.airduct.modeCur`
- **Purpose**: Raw airduct mode value
- **Reference**: BambuStudio airduct control
- **MQTT Control**: [Chamber Air Conditioning Mode](mqtt-protocol-reference.md#chamber-air-conditioning-mode)

#### airduct_sub_mode
- **Type**: `int`
- **Telemetry**: `print.device.airduct.subMode`
- **Purpose**: Raw airduct sub-mode value. Observed on an H2D 2026-12-17: `1` while the air filtration flag was on, with `airduct_mode` still `0`, and `0` when it was off. The printer sets it from `set_airduct` with `modeId` 0 and `submode` 1. This reading comes from the operator's toggling against the raw report stream, not from a vendor table.
- **Reference**: BambuStudio airduct control

#### air_filtration_on
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: The cooling-mode filter switch. `True` when `airduct_sub_mode == 1`, the test Bambu Studio's `IsCoolingFilerOn()` uses. Only meaningful when `capabilities.has_cooling_filter` is true. Set it with `BambuPrinter.set_air_filtration(on)`
- **Reference**: BambuStudio `DevFan.h`

### Fan Speed Attributes

All fan speeds are scaled 0-100%.

#### part_cooling_fan_speed_percent
- **Type**: `int`
- **Telemetry**: `print.cooling_fan_speed` (scaled) or `airduct.parts[16].state`
- **Valid Range**: `0-100`
- **Unit**: %
- **Purpose**: Part cooling fan speed
- **Reference**: BambuStudio fan control, scaled via [`scaleFanSpeed()`](reference/bpm/bambutools.md#bpm.bambutools.scaleFanSpeed) (0-15 → 0-100)

#### part_cooling_fan_speed_target_percent
- **Type**: `int`
- **Telemetry**: Currently mirrors `part_cooling_fan_speed_percent`
- **Valid Range**: `0-100`
- **Unit**: %
- **Purpose**: Target part cooling fan speed
- **Reference**: BambuStudio fan targets
- **MQTT Control**: [Part Cooling Fan (Layer Cooling)](mqtt-protocol-reference.md#part-cooling-fan-layer-cooling)

#### aux_fan_speed_percent
- **Type**: `int`
- **Telemetry**: `print.big_fan1_speed` (scaled) or `airduct.parts[32].state`
- **Valid Range**: `0-100`
- **Unit**: %
- **Purpose**: Auxiliary fan speed
- **Reference**: BambuStudio fan control
- **MQTT Control**: [Aux Fan (Chamber Recirculation)](mqtt-protocol-reference.md#aux-fan-chamber-recirculation)

#### exhaust_fan_speed_percent
- **Type**: `int`
- **Telemetry**: `print.big_fan2_speed` (scaled) or `airduct.parts[48].state`
- **Valid Range**: `0-100`
- **Unit**: %
- **Purpose**: Exhaust/chamber fan speed
- **Override**: kept as injected when [`BambuConfig.external_exhaust_fan`](#external_exhaust_fan) is True
- **Reference**: BambuStudio fan control
- **MQTT Control**: [Exhaust Fan](mqtt-protocol-reference.md#exhaust-fan)

#### heatbreak_fan_speed_percent
- **Type**: `int`
- **Telemetry**: `print.heatbreak_fan_speed` (scaled)
- **Valid Range**: `0-100`
- **Unit**: %
- **Purpose**: Heatbreak cooling fan speed
- **Reference**: BambuStudio fan control

#### enhanced_cooling_fan_target_percent
- **Type**: `int`
- **Default**: `0`
- **Valid Range**: `0-100`
- **Unit**: %
- **Purpose**: Commanded speed for the Toolhead Enhanced Cooling Fan (`M106 P9`), set by [`BambuPrinter.set_enhanced_cooling_fan_speed_target_percent()`](reference/bpm/bambuprinter.md#bpm.bambuprinter.BambuPrinter.set_enhanced_cooling_fan_speed_target_percent)
- **Reference**: Unlike every other fan field, this is **never** updated from telemetry — the printer publishes no run-state for this fan (verified fw 01.03.00.00), so the last commanded value is the only state that exists. Reset to `0` by the parser only when [`extension_tool`](#extension_tool)'s `mount_state` leaves `MOUNTED` (unplugged/removed), since the commanded value no longer describes reality.

### Zone Control Attributes

#### circulation_fan_speed_percent
- **Type**: `int`
- **Telemetry**: `print.device.airduct.parts[96].state`
- **Valid Range**: `0-100`
- **Unit**: %
- **Purpose**: Chamber Heat Circulation Fan speed, the fan inside the H2 Chamber Heater beside the PTC element. The firmware's heating mode (`airduct_mode` 1, `modeList` `off: [32, 48]`) stops the aux and exhaust fans and runs this one, so while the chamber heats it is the only chamber fan above 0
- **Reference**: Bambu H2 cooling fan system wiki ("Chamber Heat Circulation Fan"); Bambu Studio `DevFan.h` `FAN_INNNER_LOOP_FAN_0_IDX = 6` — part id `96` is `0x60`, type bits `0` (fan) and fan index `6`, so this part is a fan, not a damper

#### zone_part_fan_percent
- **Type**: `int`
- **Telemetry**: `print.device.airduct.parts[16].state`
- **Valid Range**: `0-100`
- **Unit**: %
- **Purpose**: Internal part fan zone control
- **Reference**: BambuStudio zone mapping

#### zone_aux_percent
- **Type**: `int`
- **Telemetry**: `print.device.airduct.parts[32].state`
- **Valid Range**: `0-100`
- **Unit**: %
- **Purpose**: Auxiliary fan zone control
- **Reference**: BambuStudio zone mapping

#### zone_exhaust_percent
- **Type**: `int`
- **Telemetry**: `print.device.airduct.parts[48].state`
- **Valid Range**: `0-100`
- **Unit**: %
- **Purpose**: Exhaust fan zone control
- **Override**: kept as injected when [`BambuConfig.external_exhaust_fan`](#external_exhaust_fan) is True
- **Reference**: BambuStudio zone mapping

#### zone_top_vent_open
- **Type**: `bool`
- **Telemetry**: Computed from `zone_exhaust_percent > 0`
- **Purpose**: Top vent open state (derived)
- **Reference**: Bambu H2 cooling fan system wiki: the Automatic Top Vent (inlet) and the Active Chamber Exhaust Grille (outlet) open together whenever the Chamber Exhaust Fan runs, and close in heating mode

### Door/Lid Sensors

#### is_chamber_door_open
- **Type**: `bool`
- **Telemetry**: `print.stat` bit 23
- **Purpose**: Chamber door open sensor (H2 series)
- **Capability**: Requires `PrinterCapabilities.has_chamber_door_sensor`
- **Reference**: BambuStudio `fun` bit 12 detection, `stat` bit 23 state

#### is_chamber_lid_open
- **Type**: `bool`
- **Telemetry**: `print.stat` bit 24
- **Purpose**: Chamber lid open sensor (H2 series)
- **Capability**: Requires `PrinterCapabilities.has_chamber_door_sensor`
- **Reference**: BambuStudio `stat` bit 24 state

---

## BambuSpool

Filament spool properties and state.

**Source**: `src/bpm/bambuspool.py`
**Telemetry Root**: `print.ams.ams[].tray[]` or virtual spool

### Identification

#### id
- **Type**: `int`
- **Telemetry**: Computed from AMS/tray combination — standard AMS: `ams_id * 4 + slot_id`; AMS HT: `ams_id - 128 + 16`; external: the raw `vt_tray`/`vir_slot` tray id
- **Valid Range**: `0-15` (standard AMS: `ams_id` 0-3 × 4 slots), `16+` (AMS HT, one id per unit), `254-255` (external)
- **Purpose**: Global spool identifier
- **Reference**: BambuStudio spool indexing

#### slot_id
- **Type**: `int`
- **Telemetry**: Tray index within AMS
- **Valid Range**: `0-3` (standard AMS), `0` (AMS HT), `254-255` (external)
- **Purpose**: Physical slot number
- **Reference**: BambuStudio tray addressing

#### ams_id
- **Type**: `int`
- **Telemetry**: Parent AMS unit ID
- **Valid Range**: `-1` (external), `0-3`, `128-131`
- **Purpose**: Associated AMS unit
- **Reference**: BambuStudio AMS association

### Filament Properties

#### name
- **Type**: `str`
- **Telemetry**: `tray[].tray_id_name`
- **Purpose**: Filament product name
- **Reference**: BambuStudio filament database. Do not confuse with [`tray_info_idx`](#tray_info_idx), a separate field carrying the filament preset index

#### type
- **Type**: `str`
- **Telemetry**: `tray[].tray_type`
- **Examples**: `PLA`, `PETG`, `ABS`, `TPU`, `ASA`, `PA`, `PET`, etc.
- **Purpose**: Filament material type
- **Reference**: BambuStudio material types

#### sub_brands
- **Type**: `str`
- **Telemetry**: `tray[].tray_sub_brands`
- **Examples**: `Matte`, `Pro`, `Tough`, `Support`, etc.
- **Purpose**: Filament variant/specialization
- **Reference**: Bambu Lab product variants

#### color
- **Type**: `str`
- **Telemetry**: `tray[].tray_color` (hex code converted via `webcolors`)
- **Format**: color name, else hex `#RRGGBBAA` as the tray reports it; `""` when it reports none
- **Purpose**: Filament color
- **Reference**: BambuStudio color handling

#### tray_info_idx
- **Type**: `str`
- **Telemetry**: `tray[].tray_info_idx`
- **Purpose**: Filament preset index in Bambu Studio
- **Reference**: BambuStudio filament database indexing
- **Catalog**: `bambucommands.FILAMENT_CATALOG` is a list whose entries carry this value as `tray_info_idx`. It is generated from Bambu Studio's system filament profiles by `bambu-mqtt/get_filament_data.py`. Each entry carries name, vendor, `filament_type`, nozzle and plate temperatures, and Studio's AMS drying preset:
  - `drying_temp_idle` / `drying_hours_idle`, `drying_temp_print` / `drying_hours_print`: dicts keyed by `AMSModel` name (`AMS_2_PRO`, `AMS_HT`). Temperatures are °C. Times are **hours**, the unit of the `ams_filament_drying` command's `duration`.
  - `drying_full_dry`: the AMS models Studio says can dry this filament completely.
  - `drying_heat_distortion_temp`, `drying_softening_temp`: °C. Studio warns above the first and sends the second as the command's `cooling_temp`.

### Temperature Settings

#### bed_temp
- **Type**: `int`
- **Telemetry**: `tray[].bed_temp`
- **Unit**: °C
- **Purpose**: Recommended bed temperature
- **Reference**: BambuStudio filament profiles

#### nozzle_temp_min
- **Type**: `int`
- **Telemetry**: `tray[].nozzle_temp_min`
- **Unit**: °C
- **Purpose**: Minimum safe nozzle temperature
- **Reference**: BambuStudio filament profiles
- **MQTT Control**: [Set Filament Details / Spool Settings](mqtt-protocol-reference.md#set-filament-details-spool-settings)

#### nozzle_temp_max
- **Type**: `int`
- **Telemetry**: `tray[].nozzle_temp_max`
- **Unit**: °C
- **Purpose**: Maximum safe nozzle temperature
- **Reference**: BambuStudio filament profiles
- **MQTT Control**: [Set Filament Details / Spool Settings](mqtt-protocol-reference.md#set-filament-details-spool-settings)

#### drying_temp
- **Type**: `int`
- **Telemetry**: `tray[].drying_temp`
- **Unit**: °C
- **Purpose**: Recommended drying temperature
- **Reference**: BambuStudio filament drying settings
- **MQTT Control**: [AMS Filament Drying](mqtt-protocol-reference.md#ams-filament-drying)

#### drying_time
- **Type**: `int`
- **Telemetry**: `tray[].drying_time`
- **Unit**: Hours
- **Purpose**: Recommended drying duration
- **Reference**: BambuStudio filament drying settings
- **MQTT Control**: [AMS Filament Drying](mqtt-protocol-reference.md#ams-filament-drying)

### Print Settings

#### k
- **Type**: `float | None`
- **Telemetry**: `tray[].k` when the printer reports it there (A1, P1S). Otherwise the `k_value` of the saved row that `tray[].cali_idx` names in the printer's `extrusion_cali_get` reply (H2D). bpm sends that query itself on `refresh()` and when a tray names a row it has not read.
- **Purpose**: Pressure advance K-Factor. `None` means no reading: the tray uses the printer's default profile (`cali_idx` -1), or the saved table has not arrived yet.

#### cali_idx
- **Type**: `int`
- **Telemetry**: `tray[].cali_idx`
- **Purpose**: The saved extrusion calibration row this tray uses. -1 is the printer's default profile.
- **Reference**: BambuStudio pressure advance tuning

### Spool Status

#### remaining_percent
- **Type**: `int`
- **Telemetry**: `tray[].remain`
- **Valid Range**: `0-100`; `-1` when the tray reports none, and always for an external spool or an AMS Lite slot
- **Unit**: %
- **Purpose**: Estimated remaining filament
- **Reference**: BambuStudio filament tracking

#### state
- **Type**: `int`
- **Telemetry**: `tray[].state`
- **Purpose**: Spool operational state
- **Reference**: BambuStudio tray state

#### total_length
- **Type**: `int`
- **Telemetry**: `tray[].total_len`
- **Unit**: mm
- **Purpose**: Total filament length on spool
- **Reference**: BambuStudio filament tracking

#### tray_weight
- **Type**: `int`
- **Telemetry**: `tray[].tray_weight`
- **Unit**: grams
- **Purpose**: Current spool weight
- **Reference**: BambuStudio weighing system

---

## ProjectInfo

Details of the associated project (3MF file) including metadata and identification.

**Source**: `src/bpm/bambuproject.py`

### Identification Attributes

#### id
- **Type**: `str`
- **Default**: `""`
- **Purpose**: The unique identifier for this project (3MF storage location)
- **Format**: Full path on printer or FTPS server (e.g., `/cache/my_model.3mf`)
- **Reference**: FTPS file path or project identifier

#### name
- **Type**: `str`
- **Default**: `""`
- **Purpose**: The filename portion of the 3MF id
- **Example**: `"my_model.3mf"`
- **Reference**: Extracted from the `id` path

#### size
- **Type**: `int`
- **Default**: `0`
- **Unit**: bytes
- **Purpose**: The size of this 3MF file
- **Reference**: File system metadata

#### timestamp
- **Type**: `int`
- **Default**: `0`
- **Unit**: epoch seconds
- **Purpose**: The epoch timestamp of this 3MF file
- **Reference**: File modification time

#### md5
- **Type**: `str`
- **Default**: `""`
- **Purpose**: The MD5 checksum of this 3MF file
- **Format**: 32-character hexadecimal string
- **Usage**: Cache validation and file integrity verification
- **Reference**: Computed via `get_file_md5()` utility

### Print Configuration

#### plate_num
- **Type**: `int`
- **Default**: `1`
- **Valid Range**: `1-N` (depends on model capabilities)
- **Purpose**: The plate number this 3MF targets
- **Reference**: BambuStudio multi-plate support

#### metadata
- **Type**: `dict`
- **Default**: `{}` (empty dict)
- **Purpose**: The associated metadata of this 3MF file for `plate_num`, populated by `get_project_info()`
- **Content**: Extracted from 3MF files:
  - `map` — full `Metadata/plate_N.json` content (bounding boxes, filament ids/colors per plate)
  - `filament` — normalized per-filament list from `Metadata/slice_info.config` (falls back to `Metadata/project_settings.config`, then the plate gcode header, when `slice_info.config` is sparse)
  - `thumbnail` / `topimg` — base64 `data:image/png;base64,...` URIs from `Metadata/plate_N.png` / `Metadata/top_N.png`
  - `ams_mapping`, `filament_extruders`, `physical_extruder_map`, `external_spool_trays` — AMS/extruder assignment data derived from `slice_info.config` and the plate gcode's config block (see Key Subfields below)
  - `slicer_settings` — key slicer parameters from `Metadata/project_settings.config`; keys always present, each falling back to a hard-coded default when the file is absent or lacks that key
- **Key Subfields**:
  - `thumbnail` (`str`) — `data:image/png;base64,...`, from `Metadata/plate_N.png`
  - `topimg` (`str`) — `data:image/png;base64,...`, from `Metadata/top_N.png`
  - `map` (`dict`) — full `Metadata/plate_N.json` content, including `filament_ids`, `filament_colors`, and `bbox_objects` (each enriched with an integer `id` from `slice_info.config`'s `identify_id`)
  - `map.bbox_objects` - Array of objects in the model; each entry carries the slicer's own keys plus `id` (`int`, `identify_id` from `slice_info.config`, added by `get_project_info`), `name` (`str`, slicer object name) and `bbox` (`list`, bounding-box extents `[x_min, y_min, x_max, y_max]`). Used with [Skip Objects During Print](mqtt-protocol-reference.md#skip-objects-during-print) — the `id` values are passed directly to `BambuPrinter.skip_objects`.
  - `map.bed_type` - Type of print bed (e.g., "textured_plate")
  - `filament` (`list[dict]`) - Array of filaments with `id` (1-indexed), `type`, `color` (`#RRGGBB`). Filament IDs correlate with `ams_mapping` / `filament_extruders` / `external_spool_trays` positions.
  - `ams_mapping` (`list[str]`) — **NOT tray IDs.** A placeholder in the SHAPE of `BambuPrinter.print_3mf_file`'s `ams_mapping` parameter: index `id - 1` holds `str(id)` for every filament in `filament`, `"-1"` fills the gaps. The 3mf carries no tray ids — its `filament_maps` value (kept separately as `filament_extruders`) is the slicer's per-filament *extruder* choice, not an AMS slot — so a real tray-id mapping must be resolved against the spools currently loaded on the printer before being passed to `print_3mf_file`.
  - `filament_extruders` (`list[int]`) — the slicer's 1-based logical extruder per filament, at index `id - 1`, from `filament_maps` in `slice_info.config`. Empty when absent.
  - `physical_extruder_map` (`list[int]`) — physical extruder per logical extruder, from the plate gcode's config block: `0` main, `1` deputy. Empty when absent. On H2D it is `[1, 0]`, so logical extruder 1 is the LEFT extruder.
  - `external_spool_trays` (`list[int]`) — the external spool holder feeding each filament, at index `id - 1`: `255` main (right on H2D), `254` deputy (left on H2D), `-1` unused/unmapped. Derived on every read; never written to the metadata cache. A single-nozzle printer gets `255` for every used filament (do not join it to `BambuSpool.slot_id`, which is `254` there); a two-nozzle printer resolves it via `resolve_external_spool_trays()`, and gets `[]` when the plate lacks the extruder data.
  - `slicer_settings` (`dict`) — `enable_support`, `support_type`, `brim_type`, `brim_width`, `raft_layers`, `sparse_infill_density`, `wall_loops`, `layer_height`, `initial_layer_height`, from `Metadata/project_settings.config`. Every key is always present: each falls back to a hard-coded default (`enable_support`/`raft_layers`/`brim_width`: `"0"`, `support_type`: `"normal"`, `brim_type`: `"no_brim"`, `sparse_infill_density`: `"15%"`, `wall_loops`: `"2"`, `layer_height`/`initial_layer_height`: `"0.2"`) when that file is absent from the 3mf or lacks that key.
- **AMS Mapping Correlation** (`ams_mapping` is a filament-id placeholder, not a tray id — see above):

  | Filament ID | Array Index | Placeholder Value | Note |
  |-------------|-------------|--------------------|------|
  | 1 | `ams_mapping[0]` | `"1"` | Used |
  | 2 | `ams_mapping[1]` | `"-1"` | Gap / unused filament id |
  | 3 | `ams_mapping[2]` | `"3"` | Used |

#### plates
- **Type**: `list[int]`
- **Default**: `[]`
- **Purpose**: The set of plate numbers discovered in the 3MF package
- **Valid Values**: Positive plate indices (typically `1..N`); not assumed to be contiguous or to start at 1
- **Usage**: Drives UI plate selection and validation for multi-plate projects; `get_all_project_info()` iterates it to fetch every plate in one call
- **Reference**: Parsed from the `Metadata/plate_*.json` entries present in the 3mf zip

#### partial
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: True when the project was read from the job the printer is running, over its `:6000` file tunnel, because the `.3mf` itself is out of reach: Studio's "Print Plate" on an H2 series or P2S keeps the file in the internal eMMC cache, which FTPS cannot read
- **When set**: `id` is `mem:/16`, not an SD card path, and `metadata` holds only `thumbnail`, `filament` and `filament_extruders`. It has no `map` (so no `bbox_objects`), `topimg`, `ams_mapping`, `physical_extruder_map`, `external_spool_trays` or `slicer_settings`. BPA keeps its skip-objects button off because `topimg` is absent
- **Reference**: Built by [`job_project_info()`](reference/bpm/bambuproject.md#bpm.bambuproject.job_project_info)

---

## ActiveJobInfo

Details of the currently active job running on the printer, including progress, stage, and project information.

**Source**: `src/bpm/bambuproject.py`
**Telemetry Root**: Computed from multiple telemetry sources

### Project Reference

#### project_info
- **Type**: `ProjectInfo | None`
- **Default**: `ProjectInfo()` (empty instance)
- **Purpose**: The 3MF details for the active job
- **Reference**: See [ProjectInfo](#projectinfo) section
- **Update**: Populated via [`get_project_info()`](reference/bpm/bambuproject.md#bpm.bambuproject.get_project_info) method. When the FTPS lookups find nothing on an H2 series, P2S, X2D or H3C and the layer count is known, a background thread reads the running job's project over the file tunnel with [`job_project_info()`](reference/bpm/bambuproject.md#bpm.bambuproject.job_project_info) and sets a `partial` `ProjectInfo`. It is accepted only when its plate and layer count match the job, since the printer can still hold the previous job's project while a new one prepares. A miss is retried once, when the job reaches `RUNNING`. The result is not persisted in the job record. An A1 or P1 never opens the tunnel, because their port 6000 is the camera
- **Note**: A new job that arrives with no `project_file` frame (a touchscreen start) empties `project_info` and resets `project_info_fetch_attempted` and `plate_num_assumed` as it enters `PREPARE` or `RUNNING`, so the job before's project never carries over. When `gcode_state` transitions to `PREPARE` or `RUNNING` with `project_info` empty (typically after a process restart), BPM first tries the persisted job record, then a fallback FTP lookup that searches the SD card 3MF file list by `subtask_name` and calls `get_project_info()`. Guarded by `project_info_fetch_attempted` to prevent repeated FTP calls on every MQTT push_status message.
- **Persisted job record** (GH #59): a job started at the printer's screen reports an empty `subtask_name`, so the name lookup cannot find it. Every successful `project_file` frame therefore clears the previous record and the previous job's `project_info` (and resets `project_info_fetch_attempted`, so the new job gets its own name lookup), and, when bpm can read the file, writes a new one to `<bpm_cache_path>/<serial>/job/active.json` (path, md5, plate, `plate_num_assumed`). The name lookup and the metadata cache fallback write the same record for the file they find. An unreadable path, such as the internal eMMC URL `file:///userdata/…` a touchscreen reprint sends, writes no record. A recovery whose fetch fails still falls through to the name lookup. That lookup searches the SD/USB tree by file name: first the file name of the `project_file` `url` (a touchscreen history start sends `file:///userdata/model/history/<file>` and the project title as `subtask_name`, while the same `<file>` often sits on the card), then `subtask_name` itself when it already ends in `.3mf` (an A1 touchscreen start sends no `project_file` and names the file, extension included, as `subtask_name`), then `<subtask_name>.gcode.3mf` and `<subtask_name>.3mf`. The fixed staging name `project_file.gcode.3mf` is never looked up. Once the job is `RUNNING` with a task id and a layer count, the record is sealed with a fingerprint of `task_id`, `gcode_file`, `subtask_name` and `total_layer_num`. After a restart it is used only when that fingerprint matches live telemetry. An unsealed record or any mismatch deletes it and leaves `project_info` empty. The record outlives the job: it is kept through `FINISH` and `FAILED`, so a process that starts while the printer shows an ended job restores that job's `project_info` from it, with no FTPS. It stops trying once a `project_file` frame announces the next job, which the printer can send while still reporting `FINISH`, so the new job keeps its own name lookup. For an ended job the match leaves out `gcode_file`, which the A1 reports empty once a job ends. The record is deleted when the printer reports `IDLE`, including as the first status after a start. Known limit: the A1 reports `task_id` `"0"` for every job, so there the other three fields carry the match.

#### project_info_fetch_attempted
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: Guards the fallback `project_info` fetch so FTP is only attempted once per job, preventing repeated FTP calls on every MQTT push_status message while `project_info.id` is empty

#### plate_num_assumed
- **Type**: `bool`
- **Default**: `False`
- **Purpose**: True when the printer named no plate for this job and its `.3mf` has more than one, so `project_info` shows the file's first plate, which may not be the one printing

#### project_file_command
- **Type**: `dict`
- **Default**: `{}` (empty dict)
- **Purpose**: The project_file command that triggered this job (if one did)
- **Content**: MQTT command payload used to start the print
- **Reference**: Original MQTT `project_file` command structure

### Stage Information

#### stage_id
- **Type**: `int`
- **Default**: `0`
- **Telemetry**: `print.stg_cur`
- **Purpose**: Current Stage numeric ID
- **Valid Values**: Raw firmware stage code, named by the `stage_map` dict inside [`parseStage()`](reference/bpm/bambutools.md#bpm.bambutools.parseStage) — **not** a formal enum (no `Stage` class exists in bpm). `0` and `-1` both map to `""` (no stage name); `100` is `"Printing"`. See `parseStage()` for the full 60+ entry map (e.g. `1`="Auto bed leveling", `24`="Filament loading", `255`="Completed")
- **Reference**: BambuStudio print-stage codes, decoded by `parseStage()`

#### stage_name
- **Type**: `str`
- **Default**: `""`
- **Telemetry**: Computed from `stage_id` via `parseStage()`
- **Purpose**: Current Stage human-readable name
- **Examples**: `"Printing"` (stage `100`), `"Auto bed leveling"` (stage `1`), `"Heatbed preheating"` (stage `2`)
- **Reference**: BambuStudio stage naming, `parseStage()`

### Progress Tracking

#### current_layer
- **Type**: `int`
- **Default**: `0`
- **Telemetry**: `print.layer_num`
- **Valid Range**: `0` to `total_layers`
- **Purpose**: Current layer index during print
- **Reference**: BambuStudio progress tracking

#### total_layers
- **Type**: `int`
- **Default**: `0`
- **Telemetry**: `print.total_layer_num`
- **Purpose**: The total number of layers for this job
- **Reference**: Sliced G-code layer count

#### print_percentage
- **Type**: `int`
- **Default**: `0`
- **Telemetry**: `print.mc_percent`
- **Valid Range**: `0-100`
- **Unit**: %
- **Purpose**: Overall print completion percentage
- **Reference**: BambuStudio progress calculation

### Time Tracking

#### elapsed_minutes
- **Type**: `int`
- **Default**: `0`
- **Telemetry**: Computed from `mc_remaining_time` + `wall_start_time`
- **Unit**: minutes
- **Purpose**: The elapsed time in minutes for this (or the last) job
- **Reference**: Calculated as `max(0, time.time() - wall_start_time) / 60`. `wall_start_time` is
  persisted to `{bpm_cache_path}/<serial>/elapsed/<job_key>.json` (default `~/.bpm/<serial>/elapsed/<job_key>.json`)
  so elapsed survives process restarts. The `max(0, …)` guard prevents negative values if the
  system clock steps backward (e.g. NTP correction).

#### remaining_minutes
- **Type**: `int`
- **Default**: `0`
- **Telemetry**: `print.mc_remaining_time`
- **Unit**: minutes
- **Purpose**: Time remaining in minutes for the current job
- **Reference**: BambuStudio time estimation

#### wall_start_time
- **Type**: `float`
- **Default**: `-1.0` (unset)
- **Purpose**: Wall-clock timestamp (`time.time()`) of when this job started
- **Reset**: to `-1.0`, with the persisted file deleted, when the job reaches `FINISH` or `FAILED`
- **Reference**: Set on PREPARE/RUNNING state transition; loaded from
  `{bpm_cache_path}/<serial>/elapsed/<job_key>.json` (default `~/.bpm/<serial>/elapsed/<job_key>.json`) on restart so
  the anchor survives process restarts. Use `max(0, time.time() - wall_start_time)` when computing
  elapsed — guards against NTP clock steps backward.
- **Replaces**: `monotonic_start_time` (removed — `time.monotonic()` is process-relative and resets
  on every restart, making elapsed incorrect after any process restart)

### Job Details

#### subtask_name
- **Type**: `str`
- **Default**: `""`
- **Telemetry**: `print.subtask_name`
- **Purpose**: The subtask name for this job
- **Reference**: BambuStudio job naming

#### gcode_file
- **Type**: `str`
- **Default**: `""`
- **Telemetry**: `print.gcode_file`
- **Purpose**: The underlying G-code filename from this job feeding the printer
- **Format**: Path to plate-specific G-code extracted from 3MF
- **Example**: `"/cache/my_model_plate_1.gcode"`
- **Reference**: BambuStudio G-code extraction

#### print_type
- **Type**: `str`
- **Default**: `""`
- **Telemetry**: `print.print_type`
- **Valid Values**: `"local"`, `"cloud"` (should always be `"local"` for BPM)
- **Purpose**: Indicates whether this is a cloud or local job
- **Reference**: BambuStudio print source type

#### plate_num
- **Type**: `int`
- **Default**: `-1`
- **Telemetry**: Parsed from a `plate_(\d{1,2})` match on the `project_file` command's `param` (defaults to `1` when the command carries no plate number), or set from the persisted job record or the file-tunnel read
- **Valid Range**: `1-N` or `-1` (unknown)
- **Purpose**: The plate number this job is targeting
- **Reference**: `BambuPrinter._on_message` `project_file` command handling

#### plate_type
- **Type**: `PlateType` (Enum)
- **Default**: `PlateType.NONE`
- **Telemetry**: `print.bed_type`
- **Valid Values**: See `PlateType` enum (Cool Plate, Engineering Plate, etc.)
- **Purpose**: The plate type associated with the job
- **Reference**: BambuStudio plate type enumeration

---

## Enumerations Reference

### ActiveTool
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| -1 | SINGLE_EXTRUDER | Standard single toolhead (X1/P1/A1) |
| 0 | RIGHT_EXTRUDER | Primary toolhead in H2D systems |
| 1 | LEFT_EXTRUDER | Secondary toolhead in H2D systems |
| 15 | NOT_ACTIVE | Transitional state |

### AirConditioningMode
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| -1 | NOT_SUPPORTED | No AC system |
| 0 | COOL_MODE | Cooling/vent mode, top vent may open |
| 1 | HEAT_MODE | Heating mode, recirculation active |

### AMSModel
**Source**: `src/bpm/bambutools.py`

| Value | Name | Serial Prefix | Description |
|-------|------|--------------|-------------|
| 0 | UNKNOWN | N/A | Unknown model |
| 1 | AMS_1 | 006 | First generation AMS |
| 2 | AMS_LITE | 03C | Lite variant |
| 3 | AMS_2_PRO | 19C | Second gen Pro (N3F) |
| 4 | AMS_HT | 19F | High-Temp variant (N3S) |

### AMSControlCommand
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| 0 | PAUSE | Pause AMS action |
| 1 | RESUME | Resume AMS action |
| 2 | RESET | Reset AMS subsystem state |
| 3 | DONE | Filament extruded, the load may continue (Studio's "Filament Extruded, Continue") |
| 4 | ABORT | Cancel the running load or unload (Studio's "Abort" and the load view's "Stop") |

### FilamentStep / FilamentStepType
**Source**: `src/bpm/bambutools.py`

`FilamentStep`: 0 IDLE, 1 HEAT_NOZZLE, 2 CUT_FILAMENT, 3 PULL_CURR_FILAMENT, 4 PUSH_NEW_FILAMENT, 5 PURGE_OLD_FILAMENT, 6 CONFIRM_EXTRUDED, 7 CHECK_POSITION. Labels in `FILAMENT_STEP_TEXT`. `FilamentStepType`: 0 LOAD, 1 UNLOAD, 2 VT_LOAD. See [filament_step](#filament_step).

### HMSAction
**Source**: `src/bpm/bambutools.py`

Bambu Studio's dialog button ids (`DeviceErrorDialog.hpp` `ActionButton`), with Studio's text in `HMS_ACTION_LABEL` and what bpm sends in `HMS_ACTION_COMMAND`. See [hms_errors](#hms_errors).

### AMSSeries
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| 0 | UNKNOWN | Unknown AMS generation |
| 1 | GEN_1 | Gen 1 AMS family |
| 2 | GEN_2 | Gen 2 AMS family |

### AMSUserSetting
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| 0 | CALIBRATE_REMAIN_FLAG | Toggle filament remaining calibration |
| 1 | STARTUP_READ_OPTION | Toggle startup tray read behavior |
| 2 | TRAY_READ_OPTION | Toggle tray insert read behavior |

### AMSHeatingState
**Source**: `src/bpm/bambutools.py`
**Reference**: BambuStudio `DryStatus` enum

| Value | Name | Description |
|-------|------|-------------|
| 0 | OFF | No drying active |
| 1 | CHECKING | Checking drying status |
| 2 | DRYING | Active drying phase |
| 3 | COOLING | Cooling after drying |
| 4 | STOPPING | Stopping drying process |
| 5 | ERROR | Error state |
| 6 | CANNOT_STOP_HEAT_OOC | Heat control out of control |
| 7 | PRODUCT_TEST | Product testing mode |
| other | UNKNOWN_<code> | Unrecognized code, kept with its raw value |

### AMSDryerSubStatus
**Source**: `src/bpm/bambutools.py`
**Reference**: BambuStudio `DrySubStatus` enum

| Value | Name | Description |
|-------|------|-------------|
| 0 | OFF | No active drying phase |
| 1 | HEATING | Heating phase of drying |
| 2 | DEHUMIDIFY | Dehumidification phase |
| other | UNKNOWN_<code> | Unrecognized code, kept with its raw value |

### AMSDryerFanStatus
**Source**: `src/bpm/bambutools.py`
**Reference**: BambuStudio `DryFanStatus` enum

| Value | Name | Description |
|-------|------|-------------|
| 0 | OFF | Fan is off |
| 1 | ON | Fan is running |
| other | UNKNOWN_<code> | Unrecognized code, kept with its raw value |

### ExtruderInfoState
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| 0 | NO_NOZZLE | No nozzle detected |
| 1 | EMPTY | Nozzle present, no filament |
| 2 | BUFFER_LOADED | Filament in buffer |
| 3 | LOADED | Filament fully loaded |
| 4 | NOT_AVAILABLE | Single-extruder printer placeholder — no `extruder.info[]` block exists to parse |

### ExtruderStatus
**Source**: `src/bpm/bambutools.py`
**Reference**: BambuStudio `BBL_EXTRUDER_STATE` enum

| Value | Name | Description |
|-------|------|-------------|
| 0 | IDLE | Not active |
| 1 | HEATING | Heating in progress |
| 2 | ACTIVE | Actively extruding |
| 3 | SUCCESS | Operation completed |
| 4 | NOT_AVAILABLE | Single-extruder printer placeholder — no `extruder.info[]` block exists to parse |

### NozzleDiameter
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| 0.0 | UNKNOWN | Unknown or unsupported nozzle diameter |
| 0.2 | POINT_TWO_MM | 0.2mm nozzle |
| 0.4 | POINT_FOUR_MM | 0.4mm nozzle |
| 0.6 | POINT_SIX_MM | 0.6mm nozzle |
| 0.8 | POINT_EIGHT_MM | 0.8mm nozzle |

### NozzleType
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| 0 | UNKNOWN | Unknown nozzle type |
| 1 | STAINLESS_STEEL | Stainless steel nozzle |
| 2 | HARDENED_STEEL | Hardened steel nozzle |
| 3 | TUNGSTEN_CARBIDE | Tungsten carbide nozzle |
| 4 | BRASS | Brass nozzle |
| 5 | E3D | E3D nozzle |

### NozzleFlowType
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| `?` | UNKNOWN | Unrecognized flow family |
| `S` | STANDARD | Standard flow |
| `H` | HIGH_FLOW | High flow |
| `U` | TPU_HIGH_FLOW | TPU high flow |

Encoded as the second character of a nozzle identifier such as `HS00-0.4`. See [NozzleCharacteristics](#nozzlecharacteristics).

### NozzleMaterialCode
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| `??` | UNKNOWN | Unrecognized material code |
| `00` | STAINLESS_STEEL | Stainless steel |
| `01` | HARDENED_STEEL | Hardened steel |
| `05` | TUNGSTEN_CARBIDE | Tungsten carbide |

Encoded as characters 3-4 of a nozzle identifier such as `HS00-0.4`. `BRASS` and `E3D` have no encoded-identifier code. See [NozzleCharacteristics](#nozzlecharacteristics).

### ExtensionToolType
**Source**: `src/bpm/bambutools.py`
**Reference**: BambuStudio `DevExtensionTool` (`TOOL_TYPE_*`)

| Value | Name | Description |
|-------|------|-------------|
| `""` | NONE | No extension tool attached (or the attached tool is unpowered) |
| `CP00` | CUTTING_MODULE | Blade cutting module |
| `LB00` | LASER_MODULE | Laser module |
| `F000` | ENHANCED_COOLING_FAN | Toolhead Enhanced Cooling Fan |
| `?` | UNKNOWN | Unrecognized type code (future extension tool) |

See [ExtensionToolState](#extensiontoolstate).

### ExtensionToolMountState
**Source**: `src/bpm/bambutools.py`
**Reference**: BambuStudio `DevExtensionTool` `MountState`

| Value | Name | Description |
|-------|------|-------------|
| -1 | UNKNOWN | No telemetry received yet, or unrecognized value |
| 0 | NOT_MOUNTED | No extension tool mounted |
| 1 | MOUNTED | Extension tool mounted and communicating |
| 2 | NO_MODULE | Mount detected but no module present |
| 3 | NO_CABLE | Module mounted but its cable is not connected |

See [ExtensionToolState](#extensiontoolstate).

### AMSDryerRefusal
**Source**: `src/bpm/bambutools.py`
**Reference**: BambuStudio `DevAms::CannotDryReason`

| Value | Name | Description |
|-------|------|-------------|
| 0 | TASK_OCCUPIED | Task occupied |
| 1 | INSUFFICIENT_POWER | Insufficient power |
| 2 | AMS_BUSY | Calibrating, reading RFID, loading or unloading |
| 3 | FILAMENT_AT_OUTLET | Filament fed past the AMS outlet |
| 4 | INITIATING_DRYING | Initiating AMS drying |
| 5 | NOT_SUPPORTED_IN_2D_MODE | Not supported in 2D mode |
| 6 | DRYING_IN_PROGRESS | A dry is already running |
| 7 | UPGRADING | Firmware update in progress |
| 8 | INSUFFICIENT_POWER_PLUG_IN | Insufficient power; plug in required |
| 10 | FILAMENT_AT_OUTLET_MANUAL_UNLOAD | Filament in AMS outlet; manual unload required |

See [refusals](#refusals) (`AMSDryerState`).

### DetectorSensitivity
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| `low` | LOW | Low sensitivity |
| `medium` | MEDIUM | Medium sensitivity |
| `high` | HIGH | High sensitivity |

Sent directly in the `halt_print_sensitivity` MQTT field for the spaghetti, purge-chute pile-up, nozzle-clumping, and air-printing X-Cam detectors.

### SpeedLevel
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| 1 | QUIET | Quiet speed profile |
| 2 | STANDARD | Standard speed profile |
| 3 | SPORT | Sport speed profile |
| 4 | LUDICROUS | Ludicrous speed profile |

Maps human-readable names to the firmware integer codes sent in the `print_speed` MQTT command's `param` field, and reported back in `spd_lvl`. Used by `BambuPrinter.speed_level` (getter/setter).

### PlateType
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| 0 | AUTO | Use slicer/printer default selection |
| 1 | COOL_PLATE | Cool plate |
| 2 | ENG_PLATE | Engineering plate |
| 3 | HOT_PLATE | Hot plate |
| 4 | TEXTURED_PLATE | Textured plate |
| 999 | NONE | No plate selected |

### PrinterModel
**Source**: `src/bpm/bambutools.py`

`PrinterModel` is a plain `Enum` with **string** values (not sequential integers):

| Value | Name | Serial Prefix | Description |
|-------|------|----------------|-------------|
| `"unknown"` | UNKNOWN | (none matched) | Unknown printer model |
| `"x1c"` | X1C | `00M` | X1 Carbon |
| `"x1"` | X1 | `00W` | X1 |
| `"x1e"` | X1E | `03W` | X1E |
| `"p1p"` | P1P | `01S` | P1P |
| `"p1s"` | P1S | `01P` | P1S |
| `"a1_mini"` | A1_MINI | `030` | A1 Mini |
| `"a1"` | A1 | `039` | A1 |
| `"p2s"` | P2S | `22E` | P2S |
| `"h2s"` | H2S | `093` | H2S |
| `"h2d"` | H2D | `094` | H2D |
| `"h2d_pro"` | H2D_PRO | `239` | H2D Pro |
| `"h2c"` | H2C | `31B` | H2C |
| `"x2d"` | X2D | `20P` | X2D |
| `"h3c"` | H3C | `32X` | H3C |
| `"a2l"` | A2L | `26A` | A2L |

Serial prefix mapping via [`getPrinterModelBySerial()`](reference/bpm/bambutools.md#bpm.bambutools.getPrinterModelBySerial). The prefixes are each printer's `sn_prefix` in Bambu Studio's `resources/printers/*.json`. H2D Pro, H2C, X2D, H3C and A2L are recognised from that file and are not tested on hardware.

### PrinterSeries
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| 0 | UNKNOWN | Unknown printer family |
| 1 | X1 | X1 family |
| 2 | P1 | P1 family |
| 3 | A1 | A1 family |
| 4 | P2 | P2 family |
| 5 | H2 | H2 family (H2S, H2D, H2D Pro, H2C) |
| 6 | X2 | X2 family (X2D) |
| 7 | H3 | H3 family (H3C) |
| 8 | A2 | A2 family (A2L) |

A model's series is the first two characters of its `PrinterModel` name. Three behaviours depend on it:

| Behaviour | Series | Basis |
|-----------|--------|-------|
| `print_3mf_file` sends a `file:///sdcard` url (others get `ftp://`) | A1, A2, P1 | Bambu Studio `ftp_folder` is `sdcard/` on A1, A1 mini, A2L, P1P, P1S |
| `print_3mf_file` sends `bed_leveling`, `flow_cali`, `layer_inspect`, `vibration_cali` as `0`/`1` | H2, X2 | The H2-family rule in [`print_3mf_file`](reference/bpm/bambuprinter.md#bpm.bambuprinter.BambuPrinter.print_3mf_file), which names the X2D |
| `print_3mf_file` sends `auto_bed_leveling` and `extrude_cali_flag` (off, on, auto) | A2L, P2S, H2S, H2D, H2D Pro, H2C, X2D, H3C | Bambu Studio `support_bed_leveling` 2 and `support_auto_flow_calibration`; an H2D command Studio sent carries both as `2` |
| `print_3mf_file` sends `nozzle_offset_cali` (off, on, auto) | H2D, H2D Pro, H2C, X2D, H3C | Bambu Studio `support_nozzle_offset_calibration`; the same H2D command carries `2` |
| A job's project is read over the `:6000` file tunnel when FTPS cannot find it | H2, P2, X2, H3 | Bambu Studio `print.ipcam.file.local` is `local` on these; measured on an H2D |

### CalibrationMode
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| 0 | OFF | Skip the calibration. `False` compares equal to it. |
| 1 | ON | Always run it in full. `True` compares equal to it. |
| 2 | AUTO | Run a quick check first, and skip the calibration when it is not needed. |

`print_3mf_file` takes one for `bedlevel`, `flow` and `nozzle_offset`. `parse_calibration_mode` reads it from a boolean, a number or text.

### PrintOption
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| 0 | AUTO_RECOVERY | Resume print automatically after power loss or hardware fault. |
| 1 | FILAMENT_TANGLE_DETECT | Pause if AMS sensors detect a filament tangle. AMS-only; no effect on external spool prints. Support is reported by `has_filament_tangle_detect_support`; `set_print_option` does not check it. |
| 2 | SOUND_ENABLE | Enable audible beep notifications for print events. Support is reported by `has_sound_enable_support`; `set_print_option` does not check it. |
| 3 | AUTO_SWITCH_FILAMENT | Auto-switch to another AMS slot when the active spool runs out, if a slot with the same filament type AND color is available. AMS-hosted spools only. |
| 4 | NOZZLE_BLOB_DETECT | Legacy firmware-level (home_flag) nozzle blob detection. On supported printers, prefer `set_nozzleclumping_detector()` (xcam AI) which adds sensitivity control. Support is reported by `has_nozzle_blob_detect_support`; `set_print_option` does not check it. |
| 5 | AIR_PRINT_DETECT | Legacy firmware-level (home_flag) air-printing detection. On supported printers, prefer `set_airprinting_detector()` (xcam AI) which adds sensitivity control. Support is reported by `has_air_print_detect_support`; `set_print_option` does not check it. |

### ServiceState
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| 0 | NO_STATE | Uninitialized |
| 1 | CONNECTED | Connected to MQTT broker |
| 2 | DISCONNECTED | Disconnected from broker |
| 3 | PAUSED | Session paused |
| 4 | QUIT | Session terminated |

### TrayState
**Source**: `src/bpm/bambutools.py`

| Value | Name | Description |
|-------|------|-------------|
| 0 | UNLOADED | Tray unloaded |
| 1 | LOADED | Tray loaded |
| 2 | LOADING | Loading in progress |
| 3 | UNLOADING | Unloading in progress |

---

## Parsing Functions Reference

### Temperature Unpacking

#### unpackTemperature(raw_temp: int) -> tuple[float, float]
**Source**: `src/bpm/bambutools.py`

- **Input**: 32-bit packed temperature integer
- **Output**: `(current_temp, target_temp)` tuple
- **Algorithm**:
  - Current = low 16 bits (`raw_temp & 0xFFFF`)
  - Target = high 16 bits (`(raw_temp >> 16) & 0xFFFF`)
- **Reference**: BambuStudio temperature encoding

### AMS Info Parsing

#### parseAMSInfo(info_hex: str) -> dict
**Source**: `src/bpm/bambutools.py`
**Reference**: BambuStudio `DevFilaSystem::ParseAmsInfo()`

Extracts 6 bit fields from 32-bit AMS info value:

| Bits | Field | Type | Description |
|------|-------|------|-------------|
| 0-3 | ams_type | AMSModel | Hardware model |
| 4-7 | heater_state | AMSHeatingState | Drying state |
| 8-11 | extruder_id | int | H2D toolhead assignment |
| 18-19 | dry_fan1_status | AMSDryerFanStatus | Fan 1 state |
| 20-21 | dry_fan2_status | AMSDryerFanStatus | Fan 2 state |
| 22-25 | dry_sub_status | AMSDryerSubStatus | Drying phase |

### Extruder Parsing

#### parseExtruderInfo(info_int: int) -> ExtruderInfoState
**Source**: `src/bpm/bambutools.py`

- **Bit 3**: Nozzle present flag
- **Bit 2**: Buffer loaded flag
- **Bit 1**: Filament loaded flag
- **Reference**: BambuStudio extruder sensor logic

#### parseExtruderStatus(stat_int: int) -> ExtruderStatus
**Source**: `src/bpm/bambutools.py`

- **Bits 8-9**: Working state (`0x02`/`0x03` = ACTIVE)
- **Bit 0**: Heating flag
- **Reference**: BambuStudio `BBL_EXTRUDER_STATE`

### Fan Speed Scaling

#### scaleFanSpeed(raw_val: Any) -> int
**Source**: `src/bpm/bambutools.py`

- **Input**: 0-15 proprietary fan speed
- **Output**: 0-100 percentage
- **Formula**: `round((val / 15.0) * 100)`
- **Reference**: BambuStudio fan speed mapping

### Error Decoding

#### decodeError(error: int) -> dict
**Source**: `src/bpm/bambutools.py`

Decodes 32-bit HMS error into structured dictionary:

- **Bits 24-31**: Module ID
- **Bits 16-23**: Severity mask
- **Bits 0-15**: Error code
- **Output**: `{code, msg, module, severity, is_critical, type, url}`
- **Reference**: BambuStudio HMS error database

#### decodeHMS(hms_list: list) -> list[dict]
**Source**: `src/bpm/bambutools.py`

Processes HMS error list from telemetry:

- **Input**: `[{attr: int, code: int}, ...]`
- **Output**: List of decoded error dictionaries
- **Reference**: BambuStudio HMS processing

### Additional Utility / Parsing Functions

The following helpers are part of the mapped data pipeline and support class-level
state population or metadata derivation.

| Function | Source Module | Purpose |
|----------|---------------|---------|
| [`getAMSHeatingState(ams_info: int)`](reference/bpm/bambutools.md#bpm.bambutools.getAMSHeatingState) | `bambutools.py` | Decode AMS heater state from bit field |
| [`getAMSModelBySerial(serial: str)`](reference/bpm/bambutools.md#bpm.bambutools.getAMSModelBySerial) | `bambutools.py` | Infer AMS model from serial prefix |
| [`getAMSSeriesByModel(model: AMSModel)`](reference/bpm/bambutools.md#bpm.bambutools.getAMSSeriesByModel) | `bambutools.py` | Convert AMS model to AMS generation |
| [`getPrinterModelBySerial(serial: str)`](reference/bpm/bambutools.md#bpm.bambutools.getPrinterModelBySerial) | `bambutools.py` | Infer printer model from serial prefix |
| [`getPrinterSeriesByModel(model: PrinterModel)`](reference/bpm/bambutools.md#bpm.bambutools.getPrinterSeriesByModel) | `bambutools.py` | Convert model to printer family |
| [`parseAMSStatus(status_int: int)`](reference/bpm/bambutools.md#bpm.bambutools.parseAMSStatus) | `bambutools.py` | Convert AMS status integer to readable state |
| [`parseExtruderTrayState(extruder: int, hotend, slot)`](reference/bpm/bambutools.md#bpm.bambutools.parseExtruderTrayState) | `bambutools.py` | Convert extruder tray bits to tray ID |
| [`parseFilamentStep(ams_status, target_tray_id, filament_at_extruder, previous)`](reference/bpm/bambutools.md#bpm.bambutools.parseFilamentStep) | `bambutools.py` | Name the running filament load/unload step, as Bambu Studio's `StatusPanel` does. See [filament_step](#filament_step) |
| [`dryerRefusalMessage(reasons: list[int])`](reference/bpm/bambutools.md#bpm.bambutools.dryerRefusalMessage) | `bambutools.py` | Build BambuStudio's dry-refusal explanation text. See [refusal_message](#refusal_message) |
| [`hmsActions(serial_number, print_error)`](reference/bpm/bambutools.md#bpm.bambutools.hmsActions) | `bambutools.py` | The dialog buttons Bambu Studio shows for a `print_error`. See [hms_errors](#hms_errors) |
| [`parse_nozzle_identifier(nozzle_id: str)`](reference/bpm/bambutools.md#bpm.bambutools.parse_nozzle_identifier) | `bambutools.py` | Parse an encoded nozzle id (e.g. `HS00-0.4`) into flow/material/diameter |
| [`build_nozzle_identifier(flow_type, nozzle_type, diameter)`](reference/bpm/bambutools.md#bpm.bambutools.build_nozzle_identifier) | `bambutools.py` | Build a canonical encoded nozzle id |
| [`parse_nozzle_type(value: str \| None)`](reference/bpm/bambutools.md#bpm.bambutools.parse_nozzle_type) | `bambutools.py` | Resolve a `NozzleType` from telemetry strings or encoded ids |
| [`nozzle_type_to_telemetry(value: NozzleType)`](reference/bpm/bambutools.md#bpm.bambutools.nozzle_type_to_telemetry) | `bambutools.py` | Convert a canonical `NozzleType` back to its telemetry string |
| [`resolve_external_spool_trays(filament_extruders, physical_extruder_map, used_filament_ids)`](reference/bpm/bambutools.md#bpm.bambutools.resolve_external_spool_trays) | `bambutools.py` | Name the external spool holder feeding each filament of a dual-nozzle plate |
| [`parseRFIDStatus(status)`](reference/bpm/bambutools.md#bpm.bambutools.parseRFIDStatus) | `bambutools.py` | Convert RFID state code to readable status |
| [`parseStage(stage_int: int)`](reference/bpm/bambutools.md#bpm.bambutools.parseStage) | `bambutools.py` | Convert print stage ID to stage name |
| [`sortFileTreeAlphabetically(source)`](reference/bpm/bambutools.md#bpm.bambutools.sortFileTreeAlphabetically) | `bambutools.py` | Stable sort for SD-card tree output |
| [`get_file_md5(file_path: str \| Path)`](reference/bpm/bambutools.md#bpm.bambutools.get_file_md5) | `bambutools.py` | Compute file checksum for cache integrity |
| [`jsonSerializer(obj)`](reference/bpm/bambutools.md#bpm.bambutools.jsonSerializer) | `bambutools.py` | Module-level `json.dumps(default=...)` serializer for dataclasses / non-JSON-native objects |
| [`get_3mf_entry_by_name(node, target_name)`](reference/bpm/bambuproject.md#bpm.bambuproject) | `bambuproject.py` | Locate 3MF tree node by filename |
| [`get_3mf_entry_by_id(node, target_id)`](reference/bpm/bambuproject.md#bpm.bambuproject) | `bambuproject.py` | Locate 3MF tree node by identifier |
| [`get_project_info(...)`](reference/bpm/bambuproject.md#bpm.bambuproject.get_project_info) | `bambuproject.py` | Build [`ProjectInfo`](reference/bpm/bambuproject.md#bpm.bambuproject.ProjectInfo) from printer or local 3MF source |
| [`get_all_project_info(...)`](reference/bpm/bambuproject.md#bpm.bambuproject.get_all_project_info) | `bambuproject.py` | Build one `ProjectInfo` per plate in a 3MF in a single call |
| [`job_project_info(...)`](reference/bpm/bambuproject.md#bpm.bambuproject.job_project_info) | `bambuproject.py` | Build a partial `ProjectInfo` for the running job over the `:6000` file tunnel, for a job whose `.3mf` FTPS cannot read |
| `FileTunnel` (`project_member(member)`) | `filetunnel.py` | Read-only `:6000` client: login, setup and one `FILE_DOWNLOAD` of `mem:/16`; raises `FileTunnelError` on a refusal, bad checksum or timeout |
| [`BambuState.fromJson(data, printer)`](reference/bpm/bambustate.md#bpm.bambustate.BambuState.fromJson) | `bambustate.py` | Primary state parser mapping MQTT payloads to dataclasses |

### Disk-Persistence Framework (`bambutools.py`)

General-purpose helpers for persisting any JSON-serializable runtime value across
process restarts. All BPM on-disk state should use these functions.

| Function | Purpose |
|----------|---------|
| `printer_cache_dir(bpm_cache_path, serial_number) → Path` | One printer's own cache folder, `bpm_cache_path/<serial>`; `bpm_cache_path` itself when no serial is set. |
| `make_cache_key(raw, max_len=80) → str \| None` | Sanitize any raw string (subtask name, gcode path, etc.) into a filesystem-safe filename stem. Returns `None` for empty input. |
| `cache_write(cache_dir, key, value)` | Persist a JSON-serializable value to `cache_dir/<key>.json`. Creates the directory if needed. Never raises; logs a warning on error. |
| `cache_read(cache_dir, key, default=None)` | Load a persisted value from `cache_dir/<key>.json`. Returns `default` on any error or cache miss. |
| `cache_delete(cache_dir, key)` | Remove `cache_dir/<key>.json`. Silent on a missing file; other errors are logged at debug and not raised. |

**Usage pattern:**
```python
cache_dir = printer_cache_dir(self.config.bpm_cache_path, self.config.serial_number) / "<subdir>"
key       = make_cache_key(raw_identifier)        # returns None if empty
cache_write(cache_dir, key, {"field": value})
data      = cache_read(cache_dir, key)             # None = miss
cache_delete(cache_dir, key)
```

The cache directory is created lazily on first `cache_write`. Do not pre-create
subdirs in `BambuConfig.set_new_bpm_cache_path()` — that method creates the root only.

---

## Class & Method Coverage Index

This index verifies current class/method/property coverage for the `src/bpm`
surface area and links each area to its documentation section.

### Class Coverage

| Class | Coverage |
| ----- | -------- |
| [`BambuConfig`](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) | Documented in [BambuConfig](#bambuconfig) |
| [`PrinterCapabilities`](reference/bpm/bambuconfig.md#bpm.bambuconfig.PrinterCapabilities) | Documented in [PrinterCapabilities](#printercapabilities) |
| [`BambuState`](reference/bpm/bambustate.md#bpm.bambustate.BambuState) | Documented in [BambuState](#bambustate) |
| [`ExtruderState`](reference/bpm/bambustate.md#bpm.bambustate.ExtruderState) | Documented in [ExtruderState](#extruderstate) |
| [`AMSUnitState`](reference/bpm/bambustate.md#bpm.bambustate.AMSUnitState) | Documented in [AMSUnitState](#amsunitstate) |
| [`AMSDryerState`](reference/bpm/bambustate.md#bpm.bambustate.AMSDryerState) | Documented in [AMSDryerState](#amsdryerstate) |
| [`BambuClimate`](reference/bpm/bambustate.md#bpm.bambustate.BambuClimate) | Documented in [BambuClimate](#bambuclimate) |
| [`BambuSpool`](reference/bpm/bambuspool.md#bpm.bambuspool.BambuSpool) | Documented in [BambuSpool](#bambuspool) |
| [`NozzleCharacteristics`](reference/bpm/bambustate.md#bpm.bambustate.NozzleCharacteristics) | Documented in [NozzleCharacteristics](#nozzlecharacteristics) |
| [`ExtensionToolState`](reference/bpm/bambustate.md#bpm.bambustate.ExtensionToolState) | Documented in [ExtensionToolState](#extensiontoolstate) |
| [`ProjectInfo`](reference/bpm/bambuproject.md#bpm.bambuproject.ProjectInfo) | Documented in [ProjectInfo](#projectinfo) |
| [`ActiveJobInfo`](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) | Documented in [ActiveJobInfo](#activejobinfo) |
| [`BambuPrinter`](reference/bpm/bambuprinter.md#bpm.bambuprinter.BambuPrinter) | Method/property coverage indexed below; command payloads documented in [MQTT Protocol Reference](mqtt-protocol-reference.md) |
| `FtpListItem` | Covered in FTPS class index below |
| `ImplicitTLS` | Covered in FTPS class index below |
| `IoTFTPSClient` | Covered in FTPS class index below |
| `DiscoveredPrinter` | One parsed SSDP reply; `fromData` (`bambudiscovery.py`) |
| `BambuDiscovery` | SSDP discovery; `start`, `stop`, `discovered_printers`, `running` |
| `FileTunnel` | Read-only `:6000` client; `project_member`, `close` (`filetunnel.py`) |
| `FileTunnelError` | Raised when the tunnel cannot be opened or a read fails |

### Non-Printer Methods / Constructors

| Module / Class | Methods |
|----------------|---------|
| [`BambuConfig`](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig) | [`__post_init__`](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig.__post_init__), [`set_new_bpm_cache_path`](reference/bpm/bambuconfig.md#bpm.bambuconfig.BambuConfig.set_new_bpm_cache_path) |
| [`BambuState`](reference/bpm/bambustate.md#bpm.bambustate.BambuState) | [`fromJson`](reference/bpm/bambustate.md#bpm.bambustate.BambuState.fromJson) |
| [`NozzleCharacteristics`](reference/bpm/bambustate.md#bpm.bambustate.NozzleCharacteristics) | `from_telemetry` (classmethod), `to_identifier` |
| `bambuproject` | `get_3mf_entry_by_name`, `get_3mf_entry_by_id`, [`get_project_info`](reference/bpm/bambuproject.md#bpm.bambuproject.get_project_info), [`get_all_project_info`](reference/bpm/bambuproject.md#bpm.bambuproject.get_all_project_info), [`job_project_info`](reference/bpm/bambuproject.md#bpm.bambuproject.job_project_info), `project_metadata_dir`, `project_cache_name`, `cached_project_info`, `cached_project_md5`, module helpers `get_nodes_by_plate_id`, `_to_int_list` |
| [`get_project_info`](reference/bpm/bambuproject.md#bpm.bambuproject.get_project_info) internal helpers | `_split_config_list`, `_extract_list_from_config`, `_extract_list_from_gcode_header`, `_read_gcode_config_block`, `_attach_external_spool_trays`, `_normalize_hex_color`, `_ensure_ams_mapping` |

### [`BambuPrinter`](reference/bpm/bambuprinter.md#bpm.bambuprinter.BambuPrinter) Public Methods

| Category | Methods |
|----------|---------|
| Session lifecycle | `start_session`, `pause_session`, `resume_session`, `quit`, `refresh`, `rename_printer` |
| Temperature/fans | `set_bed_temp_target`, `set_nozzle_temp_target`, `set_chamber_temp`, `set_chamber_temp_target`, `set_part_cooling_fan_speed_target_percent`, `set_aux_fan_speed_target_percent`, `set_exhaust_fan_speed_target_percent`, `set_enhanced_cooling_fan_speed_target_percent`, `set_exhaust_fan_speed`, `set_air_filtration` |
| Filament / AMS | `unload_filament`, `load_filament`, `set_ams_user_setting`, `set_spool_k_factor`, `set_spool_details`, `send_ams_control_command`, `turn_on_ams_dryer`, `turn_off_ams_dryer`, `refresh_spool_rfid`, `select_extrusion_calibration_profile`, `get_current_bind_list`, `refresh_nozzles`, `read_extrusion_calibrations` |
| Print control | `print_3mf_file`, `stop_printing`, `pause_printing`, `resume_printing`, `set_print_option`, `set_active_tool`, `set_nozzle_details`, `set_buildplate_marker_detector`, `set_spaghetti_detector`, `set_purgechutepileup_detector`, `set_nozzleclumping_detector`, `set_airprinting_detector`, `skip_objects` |
| Error handling | `clean_print_error`, `clean_print_error_uiop`, `clear_command_errors`, `send_hms_action` |
| Raw/send helpers | `send_gcode`, `send_anything` |
| SD card / FTPS | `ftp_connection`, `get_sdcard_contents`, `get_sdcard_3mf_files`, `delete_sdcard_file`, `delete_sdcard_folder`, `upload_sdcard_file`, `download_sdcard_file`, `make_sdcard_directory`, `rename_sdcard_file`, `sdcard_file_exists` |
| Serialization/introspection | `toJson`, `jsonSerializer` (`bambutools.py` module function, used as `json.dumps`'s `default=`) |

### [`BambuPrinter`](reference/bpm/bambuprinter.md#bpm.bambuprinter.BambuPrinter) Properties / Accessors

| Property | Notes |
|----------|-------|
| `config` | Config object getter/setter |
| `service_state` | Connection state getter/setter |
| `client` | MQTT client getter/setter |
| `on_update` | Update callback getter/setter |
| `recent_update` | Read-only recent update marker |
| `bed_temp_target_time`, `tool_temp_target_time`, `chamber_temp_target_time`, `fan_speed_target_time` | Read-only target-change timestamps |
| `light_state` | Light mode getter/setter (`bool`, from `lights_report[0].mode`) |
| `speed_level` | Speed profile getter/setter (`SpeedLevel \| int`) |
| `printer_state` | Current parsed [`BambuState`](reference/bpm/bambustate.md#bpm.bambustate.BambuState) |
| `active_job_info` | Current parsed [`ActiveJobInfo`](reference/bpm/bambuproject.md#bpm.bambuproject.ActiveJobInfo) |
| `internalException` | Last internal exception getter |
| `cached_sd_card_contents`, `cached_sd_card_3mf_files` | SD card cache getters |
| `last_good_sd_card_3mf_files` | `.3mf` files from the last SD card listing that succeeded |
| `skipped_objects` | Last skipped object list — **deprecated** (v1.0.0), no replacement yet |
| `nozzle_diameter`, `nozzle_type` | Normalized nozzle metadata getters — **deprecated** (v1.0.0); use [`active_nozzle`](#active_nozzle)'s `diameter_mm` / `material` instead |

### FTPS Classes & Methods

| Class | Methods / Properties |
|-------|----------------------|
| [`FtpListItem`](reference/bpm/ftpsclient/ftpsclient.md#bpm.ftpsclient.ftpsclient) | Dataclass fields: `path`, `name`, `size`, `is_dir`, `timestamp`, `owner`, `group`, `permissions` |
| [`ImplicitTLS`](reference/bpm/ftpsclient/ftpsclient.md#bpm.ftpsclient.ftpsclient.ImplicitTLS) | `__init__`, [`sock`](reference/bpm/ftpsclient/ftpsclient.md#bpm.ftpsclient.ftpsclient.ImplicitTLS.sock) (getter/setter), `ntransfercmd` |
| [`IoTFTPSClient`](reference/bpm/ftpsclient/ftpsclient.md#bpm.ftpsclient.ftpsclient.IoTFTPSClient) | `__init__`, `__repr__`, [`instantiate_ftps_session`](reference/bpm/ftpsclient/ftpsclient.md#bpm.ftpsclient.ftpsclient.IoTFTPSClient.instantiate_ftps_session), [`disconnect`](reference/bpm/ftpsclient/ftpsclient.md#bpm.ftpsclient.ftpsclient.IoTFTPSClient.disconnect), [`download_file`](reference/bpm/ftpsclient/ftpsclient.md#bpm.ftpsclient.ftpsclient.IoTFTPSClient.download_file), [`upload_file`](reference/bpm/ftpsclient/ftpsclient.md#bpm.ftpsclient.ftpsclient.IoTFTPSClient.upload_file), [`delete_file`](reference/bpm/ftpsclient/ftpsclient.md#bpm.ftpsclient.ftpsclient.IoTFTPSClient.delete_file), [`delete_folder`](reference/bpm/ftpsclient/ftpsclient.md#bpm.ftpsclient.ftpsclient.IoTFTPSClient.delete_folder), [`move_file`](reference/bpm/ftpsclient/ftpsclient.md#bpm.ftpsclient.ftpsclient.IoTFTPSClient.move_file), `mkdir`, `fexists`, [`list_files`](reference/bpm/ftpsclient/ftpsclient.md#bpm.ftpsclient.ftpsclient.IoTFTPSClient.list_files), [`list_files_ex`](reference/bpm/ftpsclient/ftpsclient.md#bpm.ftpsclient.ftpsclient.IoTFTPSClient.list_files_ex) |

### Internal Methods (Parsing/Infrastructure)

| Method | Purpose |
|--------|---------|
| [`_notify_update`](reference/bpm/bambuprinter.md#bpm.bambuprinter.BambuPrinter) | Call the update callback, if one is set |
| [`_start_watchdog`](reference/bpm/bambuprinter.md#bpm.bambuprinter.BambuPrinter) | Session timeout and re-announce loop |
| [`_on_message`](reference/bpm/bambuprinter.md#bpm.bambuprinter.BambuPrinter) | Primary inbound MQTT message handler |
| [`_get_sftp_files`](reference/bpm/bambuprinter.md#bpm.bambuprinter.BambuPrinter) | FTPS file listing helper |

---

## Telemetry Message Structure

### Standard Telemetry Update
```json
{
  "print": {
    "gcode_state": "RUNNING",
    "mc_percent": 45,
    "nozzle_temper": 220.5,
    "bed_temper": 60.0,
    "ams": {
      "tray_now": "3",
      "ams_exist_bits": "F",
      "ams": [
        {
          "id": 0,
          "temp": 25.5,
          "humidity": 3,
          "info": "2003"
        }
      ]
    },
    "device": {
      "extruder": {
        "state": 0,
        "info": [
          {
            "id": 0,
            "temp": 14418176,
            "info": 11,
            "stat": 0
          }
        ]
      }
    }
  }
}
```

### AMS Drying Status Update
```json
{
  "print": {
    "ams": {
      "ams": [
        {
          "id": 0,
          "temp": 65.2,
          "dry_time": 180,
          "info": "142023"
        }
      ]
    }
  }
}
```

### HMS Error Update
```json
{
  "print": {
    "print_error": 50397185,
    "hms": [
      {
        "attr": 50397185,
        "code": 100
      }
    ]
  }
}
```

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.4 | 2026-12-25 | Checked against the code of 2026-12-25: added the missing index rows, `plate_num_assumed`, raw schema keys and class and method coverage; corrected field sources, defaults of unknown values, the capability flags and the cache helpers |
| 1.3 | 2026-09-27 | Full code-vs-doc reconciliation pass. Added `NozzleCharacteristics` and `ExtensionToolState` classes (previously undocumented entirely, including `BambuState.active_nozzle`/`.extension_tool` and `ExtruderState.nozzle`); added `BambuClimate.enhanced_cooling_fan_target_percent`; added `BambuConfig.mqtt_connection_timeout`/`.ftps_connection_timeout` and the 10 detector feature-flag fields; added the 11 missing `PrinterCapabilities.has_*_support` flags with their actual bit/telemetry detection sources; added `NozzleFlowType`, `NozzleMaterialCode`, `ExtensionToolType`, `ExtensionToolMountState`, `AMSDryerRefusal`, `DetectorSensitivity`, `SpeedLevel` to the Enumerations Reference; corrected `ActiveJobInfo.stage_id`/`.plate_num` telemetry sources (no `Stage` enum exists; `stage_id` is `stg_cur` not `mc_print_stage`), `ExtruderInfoState`/`ExtruderStatus` missing `NOT_AVAILABLE(4)`, `BambuConfig.capabilities`'s type/default, several `PrinterCapabilities` detection-mechanism claims, `BambuSpool.name`/`.total_length` telemetry sources, `ProjectInfo.metadata.ams_mapping` (corrected from "absolute tray IDs" to the actual filament-id placeholder; NOT tray IDs), `ProjectInfo.plates`'s source file and its table placement, and `PrinterModel`'s enum values (string, not sequential int). Synced `bpm-class-diagram.mmd`/`.svg` to match (fixed stale `monotonic_start_time`, added the same missing fields/classes, fixed the `FtpListItem`/`IoTFTPSClient` field lists and a wrong `ImplicitTLS` inheritance relationship) |
| 1.2 | 2026-02-25 | Added missing `ProjectInfo.plates`, expanded enum coverage (all current enums), added utility/parsing function index, and added class/method/property coverage index including `BambuPrinter` |
| 1.1 | 2026-02-25 | Added BambuConfig, PrinterCapabilities, ProjectInfo, ActiveJobInfo dataclasses; comprehensive MQTT Control references; field-level consistency |
| 1.0 | 2026-02-23 | Initial comprehensive data dictionary |
