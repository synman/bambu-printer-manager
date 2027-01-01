"""
`bambuproject` provides a means of accessing the current active print job's attributes
as well as the metadata associated with the underlying `3mf` file being used to drive
the job.
"""

import base64
import fnmatch
import json
import logging
import re
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any
from zipfile import ZipFile

from bpm.bambuconfig import has_two_nozzles
from bpm.bambutools import (
    VIRTUAL_TRAY_MAIN_ID,
    LoggerName,
    PlateType,
    get_file_md5,
    printer_cache_dir,
    resolve_external_spool_trays,
)
from bpm.filetunnel import FileTunnel, FileTunnelError

if TYPE_CHECKING:
    from bpm.bambuprinter import BambuPrinter

logger = logging.getLogger(LoggerName)


@dataclass
class ProjectInfo:
    """
    The details of a parsed `.3mf` project file for a single plate.

    A `.3mf` file is a ZIP archive.  `get_project_info` extracts the following
    internal entries to populate this object:

    | ZIP entry                          | Purpose                                                 |
    |------------------------------------|---------------------------------------------------------|
    | `Metadata/slice_info.config`       | XML — objects, filament IDs, colors, `filament_maps`.   |
    | `Metadata/project_settings.config` | JSON (older exports: `key = value`) — slicer settings; filament types and colors (fallback) |
    | `Metadata/plate_N.json`            | JSON — bounding boxes, filament IDs/colors per plate    |
    | `Metadata/plate_N.png`             | PNG — slicer preview thumbnail for plate N              |
    | `Metadata/top_N.png`               | PNG — top-down view thumbnail for plate N               |
    | `Metadata/plate_N.gcode`           | G-code header — filament type/color fallback (optional) |

    The `metadata` dict produced by `get_project_info` has these keys:

    | Key                     | Type         | Description                                                    |
    |-------------------------|--------------|----------------------------------------------------------------|
    | `thumbnail`             | `str`        | `data:image/png;base64,...` — `plate_N.png` as a data URI      |
    | `topimg`                | `str`        | `data:image/png;base64,...` — `top_N.png` as a data URI        |
    | `map`                   | `dict`       | Full `plate_N.json` content, including `filament_ids`,         |
    |                         |              | `filament_colors`, and `bbox_objects` (each enriched with `id` |
    |                         |              | from `slice_info.config`).                                     |
    | `filament`              | `list[dict]` | Normalized per-filament list: `{"id": int, "type": str,        |
    |                         |              | "color": "#RRGGBB"}`. `id` is 1-indexed.                       |
    | `ams_mapping`           | `list[str]`  | Placeholder in the SHAPE of the `print_3mf_file` `ams_mapping` |
    |                         |              | param: index `id - 1` holds `str(id)` per filament, `"-1"`     |
    |                         |              | fills gaps. NOT tray IDs — the 3mf's `filament_maps` is the    |
    |                         |              | slicer's extruder assignment, so a real mapping must be        |
    |                         |              | resolved from the spools loaded on the printer.                |
    | `filament_extruders`    | `list[int]`  | The slicer's 1-based logical extruder per filament, at index   |
    |                         |              | `id - 1`, from `slice_info.config` `filament_maps`. Empty when |
    |                         |              | the slicer wrote none.                                         |
    | `physical_extruder_map` | `list[int]`  | Physical extruder (`0` main, `1` deputy) per logical extruder, |
    |                         |              | from the plate gcode config block. Empty when absent. On H2D   |
    |                         |              | it is `[1, 0]`, so logical extruder 1 is LEFT.                 |
    | `external_spool_trays`  | `list[int]`  | Wire id of the external spool holder feeding each filament, at |
    |                         |              | index `id - 1`: `255` main (right), `254` deputy (left), `-1`  |
    |                         |              | unused. Single-nozzle printers report `255` for every used     |
    |                         |              | filament, although their telemetry calls the one holder tray   |
    |                         |              | `254`, so do not join this to `BambuSpool.slot_id`. Empty when |
    |                         |              | a dual-nozzle plate has no extruder map. Derived on every      |
    |                         |              | read, never cached.                                            |
    | `slicer_settings`       | `dict`       | Key slicer parameters from `project_settings.config`; see `metadata`. |
    """

    id: str = ""
    """The unique identifier for this project (`3mf` storage location)."""
    name: str = ""
    """The filename portion of the `3mf` id."""
    size: int = 0
    """The size of this `3mf`."""
    timestamp: int = 0
    """The epoch timestamp of this `3mf`."""
    md5: str = ""
    """The md5 checksum of this `3mf`."""
    plate_num: int = 1
    """The plate number this `3mf` targets."""
    metadata: dict = field(default_factory=dict)
    """
    Extracted metadata for `plate_num`, populated by `get_project_info`.

    Keys
    ----
    **`thumbnail`** : `str`
        Slicer preview image for plate N as a `data:image/png;base64,...` URI.
        Sourced from `Metadata/plate_N.png` inside the `.3mf`.

    **`topimg`** : `str`
        Top-down view of plate N as a `data:image/png;base64,...` URI.
        Sourced from `Metadata/top_N.png` inside the `.3mf`.

    **`map`** : `dict`
        Full contents of `Metadata/plate_N.json`, including:

        - `filament_ids` : `list[str]` — slicer filament slot IDs for this plate
        - `filament_colors` : `list[str]` — `#RRGGBB` color per filament slot
        - `bbox_objects` : `list[dict]` — one entry per printable object on the plate.
          Each entry is enriched by `get_project_info` with an `"id"` key whose value
          is the integer `identify_id` from `Metadata/slice_info.config`.  These IDs
          are passed directly to `BambuPrinter.skip_objects` to cancel individual
          objects mid-print.  Each entry also carries:

          | Field    | Type    | Description                                         |
          |----------|---------|-----------------------------------------------------|
          | `id`     | `int`   | `identify_id` from `slice_info.config` (added by    |
          |          |         | `get_project_info`)                                 |
          | `name`   | `str`   | Human-readable object name from the slicer          |
          | `bbox`   | `list`  | Bounding-box extents `[x_min, y_min, x_max, y_max]` |

    **`filament`** : `list[dict]`
        Normalized per-filament list extracted from `Metadata/slice_info.config`.
        Falls back to `Metadata/project_settings.config` then the `plate_N.gcode`
        header when `slice_info.config` lists no filament for the plate.  A `.3mf` without
        `slice_info.config` raises `KeyError`.

        Each element: `{"id": int, "type": str, "color": "#RRGGBB"}`

        - `id` is 1-indexed (matches the slicer's filament slot numbering)
        - `type` is the filament material string (e.g. `"PLA"`, `"PETG-CF"`)
        - `color` is the slicer colour in `#RRGGBB` format

    **`ams_mapping`** : `list[str]`
        A placeholder in the SHAPE of `BambuPrinter.print_3mf_file`'s
        `ams_mapping` parameter, not a slot assignment: index `id - 1` holds
        `str(id)` for every filament in `filament`, `"-1"` fills the gaps. The
        3mf carries no tray ids — its `filament_maps` value is the slicer's
        per-filament extruder choice (1 or 2 on H2D) — so the real mapping
        must be resolved from the spools currently loaded on the printer
        (match each filament's `type`/`color` to a spool, then encode that
        spool's tray id as below). Pass the resolved list, serialised to a
        JSON string, to `print_3mf_file`.

        | Value    | Meaning                                                    |
        |----------|------------------------------------------------------------|
        | `0–103`  | Standard 4-slot AMS: `ams_id * 4 + slot_id`                |
        | `128–135`| Single-slot AMS HT / N3S: `ams_id` (starts at 128)         |
        | `255`    | External spool, main (right on H2D) extruder's holder      |
        | `254`    | External spool, deputy (left on H2D) extruder's holder     |
        | `-1`     | Unmapped — filament not assigned to any AMS slot           |

        For an external-spool print pass `use_ams=False` and let `print_3mf_file` derive
        the holder (see `external_spool_trays`). A holder may also stand in a mixed list
        beside AMS trays; `print_3mf_file` checks it against the plate.

    **`filament_extruders`** : `list[int]`
        The slicer's 1-based logical extruder per filament, at index `id - 1`, from
        `filament_maps` in `Metadata/slice_info.config`.  Empty when absent.

    **`physical_extruder_map`** : `list[int]`
        Physical extruder per logical extruder, from the config block of
        `Metadata/plate_N.gcode`: `0` main, `1` deputy.  On H2D it is `[1, 0]`, so
        logical extruder 1 is the LEFT extruder.  Empty when absent.

    **`external_spool_trays`** : `list[int]`
        The external spool holder that feeds each filament, at index `id - 1`:
        `255` for the main (right on H2D) holder, `254` for the deputy (left) holder,
        `-1` for a filament the plate does not use.  Single-nozzle printers report
        `255` for every used filament because they have one holder.  Empty when a
        dual-nozzle plate lacks `filament_extruders` or `physical_extruder_map`, which
        is also when `print_3mf_file` refuses the print.  These are the ids used in
        `ams_mapping2`, not telemetry tray ids: a single-nozzle printer's telemetry
        reports its one holder as tray `254`, so do not join this field to
        `BambuSpool.slot_id`.  Derived on every read from the printer's capabilities
        and never written to the metadata cache.

    **`slicer_settings`** : `dict`
        Key slicer parameters extracted from `Metadata/project_settings.config`.
        Every key is always present. A key the file does not carry, or a missing file,
        reads as a hard-coded default.

        | Key                    | Type  | Description                                      |
        |------------------------|-------|--------------------------------------------------|
        | `enable_support`       | `str` | `"1"` if support structures are enabled          |
        | `support_type`         | `str` | `"normal"`, `"tree"`, etc.                       |
        | `brim_type`            | `str` | `"no_brim"`, `"outer_brim"`, `"inner_brim"` etc. |
        | `brim_width`           | `str` | Brim width in mm (string, e.g. `"5"`)            |
        | `raft_layers`          | `str` | Number of raft layers (`"0"` = no raft)          |
        | `sparse_infill_density`| `str` | Infill density, e.g. `"15%"`                     |
        | `wall_loops`           | `str` | Number of perimeter walls                        |
        | `layer_height`         | `str` | Layer height in mm                               |
        | `initial_layer_height` | `str` | First layer height in mm                         |
    """
    plates: list[int] = field(default_factory=list)
    """The plate numbers contained within this `3mf`."""
    partial: bool = False
    """
    True when this was read from the project the printer is running, over its file
    tunnel (`job_project_info`), because the `.3mf` itself is out of reach: it sits in
    the printer's internal eMMC cache, which FTPS cannot read. `id` is then
    `mem:/16`, not an SD card path, and `metadata` holds only `thumbnail`, `filament`
    and `filament_extruders`. It has no `map`, `topimg`, `ams_mapping`,
    `physical_extruder_map`, `external_spool_trays` or `slicer_settings`.
    """


@dataclass
class ActiveJobInfo:
    """The details of the currently active job running on the printer."""

    project_info: ProjectInfo | None = field(default_factory=ProjectInfo)
    """The `3mf` details for the active job."""
    project_file_command: dict = field(default_factory=dict)
    """The last successful project_file command seen.  It is not cleared, so for a job
    started without one it belongs to an earlier job."""
    stage_id: int = 0
    """Current Stage numeric ID. """
    stage_name: str = ""
    """Current Stage human name. """
    current_layer: int = 0
    """Layer index."""
    total_layers: int = 0
    """The total number of layers for this job."""
    print_percentage: int = 0
    """Completion %."""
    elapsed_minutes: int = 0
    """The elapsed time in minutes for this (or the last) job"""
    remaining_minutes: int = 0
    """Time remaining in minutes for the current job."""
    wall_start_time: float = -1.0
    """Wall-clock timestamp (time.time()) of when this job started. Persisted to disk
    so elapsed survives process restarts. Use max(0, delta) when computing elapsed to
    guard against NTP clock steps backward."""
    subtask_name: str = ""
    """The subtask name for this job."""
    gcode_file: str = ""
    """The underlying gcode filename from this job feeding the printer."""
    print_type: str = ""
    """Indicates whether this is a cloud or local job (should always be local)."""
    plate_num: int = -1
    """The plate number this job is targetting."""
    plate_type: PlateType = PlateType.NONE
    """The plate type associated with the job"""
    project_info_fetch_attempted: bool = False
    """True once a fallback fetch of project_info has been attempted, to prevent repeated FTP calls."""
    plate_num_assumed: bool = False
    """True when the printer named no plate for this job and its `.3mf` has more than one,
    so `project_info` shows the file's first plate, which may not be the one printing.
    An A1 touchscreen start reports only the file name."""


def get_3mf_entry_by_name(node: dict | Any, target_name: str):
    """
    Depth-first search of the SD card file-tree dict returned by
    `BambuPrinter.get_sdcard_3mf_files()` / `get_sdcard_contents()`, matching
    on the `name` field (filename portion, no path).

    Parameters
    ----------
    * node : dict - Root or intermediate tree node.  Each node has the shape
        `{"id": str, "name": str, "children": list, ...}`.
    * target_name : str - The filename to find (e.g. `"my_project.3mf"`).

    Returns
    -------
    `dict` if a matching node is found, `None` otherwise (including when `node` is `None`,
    which is what `get_sdcard_3mf_files()` returns after a failed listing).
    """
    if not isinstance(node, dict):
        return None
    if node.get("name") == target_name:
        return node
    if "children" in node and isinstance(node["children"], list):
        for child in node["children"]:
            found_entry = get_3mf_entry_by_name(child, target_name)
            if found_entry is not None:
                return found_entry
    return None


def get_3mf_entry_by_id(node: dict | Any, target_id: str):
    """
    Depth-first search of the SD card file-tree dict returned by
    `BambuPrinter.get_sdcard_3mf_files()` / `get_sdcard_contents()`, matching
    on the `id` field (full SD card path, e.g. `/jobs/my_project.3mf`).

    Parameters
    ----------
    * node : dict - Root or intermediate tree node.  Each node has the shape
        `{"id": str, "name": str, "size": int, "timestamp": int, "children": list}`.
    * target_id : str - The full SD card path to find (e.g. `"/jobs/my_project.3mf"`).

    Returns
    -------
    `dict` if a matching node is found, `None` otherwise (including when `node` is `None`,
    which is what `get_sdcard_3mf_files()` returns after a failed listing).
    """
    if not isinstance(node, dict):
        return None
    if node.get("id") == target_id:
        return node
    if "children" in node and isinstance(node["children"], list):
        for child in node["children"]:
            found_entry = get_3mf_entry_by_id(child, target_id)
            if found_entry is not None:
                return found_entry
    return None


def get_nodes_by_plate_id(xml_root, plate_id, node_name):
    """The `node_name` children of the `<plate>` in a `slice_info.config` whose index is `plate_id`."""
    for plate in xml_root.findall("plate"):
        meta = plate.find("./metadata[@key='index']")
        if meta is not None and meta.get("value") == str(plate_id):
            return plate.findall(node_name)
    return []


def _to_int_list(values: list[str]) -> list[int]:
    return [int(value) for value in values if value.lstrip("-").isdigit()]


def project_metadata_dir(printer: "BambuPrinter") -> Path:
    """The printer's cached `.3mf` metadata folder, one JSON record per plate."""
    return (
        printer_cache_dir(printer.config.bpm_cache_path, printer.config.serial_number)
        / "metadata"
    )


METADATA_RECORD_VERSION = 2
"""Bumped when a cached record's contents were wrong or incomplete, so older ones are
re-parsed. 2: `slicer_settings` holds the file's own values, not the defaults."""


def _metadata_record_is_current(lmd: dict | None) -> bool:
    """False for a record written by an older parser, which must be re-parsed from the
    `.3mf` rather than served."""
    record = lmd or {}
    return record.get(
        "record_version"
    ) == METADATA_RECORD_VERSION and "filament_extruders" in record.get("metadata", {})


def project_cache_name(sd_path: str) -> str:
    """
    The cache name of an SD card path: `/jobs/a.3mf` becomes `jobs-a.3mf`, and a plate's
    record is `<name>-<plate>.json`. A folder's records all start `<folder name>-`.
    """
    return sd_path.strip("/").replace("/", "-")


def _sdcard_entry(
    printer: "BambuPrinter",
    file: str,
    local_file: str,
    use_cached_list: bool,
    remote_files: dict | None,
) -> dict:
    """
    The SD card listing entry for `file`, which gives the cached metadata its size
    and timestamp.

    An upload (`local_file` set) has the file in hand, so a failed or stale listing
    falls back to the local copy's size and modified time.  That time is not the
    printer's, so a later listing check misses and re-downloads, which is the safe
    direction.  The md5 still matches, and that is what a print start checks.
    """
    try:
        if not remote_files:
            remote_files = (
                printer.get_sdcard_3mf_files()
                if not use_cached_list
                else printer.cached_sd_card_3mf_files
            )
        entry = get_3mf_entry_by_id(remote_files, file)
    except Exception as e:
        if not local_file:
            raise
        logger.warning("get_project_info - listing failed for [%s]: [%s]", file, e)
        entry = None

    if entry is None and local_file:
        stat = Path(local_file).stat()
        logger.debug("get_project_info - [%s] not listed, using the uploaded copy", file)
        entry = {
            "id": file,
            "name": file[file.rindex("/") + 1 :],
            "size": stat.st_size,
            "timestamp": stat.st_mtime,
        }

    if entry is None:
        raise Exception(
            f"get_project_info - Entry for file [{file}] not found in sdcard_3mf_files"
        )
    return entry


def cached_project_info(
    printer: "BambuPrinter",
    file_names: list[str],
    plate_num: int | None,
    listing: dict | None,
) -> ProjectInfo | None:
    """
    Find a job's project in bpm's metadata cache alone, with no FTPS. For when the live
    SD card listing fails, as the A1's does around the start of a print.

    Each name in `file_names` is tried in order. It is first looked up in `listing`, the
    last SD card listing that succeeded, which gives the file's folder. A name that
    listing lacks (or with no listing at all) is matched against the cached records'
    file names, and is used only when exactly one cached file has it: two folders
    holding the same name cannot be told apart without a listing. A cached copy is
    not checked against the card, so a file deleted since it was cached still matches.

    `plate_num` None means the printer named no plate: the file's lowest plate is used.
    Returns None when nothing in the cache matches.
    """
    meta_dir = project_metadata_dir(printer)
    if not meta_dir.is_dir():
        return None

    records: dict[str, dict[int, Path]] = {}  # file id -> plate -> record path
    names: dict[str, str] = {}  # file id -> file name
    for path in meta_dir.glob("*.json"):
        try:
            with path.open("r") as f:
                lmd = json.load(f)
            fid, pnum = lmd["id"], int(lmd["plate_num"])
        except (OSError, ValueError, KeyError, TypeError) as exc:
            logger.debug(
                "cached_project_info - skipped a cache metadata file that could not be read: %s",
                type(exc).__name__,
            )
            continue
        records.setdefault(fid, {})[pnum] = path
        names[fid] = lmd.get("name", "")

    for name in file_names:
        entry = get_3mf_entry_by_name(listing, name) if listing else None
        if entry is not None:
            ids = [entry.get("id")] if entry.get("id") in records else []
        else:
            ids = [fid for fid, n in names.items() if n == name]
        if len(ids) != 1:
            if len(ids) > 1:
                logger.debug(
                    "cached_project_info - [%s] is cached in %s folders", name, len(ids)
                )
            continue
        plates = records[ids[0]]
        num = plate_num if plate_num in plates else min(plates)
        if plate_num is not None and plate_num not in plates:
            continue
        try:
            with plates[num].open("r") as f:
                lmd = json.load(f)
            if not _metadata_record_is_current(lmd) or not lmd.get("md5"):
                continue  # would need a re-parse, which downloads over FTPS
        except (OSError, ValueError, KeyError) as e:
            logger.debug(
                "cached_project_info - unreadable record for [%s]: %s", ids[0], e
            )
            continue
        logger.info("cached_project_info - [%s] found in the cache as [%s]", name, ids[0])
        # The record's own md5 makes get_project_info take its cache path, which
        # validates by md5 and reads no SD card listing and downloads nothing.
        return get_project_info(
            ids[0], printer, project_file_md5=lmd["md5"], plate_num=num
        )
    return None


def cached_project_md5(
    printer: "BambuPrinter", project_file_id: str, plate_num: int
) -> str:
    """
    The md5 of the cached metadata for one plate of an SD card `.3mf`, or `""`.

    `print_3mf_file` sends it in `project_file`.  The printer echoes the command, and
    the job start then validates the cache by md5 with no FTPS listing.  A cache whose
    size differs from the last SD card listing is stale, for example after another
    client re-uploaded the file, so `""` is returned and the listing check runs.
    Reads no FTPS.
    """
    file = project_file_id if project_file_id.startswith("/") else f"/{project_file_id}"
    metadata = (
        project_metadata_dir(printer) / f"{project_cache_name(file)}-{plate_num}.json"
    )
    try:
        with metadata.open("r") as f:
            lmd = json.load(f)
    except (OSError, ValueError) as exc:
        logger.debug(
            "cached_project_md5 - the cache metadata file could not be read: %s",
            type(exc).__name__,
        )
        return ""

    listed = get_3mf_entry_by_id(printer.cached_sd_card_3mf_files, file)
    if listed is not None and listed.get("size") != lmd.get("size"):
        return ""
    return lmd.get("md5") or ""


def _slice_layer_count(plate: ET.Element) -> int | None:
    """The plate's layer count from the `layer_ranges` of `slice_info.config`, or None."""
    last = [
        int(n)
        for element in plate.iter("layer_filament_list")
        for n in element.get("layer_ranges", "").split()
        if n.isdigit()
    ]
    return max(last) + 1 if last else None


def job_project_info(
    hostname: str,
    access_code: str,
    subtask_name: str,
    total_layers: int,
    remaining_minutes: int,
    plate_num: int | None = None,
) -> ProjectInfo | None:
    """
    Build a partial `ProjectInfo` for the running job from the printer's file tunnel
    (`filetunnel`), for a job whose `.3mf` FTPS cannot read: Bambu Studio's "Print
    Plate" on an H2 series or P2S writes the file to the internal eMMC cache and starts
    the print from there.

    The printer serves the project it is running, but it can still hold the previous
    job's while a new one prepares, so the project is trusted only when it matches the
    job: its plate index equals `plate_num` when that is known, and its layer count
    equals `total_layers`. A project that lists no layer ranges is checked on its
    predicted time against `remaining_minutes` instead. Returns None on a mismatch,
    and raises `FileTunnelError` when the tunnel fails.

    The result has `partial` set and carries `thumbnail`, `filament` and
    `filament_extruders` only. A thumbnail the printer refuses is left out.
    Blocking network I/O: call it off the MQTT thread.
    """
    with FileTunnel(hostname, access_code) as tunnel:
        slice_info = ET.fromstring(
            tunnel.project_member("Metadata/slice_info.config").decode("utf-8")
        )
        plate = slice_info.find("plate")
        index_meta = plate.find("./metadata[@key='index']") if plate is not None else None
        if (
            plate is None
            or index_meta is None
            or not index_meta.get("value", "").isdigit()
        ):
            logger.info("job_project_info - the project has no plate index")
            return None
        index = int(index_meta.get("value"))
        if plate_num is not None and plate_num != index:
            logger.info(
                "job_project_info - project is plate [%s], job is plate [%s]",
                index,
                plate_num,
            )
            return None

        layers = _slice_layer_count(plate)
        if layers is not None:
            matches = layers == total_layers
        else:
            prediction = plate.find("./metadata[@key='prediction']")
            seconds = int(prediction.get("value", "0")) if prediction is not None else 0
            matches = seconds > 0 and abs(seconds / 60 - remaining_minutes) <= max(
                5.0, 0.1 * remaining_minutes
            )
        if not matches:
            logger.info(
                "job_project_info - project is not this job (layers [%s], job [%s])",
                layers,
                total_layers,
            )
            return None

        metadata: dict[str, Any] = {}
        try:
            png = tunnel.project_member(f"Metadata/plate_{index}.png")
            metadata["thumbnail"] = (
                f"data:image/png;base64,{base64.b64encode(png).decode()}"
            )
        except FileTunnelError as e:
            logger.warning("job_project_info - no thumbnail: %s", e)

    metadata["filament"] = [
        {
            "id": int(f.get("id", -1)),
            "type": f.get("type", ""),
            "color": f.get("color", ""),
        }
        for f in get_nodes_by_plate_id(slice_info, index, "filament")
    ]
    extruders: list[int] = []
    for meta in get_nodes_by_plate_id(slice_info, index, "metadata"):
        if meta.get("key") == "filament_maps":
            extruders = _to_int_list(meta.get("value", "").split())
            break
    metadata["filament_extruders"] = extruders

    return ProjectInfo(
        id="mem:/16",
        name=subtask_name,
        plate_num=index,
        plates=[index],
        metadata=metadata,
        partial=True,
    )


def get_project_info(
    project_file_id: str,
    printer: "BambuPrinter",
    project_file_md5: str | None = None,
    plate_num: int = 1,
    local_file: str = "",
    use_cached_list: bool = False,
) -> ProjectInfo | None:
    """
    Parse a `.3mf` file and return a populated `ProjectInfo` instance for the
    requested plate, using a local metadata cache to avoid repeated FTPS downloads.

    **Resolution order**

    1. If a valid cached metadata file exists at
       `{bpm_cache_path}/{serial_number}/metadata/{sd_card_path_with_dashes}-{plate_num}.json` **and** the SD card
       entry's `timestamp` + `size` match (or `project_file_md5` matches the cached
       `md5`), the cached data is returned immediately — no download.
    2. Otherwise the `.3mf` is downloaded from the printer's SD card via FTPS,
       every plate is extracted and cached separately, and the local copy is deleted.
    3. If `local_file` is supplied the download step is skipped entirely and the
       provided path is parsed directly (used during `upload_sdcard_file`).  When the
       SD card listing fails, the local copy supplies the cached size and timestamp.

    **What is extracted per plate**

    | Source in ZIP                         | Metadata key            | Description                                              |
    |---------------------------------------|-------------------------|----------------------------------------------------------|
    | `Metadata/plate_N.png`                | `thumbnail`             | Data-URI PNG — slicer preview                            |
    | `Metadata/top_N.png`                  | `topimg`                | Data-URI PNG — top-down view                             |
    | `Metadata/plate_N.json`               | `map`                   | Raw plate JSON (bbox_objects, filament_ids,              |
    |                                       |                         | filament_colors)                                         |
    | `Metadata/slice_info.config` (XML)    | `filament`              | `[{"id": int, "type": str, "color": "#RRGGBB"}, ...]`    |
    | `Metadata/slice_info.config` (XML)    | `ams_mapping`           | Placeholder shape, NOT tray IDs: index `id - 1` holds    |
    |                                       |                         | `str(id)` per filament, `"-1"` fills gaps                |
    | `Metadata/slice_info.config` (XML)    | `filament_extruders`    | 1-based logical extruder per filament                    |
    | `Metadata/plate_N.gcode` config block | `physical_extruder_map` | Physical extruder per logical extruder, read up to       |
    |                                       |                         | `CONFIG_BLOCK_END`                                       |
    | *(derived)*                           | `external_spool_trays`  | Derived from the two rows above and the printer's nozzle |
    |                                       |                         | count on every read, never cached                        |
    | `Metadata/project_settings.config`    | *(fallback)*            | Filament type + color when slice_info is sparse          |
    | `Metadata/plate_N.gcode` header       | *(fallback)*            | Filament type + color when both above are absent         |

    Metadata cached by an older parser (`METADATA_RECORD_VERSION`) is re-parsed once.

    `bbox_objects` entries in `map` are enriched with integer `id` values sourced
    from the `identify_id` attribute in `slice_info.config`.  These `id` values are
    the ones passed directly to `BambuPrinter.skip_objects` to cancel individual
    objects mid-print.  Each entry also carries `name` (human-readable slicer name)
    and bounding-box coordinates useful for building a per-object cancel UI.

    `ams_mapping` is NOT the BambuStudio/OrcaSlicer DevMapping.cpp tray-id encoding
    (`0–103` standard 4-slot AMS, `128–135` AMS HT/N3S, `254` external, `-1` unmapped)
    — that encoding is what `BambuPrinter.print_3mf_file`'s `ams_mapping` parameter
    expects, but the 3mf's own `filament_maps` carries the slicer's per-filament
    EXTRUDER choice (1/2 on H2D), not a tray id, so this placeholder must be
    resolved against the spools actually loaded on the printer before use.

    Parameters
    ----------
    * project_file_id : str - Full SD card path to the `.3mf` file
        (e.g. `"/jobs/my_project.3mf"`).  A leading `/` is prepended if absent.
    * printer : BambuPrinter - Connected printer instance used for SD card queries
        and FTPS downloads.
    * project_file_md5 : Optional[str] - If the caller already knows the file's MD5
        (uppercase hex), providing it bypasses the SD card listing and validates the
        cache purely by checksum — significantly faster.
    * plate_num : int = 1 - The 1-indexed plate number to return metadata for.
        If the requested plate is absent in the `.3mf`, the first available plate
        is used instead.
    * local_file : str = "" - Path to an already-downloaded copy of the `.3mf` on
        the local filesystem.  When set, the FTPS download is skipped.  The SD card
        listing is still tried for the file's size and timestamp, and the local copy
        stands in when the listing fails or lacks the file.
    * use_cached_list : bool = False - When `True`, `printer.cached_sd_card_3mf_files`
        is used instead of issuing a fresh `get_sdcard_3mf_files()` call.

    Returns
    -------
    `ProjectInfo` for `plate_num` if successful, `None` if the requested plate has no
    parseable metadata.

    Raises
    ------
    `Exception` if `local_file` is not set and the file does not exist on the
    printer's SD card.
    """

    def _split_config_list(value: str) -> list[str]:
        raw = value.strip()
        if not raw:
            return []

        if raw.startswith("[") and raw.endswith("]"):
            raw = raw[1:-1]

        parts = [part.strip().strip('"').strip("'") for part in re.split(r"[;,]", raw)]
        return [part for part in parts if part]

    def _extract_list_from_config(config_text: str, key: str) -> list[str]:
        if not config_text:
            return []

        # Current slicers write this file as JSON; the forms below are older exports
        try:
            document = json.loads(config_text)
        except ValueError:
            # not JSON: fall through to the line parser below
            document = None
        if isinstance(document, dict):
            value = document.get(key, [])
            values = value if isinstance(value, list) else [value]
            return [str(item) for item in values]

        for line in config_text.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if not stripped.startswith(f"{key}"):
                continue
            if "=" not in stripped:
                continue
            _, value = stripped.split("=", 1)
            values = _split_config_list(value)
            if values:
                return values

        xml_match = re.search(rf'key="{re.escape(key)}"\s+value="([^"]*)"', config_text)
        if xml_match:
            return _split_config_list(xml_match.group(1))

        return []

    def _extract_list_from_gcode_header(gcode_text: str, key: str) -> list[str]:
        if not gcode_text:
            return []

        pattern = re.compile(rf"^\s*;\s*{re.escape(key)}\s*=\s*(.*)$", re.IGNORECASE)
        for line in gcode_text.splitlines():
            match = pattern.match(line)
            if match:
                return _split_config_list(match.group(1))

        return []

    def _read_gcode_config_block(zf: ZipFile, plate: int) -> str:
        # The slicer writes the config block near the top of the plate gcode, so read
        # only up to its end marker instead of decompressing the whole toolpath.
        lines: list[str] = []
        try:
            with zf.open(f"Metadata/plate_{plate}.gcode") as gcode:
                for raw_line in gcode:
                    line = raw_line.decode("utf-8", errors="ignore")
                    lines.append(line)
                    if "CONFIG_BLOCK_END" in line or len(lines) >= 5000:
                        break
        except KeyError:
            # this plate has no gcode in the file
            return ""
        return "".join(lines)

    def _attach_external_spool_trays(metadata: dict[str, Any]) -> None:
        # Derived on every return and never written to the metadata cache, because it
        # depends on the printer's live capabilities, not only on the .3mf.
        used = [int(filament["id"]) for filament in metadata.get("filament", [])]
        if not has_two_nozzles(printer.config):
            metadata["external_spool_trays"] = [
                VIRTUAL_TRAY_MAIN_ID if index + 1 in used else -1
                for index in range(max(used, default=0))
            ]
            return

        try:
            metadata["external_spool_trays"] = resolve_external_spool_trays(
                metadata.get("filament_extruders", []),
                metadata.get("physical_extruder_map", []),
                used,
            )
        except ValueError as exc:
            logger.debug(
                "_attach_external_spool_trays - external spool trays could not be resolved: %s",
                exc.__class__.__name__,
            )
            metadata["external_spool_trays"] = []

    def _normalize_hex_color(value: str) -> str:
        color = value.strip().upper()
        if not color:
            return color

        if color.startswith("#"):
            color = color[1:]

        if len(color) == 8:
            color = color[:6]

        if len(color) == 6 and re.fullmatch(r"[0-9A-F]{6}", color):
            return f"#{color}"

        return value.strip()

    def _ensure_ams_mapping(metadata: dict[str, Any]) -> None:
        if "ams_mapping" in metadata and isinstance(metadata["ams_mapping"], list):
            normalized_mapping: list[str] = []
            for item in metadata["ams_mapping"]:
                try:
                    normalized_mapping.append(str(int(item)))
                except (TypeError, ValueError):
                    # an entry that is not a number means no tray
                    normalized_mapping.append("-1")
            metadata["ams_mapping"] = normalized_mapping
            return

        filament_list = metadata.get("filament", [])
        map_ids = metadata.get("map", {}).get("filament_ids", [])

        mapping_size = 0
        if isinstance(map_ids, list) and map_ids:
            mapping_size = len(map_ids)
        elif isinstance(filament_list, list) and filament_list:
            max_filament_id = 0
            for filament in filament_list:
                try:
                    max_filament_id = max(max_filament_id, int(filament.get("id", 0)))
                except (TypeError, ValueError):
                    # a filament with no numeric id does not count
                    continue
            mapping_size = max_filament_id if max_filament_id > 0 else len(filament_list)

        if mapping_size <= 0:
            metadata["ams_mapping"] = []
            return

        ams_mapping: list[str] = ["-1"] * mapping_size
        if isinstance(filament_list, list):
            for filament in filament_list:
                try:
                    filament_id = int(filament.get("id", 0))
                except (TypeError, ValueError):
                    # a filament with no numeric id is skipped
                    continue
                map_index = filament_id - 1
                if 0 <= map_index < len(ams_mapping):
                    ams_mapping[map_index] = str(filament_id)

        metadata["ams_mapping"] = ams_mapping

    file = project_file_id

    if not file.startswith("/"):
        file = f"/{file}"

    filename = project_cache_name(file)
    cache_path = printer_cache_dir(
        printer.config.bpm_cache_path, printer.config.serial_number
    )
    (cache_path / "metadata").mkdir(parents=True, exist_ok=True)
    metadata = cache_path / "metadata" / f"{filename}-{plate_num}.json"
    localfile = cache_path / filename

    if local_file:
        localfile = Path(local_file)

    remote_files = None

    if not metadata.exists() and not local_file:
        metapath = cache_path / "metadata"
        # Match any plate number (single- AND multi-digit). A single-char "?" glob
        # silently missed cached plates >= 10; numeric-filter + sort for determinism.
        matches = sorted(
            p
            for p in metapath.glob(f"{filename}-*.json")
            if re.fullmatch(rf"{re.escape(filename)}-\d+\.json", p.name)
        )
        if matches:
            metadata = matches[0]
            plate_num_match = re.search(
                rf"{re.escape(filename)}-(\d+)\.json", metadata.name
            )
            if plate_num_match:
                plate_num = int(plate_num_match.group(1))
            logger.debug(
                "get_project_info - using fallback metadata file: [%s] plate: [%s]",
                metadata.name,
                plate_num,
            )

    if metadata.exists() and not local_file:
        lmd = None
        rmd = None

        if not project_file_md5:
            remote_files = (
                printer.get_sdcard_3mf_files()
                if not use_cached_list
                else printer.cached_sd_card_3mf_files
            )
            rmd = get_3mf_entry_by_id(remote_files, file)

        with metadata.open("r") as f:
            lmd = json.load(f)

        # A record an older parser wrote is re-parsed once instead of served
        if _metadata_record_is_current(lmd) and (
            (
                lmd
                and "plate_num" in lmd
                and lmd["plate_num"] == plate_num
                and rmd
                and rmd["timestamp"] == lmd["timestamp"]
                and rmd["size"] == lmd["size"]
            )
            or (
                project_file_md5
                and "md5" in lmd
                and lmd["md5"] == project_file_md5.upper()
                and "plate_num" in lmd
                and lmd["plate_num"] == plate_num
            )
        ):
            logger.debug("get_project_info - using cached 3mf metadata for [%s]", file)

            pi = ProjectInfo()

            pi.id = lmd["id"]
            pi.name = lmd["name"]
            pi.plates = lmd.get("plates", [])
            pi.plate_num = plate_num
            pi.md5 = lmd["md5"]
            pi.timestamp = lmd["timestamp"]
            pi.size = lmd["size"]
            pi.metadata = lmd["metadata"]
            _ensure_ams_mapping(pi.metadata)
            _attach_external_spool_trays(pi.metadata)

            return pi

    if not local_file:
        localfile.unlink(missing_ok=True)

    # Clear any stale per-plate caches for this file before re-parsing, so plates
    # removed in a re-slice don't linger. Glob the actual cache files (any plate
    # number) instead of a hardcoded 1..30 range.
    for md in (cache_path / "metadata").glob(f"{filename}-*.json"):
        if re.fullmatch(rf"{re.escape(filename)}-\d+\.json", md.name):
            md.unlink(missing_ok=True)

    if not local_file and printer.sdcard_file_exists(file):
        printer.download_sdcard_file(file, str(localfile))
    elif not local_file:
        raise Exception(f"get_project_info - [{file}] not found in sdcard_3mf_files")

    thumbnail_png = None
    top_view_png = None
    plate_map = None
    slice_info_cfg = None
    project_settings_cfg = ""

    entry = None
    plate_nums = []
    with ZipFile(localfile, "r") as zf:
        all_files = zf.namelist()
        plate_pattern = "Metadata/plate_*.json"
        plate_files = fnmatch.filter(all_files, plate_pattern)
        for plate_file in plate_files:
            num = plate_file.split("/")[-1].split(".")[0].split("_")[-1]
            if num.isnumeric():
                plate_nums.append(int(num))

    if plate_num not in plate_nums:
        num = min(plate_nums) if plate_nums else 1
        logger.debug(
            "get_project_info - requested plate_num [%s] not found in 3mf metadata - defaulting to plate_num [%s]",
            plate_num,
            num,
        )
        plate_num = num

    with ZipFile(localfile, "r") as zf:
        with zf.open("Metadata/slice_info.config") as f:
            slice_info_cfg = ET.fromstring(f.read().decode("utf-8"))

        try:
            with zf.open("Metadata/project_settings.config") as f:
                project_settings_cfg = f.read().decode("utf-8", errors="ignore")
        except KeyError:
            # the file has no project settings
            project_settings_cfg = ""

        ret = None

        for num in plate_nums:
            pi = ProjectInfo()
            try:
                with zf.open(f"Metadata/plate_{num}.json") as f:
                    plate_map = f.read()

                with zf.open(f"Metadata/plate_{num}.png") as f:
                    thumbnail_png = f.read()
                with zf.open(f"Metadata/top_{num}.png") as f:
                    top_view_png = f.read()

                pi.metadata = {}
                pi.metadata["thumbnail"] = (
                    f"data:image/png;base64,{base64.b64encode(thumbnail_png).decode()}"
                )
                pi.metadata["topimg"] = (
                    f"data:image/png;base64,{base64.b64encode(top_view_png).decode()}"
                )

                pi.metadata["map"] = json.loads(plate_map)
                objects = get_nodes_by_plate_id(slice_info_cfg, num, "object")
                idx = 0

                for object in objects:
                    obj_id = object.get("identify_id", None)
                    if obj_id:
                        pi.metadata["map"]["bbox_objects"][idx]["id"] = int(obj_id)
                    else:
                        logger.warning(
                            "get_project_info - Object at index [%s] missing 'identify_id' attribute; skipping id assignment",
                            idx,
                        )
                    idx += 1

                filament_list = []
                filaments = get_nodes_by_plate_id(slice_info_cfg, num, "filament")
                for filament in filaments:
                    id = int(filament.get("id", -1))
                    type = filament.get("type", "")
                    color = filament.get("color", "")
                    filament_list.append({"id": id, "type": type, "color": color})

                if not filament_list:
                    map_ids = pi.metadata["map"].get("filament_ids", [])
                    map_colors = pi.metadata["map"].get("filament_colors", [])

                    ps_types = _extract_list_from_config(
                        project_settings_cfg,
                        "filament_type",
                    )
                    ps_colors = _extract_list_from_config(
                        project_settings_cfg,
                        "filament_colour",
                    )

                    plate_gcode_header = ""
                    try:
                        with zf.open(f"Metadata/plate_{num}.gcode") as f:
                            plate_gcode_header = f.read().decode("utf-8", errors="ignore")
                    except KeyError:
                        # this plate has no gcode in the file
                        plate_gcode_header = ""

                    gcode_types = _extract_list_from_gcode_header(
                        plate_gcode_header,
                        "filament_type",
                    )
                    gcode_colors = _extract_list_from_gcode_header(
                        plate_gcode_header,
                        "filament_colour",
                    )

                    fallback_filament_map: dict[int, dict[str, Any]] = {}

                    for idx, raw_id in enumerate(map_ids):
                        numeric_id = -1
                        if isinstance(raw_id, int):
                            numeric_id = raw_id
                        elif isinstance(raw_id, str) and raw_id.isdigit():
                            numeric_id = int(raw_id)

                        filament_id = numeric_id if numeric_id > 0 else idx + 1

                        filament_type = ""
                        if 0 <= numeric_id < len(ps_types):
                            filament_type = ps_types[numeric_id]
                        elif idx < len(ps_types):
                            filament_type = ps_types[idx]
                        elif 0 <= numeric_id < len(gcode_types):
                            filament_type = gcode_types[numeric_id]
                        elif idx < len(gcode_types):
                            filament_type = gcode_types[idx]

                        color = ""
                        if idx < len(map_colors):
                            color = map_colors[idx]
                        if not color and 0 <= numeric_id < len(ps_colors):
                            color = ps_colors[numeric_id]
                        if not color and idx < len(ps_colors):
                            color = ps_colors[idx]
                        if not color and 0 <= numeric_id < len(gcode_colors):
                            color = gcode_colors[numeric_id]
                        if not color and idx < len(gcode_colors):
                            color = gcode_colors[idx]

                        fallback_filament_map[filament_id] = {
                            "id": filament_id,
                            "type": filament_type,
                            "color": _normalize_hex_color(color),
                        }

                    if not fallback_filament_map and ps_types:
                        for idx, filament_type in enumerate(ps_types):
                            color = ""
                            if idx < len(ps_colors):
                                color = ps_colors[idx]
                            elif idx < len(gcode_colors):
                                color = gcode_colors[idx]

                            fallback_filament_map[idx + 1] = {
                                "id": idx + 1,
                                "type": filament_type,
                                "color": _normalize_hex_color(color),
                            }

                    filament_list = [
                        fallback_filament_map[key]
                        for key in sorted(fallback_filament_map.keys())
                    ]

                pi.metadata["filament"] = filament_list

                filament_maps = []
                filament_extruders: list[int] = []
                slice_info_metadata = get_nodes_by_plate_id(
                    slice_info_cfg, num, "metadata"
                )
                for slice_meta in slice_info_metadata:
                    if slice_meta.get("key", "") == "filament_maps":
                        # `filament_maps` is the slicer's per-filament EXTRUDER
                        # assignment (1 or 2 on H2D), not tray ids, so it is unusable
                        # as an ams_mapping. Keep it as `filament_extruders`, then
                        # rebuild the value below as a filament-id placeholder;
                        # callers resolve real tray ids from the spools loaded on
                        # the printer.
                        filament_maps = slice_meta.get("value", "").split(" ")
                        filament_extruders = _to_int_list(filament_maps)
                        for f in range(0, len(filament_maps)):
                            filament_maps[f] = "-1"
                        break
                if filament_maps:
                    for filament in pi.metadata["filament"]:
                        map_index = filament["id"] - 1
                        if 0 <= map_index < len(filament_maps):
                            filament_maps[map_index] = str(filament["id"])
                    pi.metadata["ams_mapping"] = filament_maps

                pi.metadata["filament_extruders"] = filament_extruders
                pi.metadata["physical_extruder_map"] = _to_int_list(
                    _extract_list_from_gcode_header(
                        _read_gcode_config_block(zf, num), "physical_extruder_map"
                    )
                )

                _ensure_ams_mapping(pi.metadata)

                def _single(key, default=""):
                    vals = _extract_list_from_config(project_settings_cfg, key)
                    return vals[0] if vals else default

                pi.metadata["slicer_settings"] = {
                    "enable_support": _single("enable_support", "0"),
                    "support_type": _single("support_type", "normal"),
                    "brim_type": _single("brim_type", "no_brim"),
                    "brim_width": _single("brim_width", "0"),
                    "raft_layers": _single("raft_layers", "0"),
                    "sparse_infill_density": _single("sparse_infill_density")
                    or _single("infill_density", "15%"),
                    "wall_loops": _single("wall_loops") or _single("perimeters", "2"),
                    "layer_height": _single("layer_height", "0.2"),
                    "initial_layer_height": _single("initial_layer_print_height")
                    or _single("initial_layer_height", "0.2"),
                }

                if entry is None:
                    entry = _sdcard_entry(
                        printer, file, local_file, use_cached_list, remote_files
                    )

                pi.id = entry["id"]
                pi.name = entry["name"]
                pi.plates = plate_nums
                pi.plate_num = num
                pi.size = entry["size"]
                pi.timestamp = entry["timestamp"]
                pi.md5 = get_file_md5(localfile)

                md = cache_path / "metadata" / f"{filename}-{num}.json"
                with md.open("w") as f:
                    logger.debug(
                        "get_project_info - caching 3mf metadata for [%s] plate [%s]",
                        file,
                        num,
                    )
                    json.dump(
                        asdict(pi) | {"record_version": METADATA_RECORD_VERSION},
                        f,
                        indent=4,
                    )

                if pi.plate_num == plate_num:
                    logger.debug(
                        "get_project_info - set return value for [%s] plate [%s]",
                        pi.id,
                        pi.plate_num,
                    )
                    ret = pi

            except KeyError as ke:
                if printer.config.verbose:
                    logger.warning(
                        "get_project_info - Key Error for [%s] plate [%s] - [%s]",
                        file,
                        num,
                        ke,
                    )
                continue

    if not local_file:
        localfile.unlink(missing_ok=True)

    if ret is not None:
        _attach_external_spool_trays(ret.metadata)

    return ret


def get_all_project_info(
    project_file_id: str,
    printer: "BambuPrinter",
    project_file_md5: str | None = None,
    local_file: str = "",
    use_cached_list: bool = False,
    max_plates: int = 30,
) -> list[ProjectInfo]:
    """
    Return one populated `ProjectInfo` per plate in a `.3mf`, ordered by plate number.

    Batch counterpart to `get_project_info`: a single call yields the metadata for
    *every* plate in the file (plate number, thumbnail, filament list, `ams_mapping`,
    etc.), so a caller building a plate picker / AMS-mapping UI no longer needs one
    round-trip per plate.

    This is a thin wrapper over `get_project_info` and adds no parsing cost.  The
    `.3mf` is downloaded and unzipped exactly once (the first lookup), which caches
    every plate's metadata to disk as a side effect; the remaining per-plate lookups
    are served from that cache.

    Plate numbers are NOT assumed to be contiguous or to start at 1.  A `.3mf` may
    contain an arbitrary, sparse set of plates (e.g. just `[10]`, or
    `[1, 5, 6, 7, 8, 12, 15]`) — the user may have deleted plates in the slicer.  The
    actual set is taken from `ProjectInfo.plates` (derived from the zip's
    `Metadata/plate_*.json` entries) and bounded by `max_plates` as a safety ceiling.
    Only plates that genuinely exist are fetched, so no absent-plate probing occurs —
    a blind probe of a missing plate would wipe the metadata cache and force a full
    re-download (see `get_project_info`).

    Parameters
    ----------
    * project_file_id : str - Full SD card path to the `.3mf` (see `get_project_info`).
    * printer : BambuPrinter - The printer whose SD card hosts the file.
    * project_file_md5 : Optional[str] = `None` - Cache-validation md5 (see `get_project_info`).
    * local_file : str = `""` - Parse this local path instead of downloading.
    * use_cached_list : bool = `False` - Reuse the cached SD card file listing.
    * max_plates : int = `30` - Safety ceiling on plate number; plates outside
        `1..max_plates` are ignored.  A `.3mf` is assumed never to exceed this many plates.

    Returns
    -------
    `list[ProjectInfo]` - One entry per existing plate (deduplicated), sorted by
        `plate_num`.  Empty list if the file could not be parsed.

    Examples
    --------
    * `get_all_project_info("/jobs/my_project.3mf", printer)` — every plate's info in one call
    """
    # One lookup parses the .3mf once and reports the actual plate set via
    # ProjectInfo.plates (any sparse arrangement). plate_num=1 is only the parse
    # trigger — get_project_info falls back to the first real plate if 1 is absent,
    # so this does NOT assume plate 1 exists.
    first = get_project_info(
        project_file_id,
        printer,
        project_file_md5,
        plate_num=1,
        local_file=local_file,
        use_cached_list=use_cached_list,
    )
    if first is None:
        return []

    plate_nums = sorted({p for p in first.plates if 1 <= p <= max_plates})

    by_plate: dict[int, ProjectInfo] = {}
    if first.plate_num in plate_nums:
        by_plate[first.plate_num] = first

    for plate in plate_nums:
        if plate in by_plate:
            continue
        info = get_project_info(
            project_file_id,
            printer,
            project_file_md5,
            plate_num=plate,
            use_cached_list=True,
        )
        # get_project_info falls back to another plate when `plate` is absent;
        # keep only a genuine match (and dedupe via the dict).
        if info is not None and info.plate_num == plate:
            by_plate[plate] = info

    return [by_plate[plate] for plate in sorted(by_plate)]
