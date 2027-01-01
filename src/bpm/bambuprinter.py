"""
The main `bambu-printer-manager` class `BambuPrinter` lives here.
"""

import contextlib
import copy
import json
import logging
import math
import re
import ssl
import sys
import threading
import time
from pathlib import Path
from typing import Any

import paho.mqtt.client as mqtt

if sys.version_info >= (3, 13):
    from warnings import deprecated
else:
    from typing_extensions import deprecated

from webcolors import hex_to_name, name_to_hex

from bpm.bambucommands import (
    AMS_CHANGE_FILAMENT,
    AMS_CONTROL,
    AMS_FILAMENT_DRYING,
    AMS_FILAMENT_SETTING,
    AMS_GET_RFID,
    AMS_USER_SETTING,
    ANNOUNCE_PUSH,
    ANNOUNCE_VERSION,
    CHAMBER_LIGHT_TOGGLE,
    CLEAN_PRINT_ERROR_TEMPLATE,
    CLEAN_PRINT_ERROR_UIOP_TEMPLATE,
    EXTRUSION_CALI_GET,
    EXTRUSION_CALI_SEL,
    EXTRUSION_CALI_SET,
    PAUSE_PRINT,
    PRINT_3MF_FILE,
    PRINT_OPTION_COMMAND,
    REFRESH_NOZZLE,
    RENAME_PRINTER,
    RESUME_PRINT,
    SEND_GCODE_TEMPLATE,
    SET_ACCESSORIES,
    SET_ACTIVE_TOOL,
    SET_AIR_FILTRATION,
    SET_CHAMBER_AC_MODE,
    SET_CHAMBER_TEMP_TARGET,
    SET_NOZZLE,
    SKIP_OBJECTS,
    SPEED_PROFILE_TEMPLATE,
    STOP_PRINT,
    XCAM_CONTROL_SET,
)
from bpm.bambuconfig import BambuConfig, has_two_nozzles
from bpm.bambuproject import (
    ActiveJobInfo,
    ProjectInfo,
    cached_project_info,
    cached_project_md5,
    get_3mf_entry_by_name,
    get_project_info,
    job_project_info,
    project_cache_name,
    project_metadata_dir,
)
from bpm.bambuspool import BambuSpool
from bpm.bambustate import BambuState, NozzleFlowType
from bpm.bambutools import (
    AUTO_CALIBRATION_MODELS,
    HMS_ACTION_COMMAND,
    NOZZLE_OFFSET_CALIBRATION_MODELS,
    VIRTUAL_TRAY_DEPUTY_ID,
    VIRTUAL_TRAY_MAIN_ID,
    ActiveTool,
    AMSControlCommand,
    AMSModel,
    AMSUserSetting,
    CalibrationMode,
    DetectorSensitivity,
    HMSAction,
    LoggerName,
    NozzleDiameter,
    NozzleType,
    PlateType,
    PrinterSeries,
    PrintOption,
    ServiceState,
    SpeedLevel,
    build_nozzle_identifier,
    cache_delete,
    cache_read,
    cache_write,
    getPrinterSeriesByModel,
    jsonSerializer,
    make_cache_key,
    nozzle_type_to_telemetry,
    parse_calibration_mode,
    parse_nozzle_type,
    parseAMSInfo,
    parseStage,
    printer_cache_dir,
    resolve_external_spool_trays,
    sortFileTreeAlphabetically,
)
from bpm.ftpsclient.ftpsclient import IoTFTPSClient

logger = logging.getLogger(LoggerName)


class BambuPrinter:
    """
    `BambuPrinter` is the main class within `bambu-printer-manager`
    It is responsible for interacting with and managing your Bambu Lab 3d printer.
    It provides an object oriented abstraction layer between your project and the
    `mqtt` and `ftps` based mechanisms in place for communicating with your printer.
    """

    def __init__(self, config: BambuConfig | None = None):
        """
        Sets up all internal storage attributes for `BambuPrinter`.  It does not configure
        logging; `bpm` logs to the `bpm` logger.

        Parameters
        ----------
        * config : Optional[BambuConfig] = None
            An optional `BambuConfig` instance that provides configuration information
            for the printer connection.  If not provided, a default `BambuConfig` instance
            will be created.
        """
        self._mqtt_client_thread = None
        self._watchdog_thread = None

        self._internalException = None
        # Guards `_printer_state` swaps against command-side edits of the same state, so a
        # cleared refusal cannot come back from a frame parsed at the same moment.
        self._state_lock = threading.RLock()
        self._lastMessageTime = None
        self._recent_update = False

        if config is None:
            config = BambuConfig("", "", "")
        self._config = config
        self._service_state = ServiceState.NO_STATE

        self._client = None
        self._on_update = None

        self._tool_temp_target_time = 0
        self._bed_temp_target_time = 0
        self._chamber_temp_target_time = 0
        self._fan_speed_target_time = 0

        self._light_state = ""
        self._speed_level = 0

        self._printer_state = BambuState()
        self._active_job_info = ActiveJobInfo()

        # The persisted project_file record for the running job (GH #59); see
        # _persist_job_record for why it exists and how it is trusted.
        self._task_id = ""
        self._job_record_sealed = True
        self._job_record_checked = False
        # A project_file frame arrived for the job about to run, so starting it must
        # not reset the project that frame set
        self._project_file_seen = False
        # Reads of the running job's project over the file tunnel: how many were started
        # for this job, and the gcode_state the last one started in
        self._job_tunnel_attempts = 0
        self._job_tunnel_state = ""

        self._sdcard_contents = None
        self._sdcard_3mf_files = None
        # The last .3mf listing that succeeded. A failed listing clears _sdcard_3mf_files
        # but not this; it is the same object, so a delete through bpm reaches both.
        self._last_good_sdcard_3mf_files = None

        self._print_type = ""
        self._skipped_objects = []

        self._nozzle_type = ""
        self._nozzle_diameter = 0.0

        # Saved pressure advance rows from the `extrusion_cali_get` reply, by cali_idx.
        self._extrusion_cali: dict[int, dict] = {}
        self._extrusion_cali_requested_at = 0.0
        self._extrusion_cali_updated_at = 0.0

    # region public methods

    def start_session(self):
        """
        Initiates a connection to the Bambu Lab printer and provides a stateful
        session, with built-in recovery in the event `BambuPrinter`
        becomes disconnected from the machine.

        This method is required to be called before any commands or data
        collection / callbacks can take place with the machine.

        The session runs on daemon threads, so it does not keep the interpreter
        alive. Keep your own thread running for as long as you need the session, and
        call [quit][bpm.bambuprinter.BambuPrinter.quit]() for a clean disconnect.

        Raises `Exception` if `hostname`, `access_code` or `serial_number` is `None` or a
        session is already connected.  A failed connect does not raise: `service_state`
        becomes `QUIT` and `internalException` holds the error.
        """
        logger.debug("start_session - starting session")
        if (
            self.config.hostname is None
            or self.config.access_code is None
            or self.config.serial_number is None
        ):
            raise Exception("hostname, access_code, and serial_number are required")
        if self.client and self.client.is_connected():
            raise Exception("a session is already active")

        def on_connect(client, userdata, flags, reason_code, properties):
            logger.debug("on_connect - session on_connect")
            if self.service_state != ServiceState.PAUSED:
                self.service_state = ServiceState.CONNECTED
                client.subscribe(f"device/{self.config.serial_number}/report")
                logger.debug("on_connect - subscribed to the report topic")

        def on_disconnect(client, userdata, flags, reason_code, properties):
            logger.debug("on_disconnect - session on_disconnect")
            if self._internalException:
                logger.exception("on_disconnect - an internal exception occurred")
                self.service_state = ServiceState.QUIT
                raise self._internalException
            if self.service_state != ServiceState.PAUSED:
                self.service_state = ServiceState.DISCONNECTED

        def on_message(client, userdata, msg):
            if self._lastMessageTime and self._recent_update:
                self._lastMessageTime = time.monotonic()
            self._on_message(msg.payload.decode("utf-8"))

        def loop_forever(printer: BambuPrinter):
            logger.debug("loop_forever - starting mqtt loop_forever")
            try:
                printer.client.loop_forever(retry_first_connection=True)
            except Exception as e:
                logger.exception("loop_forever - an internal exception occurred")
                printer._internalException = e
                if printer.client and printer.client.is_connected():
                    printer.client.disconnect()
            printer.service_state = ServiceState.QUIT

        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)  # type: ignore

        self.client.on_connect = on_connect
        self.client.on_disconnect = on_disconnect
        self.client.on_message = on_message

        self.client.tls_set(tls_version=ssl.PROTOCOL_TLS, cert_reqs=ssl.CERT_NONE)
        self.client.tls_insecure_set(True)
        self.client.reconnect_delay_set(min_delay=1, max_delay=1)

        self.client.username_pw_set(
            self.config.mqtt_username, password=self.config.access_code
        )

        self.client.user_data_set(self.config.mqtt_client_id)
        self.client.connect_timeout = self.config.mqtt_connection_timeout

        try:
            self.client.connect(self.config.hostname, self.config.mqtt_port)
        except Exception as e:
            self._internalException = e
            logger.warning(
                "start_session - unable to connect to printer - reason: [%s]",
                type(e).__name__,
                exc_info=True,
            )
            self.service_state = ServiceState.QUIT
            return

        # A failed earlier attempt left the state at QUIT, and the watchdog exits on QUIT
        # before on_connect can set CONNECTED. Its error is stale too: on_disconnect
        # would raise it on the first ordinary network drop
        self.service_state = ServiceState.NO_STATE
        self._internalException = None

        self._mqtt_client_thread = threading.Thread(
            target=loop_forever, name="bambuprinter-session", args=(self,), daemon=True
        )
        self._mqtt_client_thread.start()

        self._start_watchdog()

    def pause_session(self):
        """
        Pauses the `BambuPrinter` session is it is active.  Under the covers this
        method unsubscribes from the `/report` topic, essentially disabling all
        printer data refreshes.
        """
        if self.service_state != ServiceState.PAUSED:
            self.client.unsubscribe(f"device/{self.config.serial_number}/report")
            logger.debug("pause_session - unsubscribed from the report topic")
            self.service_state = ServiceState.PAUSED

    def resume_session(self):
        """
        Resumes a previously paused session by re-subscribing to the /report topic.

        If the client is not connected or the session is not `PAUSED`, `service_state` is
        set to `QUIT`.
        """
        if (
            self.client
            and self.client.is_connected()
            and self.service_state == ServiceState.PAUSED
        ):
            self.client.subscribe(f"device/{self.config.serial_number}/report")
            logger.debug("resume_session - subscribed to the report topic")
            self._lastMessageTime = time.monotonic()
            self.service_state = ServiceState.CONNECTED
            return
        self.service_state = ServiceState.QUIT

    def quit(self):
        """
        Shuts down all threads.  Your `BambuPrinter` instance should probably be
        considered dead after making this call although you may be able to restart a
        session with [start_session][bpm.bambuprinter.BambuPrinter.start_session]().
        """
        if self._client:
            # always call disconnect as is_connected will return False in case of connection loss w/ retry
            self._client.disconnect()
            logger.debug("quit - mqtt client is now disconnected")
        else:
            logger.debug("quit - mqtt client was already disconnected")

        self._service_state = ServiceState.QUIT
        self._notify_update()

        if self._mqtt_client_thread and self._mqtt_client_thread.is_alive():
            # this will block forever if the client hasn't been disconnected properly
            self._mqtt_client_thread.join()
        if self._watchdog_thread and self._watchdog_thread.is_alive():
            self._watchdog_thread.join()
        logger.debug("quit - all threads have terminated")

    @contextlib.contextmanager
    def ftp_connection(self):
        """
        Open an FTPS connection to the printer's SD card for file management operations.

        Intended to be used as a context manager so the connection is closed
        automatically on exit.  All SD card file operations (`upload_sdcard_file`,
        `download_sdcard_file`, `delete_sdcard_file`, etc.) use this internally.

        Example
        -------
        ```python
        with printer.ftp_connection() as ftps:
            ftps.upload_file("/local/myfile.3mf", "/jobs/myfile.3mf")
        ```
        """
        ftps = None
        try:
            ftps = IoTFTPSClient(
                self._config.hostname,
                990,
                self._config.mqtt_username,
                self._config.access_code,
                ssl_implicit=True,
                timeout=self._config.ftps_connection_timeout,
            )
            yield ftps
        finally:
            if ftps and ftps.ftps_session:
                ftps.disconnect()

    def refresh(self):
        """
        Triggers a full data refresh from the printer (if it is connected).  You should use this
        method sparingly as resorting to it indicates something is not working properly.
        """
        if self.service_state == ServiceState.CONNECTED:
            logger.debug("refresh - publishing ANNOUNCE_VERSION")
            self.client.publish(
                f"device/{self.config.serial_number}/request",
                json.dumps(ANNOUNCE_VERSION),
            )
            logger.debug("refresh - publishing ANNOUNCE_PUSH")
            self.client.publish(
                f"device/{self.config.serial_number}/request",
                json.dumps(ANNOUNCE_PUSH),
            )
            self._request_extrusion_cali(force=True)

    def clean_print_error(self, subtask_id: str = "", print_error: int = 0):
        """
        Clears an active print_error on the printer. Sends a clean_print_error
        command acknowledged by a push_status with print_error reset to 0.

        subtask_id: the subtask_id of the failed job (from ActiveJobInfo). Pass
            empty string to clear without a specific subtask context.
        print_error: the integer error code to clear (e.g. 50348044 for 0x0300400C
            "task was canceled"). Pass 0 to clear any active error.
        """
        import copy

        cmd = copy.deepcopy(CLEAN_PRINT_ERROR_TEMPLATE)
        cmd["print"]["subtask_id"] = subtask_id
        cmd["print"]["print_error"] = print_error
        self.client.publish(
            f"device/{self.config.serial_number}/request",
            json.dumps(cmd),
        )
        logger.debug(
            "clean_print_error - published CLEAN_PRINT_ERROR to subtask_id=[%s] print_error=[%s]",
            subtask_id,
            print_error,
        )

    def clean_print_error_uiop(self, print_error: int = 0):
        """
        Sends the UI dialog-close acknowledgment that BambuStudio sends alongside
        clean_print_error when dismissing an error dialog.

        Without this signal the printer remains in a "waiting for UI acknowledgment"
        state. Any open BambuStudio session will re-raise print_error on every
        push_status until it receives this acknowledgment. Always call this immediately
        after clean_print_error() to ensure the error stays cleared regardless of
        whether BambuStudio is open.

        print_error: the integer error code being cleared (e.g. 50348044 for
            HMS_0300-400C "task was canceled"). Used to populate the "err" field as
            an uppercase 8-character hex string (e.g. "0300400C").

        Source: BambuStudio src/slic3r/GUI/DeviceManager.cpp,
            command_clean_print_error_uiop() (lines 1253–1268).
        """
        import copy

        cmd = copy.deepcopy(CLEAN_PRINT_ERROR_UIOP_TEMPLATE)
        cmd["system"]["err"] = f"{print_error:08X}"
        self.client.publish(
            f"device/{self.config.serial_number}/request",
            json.dumps(cmd),
        )
        logger.debug(
            "clean_print_error_uiop - published uiop dialog-close to err=[%08X]",
            print_error,
        )

    def delete_sdcard_file(self, file: str):
        """
        Delete the specified file on the printer's SDCard.  Returns the cached file tree
        with that file removed (no new listing), or `None` if there is no cached tree.

        Parameters
        ----------
        * file : str - the full path filename to be deleted
        """
        logger.debug("delete_sdcard_file - deleting remote file: [%s]", file)

        with self.ftp_connection() as ftps:
            ftps.delete_file(file)

        # Invalidate all cached plate metadata for this file
        filename = project_cache_name(file)
        metadata_dir = project_metadata_dir(self)
        for cached in (
            metadata_dir.glob(f"{filename}-*.json") if metadata_dir.exists() else []
        ):
            cached.unlink(missing_ok=True)
            logger.debug("delete_sdcard_file - removed cache entry [%s]", cached.name)

        def search_for_and_remove_file(file: str, entry: dict):
            if "children" in entry:
                entry["children"] = list(
                    filter(lambda i: i["id"] != file, entry["children"])
                )
                for child in entry["children"]:
                    search_for_and_remove_file(file, child)

        if self._sdcard_contents:
            search_for_and_remove_file(file, self._sdcard_contents)
        if self._sdcard_3mf_files:
            search_for_and_remove_file(file, self._sdcard_3mf_files)

        logger.debug("delete_sdcard_file - deleted file [%s] from sdcard", file)
        return self._sdcard_contents

    def delete_sdcard_folder(self, path: str):
        """
        Delete the specified folder on the printer's SDCard.  Returns the cached file tree
        with that folder's contents removed (no new listing), or `None` if there is no
        cached tree.

        Parameters
        ----------
        * path : str - the full path to folder to be deleted
        """
        logger.debug("delete_sdcard_folder - deleting remote folder: [%s]", path)

        def delete_all_contents(ftps: IoTFTPSClient, path: str):
            fs = ftps.list_files_ex(path)
            if fs is not None:
                for item in fs:
                    if item.is_dir:
                        delete_all_contents(ftps, item.path)
                    else:
                        ftps.delete_file(item.path)
            ftps.delete_folder(path)

        with self.ftp_connection() as ftps:
            delete_all_contents(ftps, path)

        # Invalidate all cached plate metadata for files under this folder
        prefix = project_cache_name(path)
        metadata_dir = project_metadata_dir(self)
        if metadata_dir.exists():
            for cached in metadata_dir.glob(f"{prefix}-*.json"):
                cached.unlink(missing_ok=True)
                logger.debug(
                    "delete_sdcard_folder - removed cache entry [%s]", cached.name
                )

        def search_for_and_remove_folder(path: str, entry: dict):
            if not path.endswith("/"):
                path = f"{path}/"
            if "children" in entry:
                entry["children"] = list(
                    filter(lambda i: not i["id"].startswith(path), entry["children"])
                )
                for child in entry["children"]:
                    search_for_and_remove_folder(path, child)

        if self._sdcard_contents is not None:
            search_for_and_remove_folder(path, self._sdcard_contents)
        if self._sdcard_3mf_files is not None:
            search_for_and_remove_folder(path, self._sdcard_3mf_files)
        return self._sdcard_contents

    def download_sdcard_file(self, src: str, dest: str):
        """
        Downloads a file from the printer

        Parameters
        ----------
        * src : str - the full path filename on the printer to be downloaded to the host
        * dest : str - the full path filename on the host to store the downloaded file
        """
        logger.debug(
            "download_sdcard_file - downloading file src: [%s] dest: [%s]", src, dest
        )
        with self.ftp_connection() as ftps:
            ftps.download_file(src, dest)

    def get_current_bind_list(self, state: "BambuState") -> list[dict[str, Any]]:
        """
        Build the `manual_ams_bind` list required by the H2D dual-extruder firmware.

        Maps each connected AMS unit to its assigned extruder using the H2D's
        hardware register inversion (RIGHT_EXTRUDER logical index 0 → hardware index 1,
        LEFT_EXTRUDER logical index 1 → hardware index 0).

        When only one AMS unit is connected the firmware still requires a two-entry
        array; a sentinel placeholder entry (Unit ID 1) is appended automatically to
        satisfy that requirement.

        Parameters
        ----------
        * state : BambuState - Current printer state supplying `ams_units` and
            `ams_connected_count`.

        Returns
        -------
        list[dict] - List of dicts with keys `ams_f_bind` (int), `ams_s_bind` (int),
            and `extruder` (int, hardware index).
        """
        bind_list = []

        # 1. Map physical units based on current logical assignments
        for unit in state.ams_units:
            # Hardware register inversion logic
            hw_target = 1 if unit.assigned_to_extruder == ActiveTool.RIGHT_EXTRUDER else 0

            bind_list.append(
                {"ams_f_bind": int(unit.ams_id), "ams_s_bind": 0, "extruder": hw_target}
            )

        # 2. Dual-Extruder Array Completeness Requirement
        # If only one AMS is connected, firmware requires a placeholder for the unused register.
        if state.ams_connected_count == 1 and len(bind_list) == 1:
            existing_assignment = bind_list[0]

            # Determine the unassigned hardware register
            placeholder_hw_target = 0 if existing_assignment["extruder"] == 1 else 1

            # Add sentinel placeholder (Unit ID 1) to complete the dual-path mapping
            bind_list.append(
                {
                    "ams_f_bind": 1,  # Placeholder Unit ID
                    "ams_s_bind": 0,
                    "extruder": placeholder_hw_target,
                }
            )

        return bind_list

    # def set_ams_to_extruder_binding(self, ams: int, extruder: int):
    #     """
    #     sets the current active tool / extruder for machines (H2 series)
    #     that have multiple extruders
    #     """
    #     cmd = copy.deepcopy(SET_AMS_TO_EXTRUDER_BINDING)
    #     extruder0 = cmd["print"]["bind_list"][1]
    #     extruder1 = cmd["print"]["bind_list"][0]

    #     if extruder == 0:
    #         extruder
    #     self.client.publish(
    #         f"device/{self.config.serial_number}/request", json.dumps(cmd)
    #     )
    #     logger.debug(
    #         f"set_active_tool - published SET_AMS_TO_EXTRUDER_BINDING command: [{cmd}]"
    #     )

    def get_sdcard_3mf_files(self):
        """
        Returns a `dict` (json document) of all `.3mf` files on the printer's SD card.

        Usage
        -----
        The return value of this method is very useful for binding to things like a clientside `TreeView`
        """
        logger.debug("get_sdcard_3mf_files - returning sdcard_3mf_files")
        self.get_sdcard_contents()
        return self._sdcard_3mf_files

    def get_sdcard_contents(self):
        """
        Returns a `dict` (json document) of ALL files on the printer's SD card.
        The private class level `_sdcard_contents` attribute is also populated.

        Returns `None` when the listing failed (a timeout, a dropped connection, or a folder
        that could not be listed), and clears the cached trees. An empty card is a `dict`
        whose `children` list is empty, so `None` always means an error and never "no files".
        The same holds for `get_sdcard_3mf_files()`.

        Usage
        -----
        The return value of this method is very useful for binding to things like a clientside `TreeView`
        """

        with self.ftp_connection() as ftps:
            fs = self._get_sftp_files(ftps, "/")
        if fs is None:
            logger.warning("get_sdcard_contents - failed to retrieve files from sdcard")
            self._sdcard_contents = None
            self._sdcard_3mf_files = None
            return None

        self._sdcard_contents = sortFileTreeAlphabetically(fs)

        def search_for_and_remove_all_other_files(mask: str, entry: dict):
            if "children" in entry:
                entry["children"] = [
                    x
                    for x in entry["children"]
                    if x["id"].endswith(mask) or "children" in x
                ]
                for child in entry["children"]:
                    search_for_and_remove_all_other_files(mask, child)

        self._sdcard_3mf_files = json.loads(json.dumps(self._sdcard_contents))
        search_for_and_remove_all_other_files(".3mf", self._sdcard_3mf_files)
        self._last_good_sdcard_3mf_files = self._sdcard_3mf_files

        logger.debug("get_sdcard_contents - retrieved all files from sdcard")
        return fs

    def load_filament(self, slot_id: int, ams_id: int = 0):
        """
        Requests the printer to load filament into the extruder from one AMS slot or an
        external spool holder.

        Parameters
        ----------
        slot_id : int
            The slot within the AMS unit (0-3; 0 for an AMS HT). For an external holder
            pass its tray id here (`254`, or `255` for the right-hand holder of a
            dual-nozzle printer), or pass it as `ams_id` with `slot_id` 0.
        ams_id : int
            The AMS unit (`0`-`3` for AMS / AMS 2 Pro / AMS Lite, `128`+ for AMS HT).

        The command is encoded as Bambu Studio's `command_ams_change_filament` does: `target`
        is the absolute tray id (`ams_id * 4 + slot_id`) for an AMS unit, and the unit id
        itself for an AMS HT or an external holder (whose `ams_id` is 254 or 255, `slot_id` 0).
        `slot_id` 255 with `target` 255 is the unload command, never a load.

        The printer answers with an `ams_change_filament` reply; a refusal (e.g. the AMS
        is drying) appears in `BambuState.hms_errors` as a `command_error` entry.
        """
        if slot_id in (VIRTUAL_TRAY_DEPUTY_ID, VIRTUAL_TRAY_MAIN_ID):
            ams_id, slot_id = slot_id, 0
        tray_id = ams_id * 4 + slot_id if ams_id < 16 else 0

        msg = copy.deepcopy(AMS_CHANGE_FILAMENT)

        msg["print"]["ams_id"] = ams_id
        msg["print"]["target"] = tray_id if tray_id else ams_id
        msg["print"]["slot_id"] = slot_id
        msg["print"]["soft_temp"] = 0
        msg["print"]["tar_temp"] = -1
        msg["print"]["curr_temp"] = -1

        self._clear_command_error("ams_change_filament")
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(msg)
        )
        logger.debug(
            "load_filament - published AMS_CHANGE_FILAMENT - target: [%s], bambu_msg: [%s]",
            msg["print"]["target"],
            msg,
        )

    def make_sdcard_directory(self, dir: str):
        """
        Creates the specified directory on the printer and returns an updated dict of all files on the printer

        Parameters
        ----------
        * dir : str - the full path directory name to be created
        """
        logger.debug("make_sdcard_directory - creating remote directory [%s]", dir)
        with self.ftp_connection() as ftps:
            ftps.mkdir(dir)
        return self.get_sdcard_contents()

    def pause_printing(self):
        """
        Pauses the current print job if one is running.
        """
        self.client.publish(
            f"device/{self.config.serial_number}/request",
            json.dumps(PAUSE_PRINT),
        )
        logger.debug("pause_printing - published PAUSE_PRINT")

    # External spool holders in `ams_mapping`: 254 deputy (left), 255 main (right).
    _EXTERNAL_HOLDERS = (VIRTUAL_TRAY_DEPUTY_ID, VIRTUAL_TRAY_MAIN_ID)

    def print_3mf_file(
        self,
        name: str,
        plate: int,
        bed: PlateType,
        use_ams: bool,
        ams_mapping: str | None = "",
        bedlevel: CalibrationMode | bool | None = True,
        flow: CalibrationMode | bool | None = True,
        timelapse: bool | None = False,
        nozzle_offset: CalibrationMode | bool = CalibrationMode.AUTO,
    ):
        """
        Submits a request to print a `.3mf` file already stored on the printer's SD card.

        `ProjectInfo.metadata["ams_mapping"]` from `get_project_info` is only a
        placeholder in this parameter's SHAPE (filament ids, not tray ids) — the
        3MF stores no slot assignment. Build the real value from the spools
        currently loaded: match each project filament to a loaded spool by type
        and colour, then encode that spool's tray id as in the table below.

        Parameters
        ----------
        * name : str - Full SD card path to the `.3mf` file, including leading `/`
            (e.g. `"/jobs/my_project.3mf"` or `"/jobs/my_project.gcode.3mf"`).
        * plate : int - The 1-indexed plate number from the slicer to print.
            Available plate numbers are in `ProjectInfo.plates`.
        * bed : PlateType - Bed surface type to use (e.g. `PlateType.HOT_PLATE`).
            Pass `PlateType.AUTO` to let the printer decide based on slicer metadata.
        * use_ams : bool - `True` to route filament through the AMS; `False` to print
            from the external spool.  For an external-spool print, leave `ams_mapping`
            empty — `bpm` auto-encodes the firmware-required external mapping (see
            "External spool" below). A list of holders only is sent with `use_ams`
            false, whatever is passed here.
        * ams_mapping : Optional[str] = `""` - JSON array string indexed by filament
            id (index 0 = filament 1) holding each filament's absolute AMS tray ID,
            `-1` for an unused id.  Resolved from the loaded spools (see above);
            `ProjectInfo.metadata["ams_mapping"]` is not a usable source.
            `ams_mapping2` (per-filament `{"ams_id": int, "slot_id": int}` dicts) is
            auto-generated from this value for firmware compatibility.
            Pass `""` or `None` with `use_ams=False` for an external-spool print.
            `254` or `255` may stand in the list for an external spool. The flat list
            then holds `-1` there, and `ams_mapping2` names the holder.
        * bedlevel : CalibrationMode | bool = `True` - Level the bed before printing.
        * flow : CalibrationMode | bool = `True` - Run flow dynamics calibration before printing.
        * timelapse : Optional[bool] = `False` - Record a timelapse during printing.
        * nozzle_offset : CalibrationMode | bool = `CalibrationMode.AUTO` - Measure the offset
            between the two nozzles before printing.  Not sent to a model outside
            `NOZZLE_OFFSET_CALIBRATION_MODELS`.  Pass `CalibrationMode.OFF` to keep the values
            of a high-precision nozzle offset calibration run from the printer's screen.

        The three calibrations take `CalibrationMode.OFF`, `ON` or `AUTO` (a quick check that
        skips the calibration when it is not needed); `True` is `ON` and `False` or `None` is
        `OFF`.  `bedlevel` and `flow` accept `AUTO` only on `AUTO_CALIBRATION_MODELS`; another
        model has no such check, so `AUTO` runs the calibration there.  A value that is none of
        these raises `ValueError` and nothing is sent.

        The command carries the file's `md5` when `bpm` has its metadata cached (see
        `cached_project_md5`), and `""` otherwise.  The printer echoes it, so the job
        start reads the cached metadata without an FTPS listing.

        Examples
        --------
        * `print_3mf_file("/jobs/my_project.3mf", 1, PlateType.HOT_PLATE, False, "")` — AMS disabled
        * `print_3mf_file("/jobs/my_project.gcode.3mf", 1, PlateType.HOT_PLATE, True, "[0,1,2]")` — 3 filaments from AMS trays 1–3

        AMS Mapping Encoding
        --------------------
        The `ams_mapping` string is a JSON integer array.  Each element is an absolute
        **tray ID** whose encoding depends on the AMS unit type:

        | AMS type                        | Formula                     | Range   |
        |---------------------------------|-----------------------------|---------|
        | Standard 4-slot (AMS 2 / LITE / N3F) | `ams_id * 4 + slot_id` | 0–103   |
        | Single-slot (N3S / AMS HT)      | `ams_id` (starts at 128)    | 128–135 |
        | External spool                  | `254` left, `255` right — see below | —       |
        | Unmapped / no AMS               | `-1`                        | —       |

        | ams_mapping    | Meaning                                            |
        |----------------|----------------------------------------------------|
        | `"[0]"`        | 1 filament → AMS 0 slot 0                          |
        | `"[0,1,4]"`    | 3 filaments → AMS 0 slots 0–1, AMS 1 slot 0        |
        | `"[0,-1,5]"`   | 3 filaments → AMS 0 slot 0, unmapped, AMS 1 slot 1 |
        | `"[0,1,2,3]"`  | 4 filaments → all 4 slots of AMS 0                 |
        | `"[0,4,128]"`  | 3 filaments → AMS 0 slot 0, AMS 1 slot 0, AMS HT   |
        | `"[128,-1,-1,255]"` | 4 filaments → AMS HT, unused, unused, right holder (dual-nozzle) |

        The `.3mf` does not store this array.  Build it from the loaded spools;
        `ProjectInfo.metadata["ams_mapping"]` is only a placeholder of the same shape.

        See BambuStudio `DevMapping.cpp` / `DeviceManager.cpp` for the encoding logic.
        See OpenBambuAPI spec: <https://github.com/Doridian/OpenBambuAPI/blob/main/mqtt.md#ams-mapping-configuration-ams_mapping>

        External spool
        --------------
        To print from an external spool pass `use_ams=False` and leave `ams_mapping`
        empty.  `bpm` builds the rest, so callers never handle tray ids for it.

        A list may also name a holder, `254` or `255`, beside AMS trays, as BambuStudio
        does for a mixed job. The flat `ams_mapping` then holds `-1` there, and
        `ams_mapping2` names the holder. On a printer with two nozzles the holder must be
        the one of that filament's own nozzle, or `ValueError` is raised and nothing is
        sent. A list of holders only is sent with `use_ams` false. The empty list with
        `use_ams=False` still lets `bpm` derive everything.

        The slicer-file `254` external-spool encoding is not used in the runtime
        `project_file` command.  The reporter of issue #55 found that current firmware
        raises HMS `07FF_8012` "Failed to get AMS mapping table" for a raw `254`/`255`
        (or an omitted) flat `ams_mapping`; that has not been reproduced here.  What
        BambuStudio sends, and what `bpm` sends, is a flat `ams_mapping` of `-1` per
        filament with the external feed named only in `ams_mapping2`.  This is
        selected by `has_two_nozzles`: the printer's telemetry, or its model when no
        status report has arrived yet.

        * Single-nozzle printers (everything else, including the single-nozzle H2S)
          send `ams_mapping=[-1]` and `ams_mapping2=[{"ams_id": 255, "slot_id": 0}]`.
        * Dual-nozzle printers (H2D, H2D Pro, H2C, X2D) send arrays sized to the
          plate's filament count, exactly as BambuStudio does.  Each used filament
          gets the holder of its own extruder, `255` for the main (right) extruder
          or `254` for the deputy (left) one, and every other entry is
          `{"ams_id": 255, "slot_id": 255}`.  The slicer fixes each filament's
          extruder, so the holder is derived from the `.3mf`'s `filament_maps` and
          the plate gcode's `physical_extruder_map`, never chosen by the caller.
          `ValueError` is raised when the plate lacks either, rather than guessing a
          side.  Several filaments on one extruder share its holder and log a
          warning, as BambuStudio warns.

        A dual-nozzle external-spool print reads the plate's metadata before it
        publishes, from the cache or by downloading the `.3mf` from the SD card, so it
        can also raise the library's generic `Exception` when the file is not on the
        SD card.

        H2-family field typing
        ----------------------
        H2-family firmware (`PrinterSeries.H2`: H2S, H2D, H2D Pro, H2C, and
        `PrinterSeries.X2`: X2D) expects
        `bed_leveling`, `flow_cali`, `layer_inspect`, and `vibration_cali` as integer
        `0`/`1`; other families accept JSON booleans.  `use_ams` and `timelapse`
        remain booleans on all models.

        `AUTO_CALIBRATION_MODELS` also get the three-way choice in `auto_bed_leveling` and
        `extrude_cali_flag`.  As Bambu Studio does, `bed_leveling` and `flow_cali` are then
        true only for `ON`.
        """
        bedlevel, flow, nozzle_offset = (
            parse_calibration_mode(False if mode is None else mode)
            for mode in (bedlevel, flow, nozzle_offset)
        )
        model = self.config.printer_model
        _3mf_file = f"{name}"
        _plate_num = int(plate)

        cmd = copy.deepcopy(PRINT_3MF_FILE)

        subtask = name[name.rindex("/") + 1 : :] if "/" in name else name
        subtask = (
            subtask[::-1].replace(".3mf"[::-1], "", 1)[::-1]
            if subtask.endswith(".3mf")
            else subtask
        )
        subtask = (
            subtask[::-1].replace(".gcode"[::-1], "", 1)[::-1]
            if subtask.endswith(".gcode")
            else subtask
        )

        cmd["print"]["file"] = _3mf_file

        # The printers Bambu Studio gives `ftp_folder` "sdcard/": A1, A1 mini, A2L, P1P, P1S
        if getPrinterSeriesByModel(self.config.printer_model) in (
            PrinterSeries.A1,
            PrinterSeries.A2,
            PrinterSeries.P1,
        ):
            cmd["print"]["url"] = f"file:///sdcard{_3mf_file}"
        else:
            cmd["print"]["url"] = f"ftp://{_3mf_file}"

        cmd["print"]["subtask_name"] = subtask
        cmd["print"]["bed_type"] = bed.name.lower()
        cmd["print"]["param"] = cmd["print"]["param"].replace("#", str(_plate_num))
        cmd["print"]["use_ams"] = use_ams
        # The printer echoes this md5 back, and the job start then finds the cached
        # metadata by md5 alone. Without it the job start needs an FTPS listing, which
        # fails often around an upload. Empty when nothing usable is cached.
        cmd["print"]["md5"] = cached_project_md5(self, _3mf_file, _plate_num)

        def decode_ams_mapping_entry(tray_id: int) -> tuple[int, int]:
            if tray_id < 0:
                return 255, 255

            if tray_id in (254, 255):
                return tray_id, 0

            # Legacy HT shorthand from some clients: 128..253 => ams_id, slot 0
            if 128 <= tray_id <= 253:
                return tray_id, 0

            # Standard protocol tray IDs (including normalized HT values like 512)
            return tray_id // 4, tray_id % 4

        # Parse ams_mapping JSON array. Values are absolute tray IDs from BambuStudio/OrcaSlicer:
        # 0-103 for 4-slot units, 128-135 for 1-slot units, -1 for unmapped.
        # See: https://github.com/bambulab/BambuStudio/blob/main/src/slic3r/GUI/DeviceCore/DevMapping.cpp
        if ams_mapping and len(ams_mapping) > 0:
            parsed_ams_mapping = [int(x) for x in json.loads(ams_mapping)]
            two_nozzles = has_two_nozzles(self.config)
            if not two_nozzles:
                # A single-nozzle printer has one holder, 255, whichever the list names.
                parsed_ams_mapping = [
                    VIRTUAL_TRAY_MAIN_ID if t == VIRTUAL_TRAY_DEPUTY_ID else t
                    for t in parsed_ams_mapping
                ]
            holders = [t for t in parsed_ams_mapping if t in self._EXTERNAL_HOLDERS]
            if holders:
                # An external holder is sent as BambuStudio sends it: `-1` in the flat
                # list, the holder itself in `ams_mapping2`. A list of holders only
                # prints without the AMS.
                if two_nozzles:
                    trays = self._resolve_external_spool_trays(_3mf_file, _plate_num)
                    self._check_holders_match(parsed_ams_mapping, trays)
                self._warn_shared_external_spool(holders, _3mf_file, _plate_num)
                if all(
                    t == -1 or t in self._EXTERNAL_HOLDERS for t in parsed_ams_mapping
                ):
                    cmd["print"]["use_ams"] = False

            parsed_ams_mapping2 = []
            for tray_id in parsed_ams_mapping:
                ams_id, slot_id = decode_ams_mapping_entry(tray_id)
                parsed_ams_mapping2.append({"ams_id": ams_id, "slot_id": slot_id})

            cmd["print"]["ams_mapping"] = [
                -1 if t in self._EXTERNAL_HOLDERS else t for t in parsed_ams_mapping
            ]
            cmd["print"]["ams_mapping2"] = parsed_ams_mapping2
        elif not use_ams:
            # External spool / no-AMS print. The #55 reporter saw HMS 07FF_8012
            # "Failed to get AMS mapping table" for a raw 254/255 or an omitted flat
            # mapping (not reproduced here). BambuStudio's runtime project_file command
            # differs from the slicer-file encoding: the flat array is -1 per filament,
            # and the external feed is named only in `ams_mapping2` via `ams_id`.
            # Not the firmware family: H2S shares the H2 series with H2D but is
            # single-nozzle.
            if has_two_nozzles(self.config):
                # A dual-nozzle plate names the holder of each filament's own
                # extruder, in arrays sized to the plate's filament count, exactly
                # as BambuStudio sends them (255 right/main, 254 left/deputy).
                trays = self._resolve_external_spool_trays(_3mf_file, _plate_num)
                self._warn_shared_external_spool(
                    [tray for tray in trays if tray != -1], _3mf_file, _plate_num
                )
                cmd["print"]["ams_mapping"] = [-1] * len(trays)
                cmd["print"]["ams_mapping2"] = [
                    {"ams_id": tray, "slot_id": 0}
                    if tray != -1
                    else {"ams_id": VIRTUAL_TRAY_MAIN_ID, "slot_id": 255}
                    for tray in trays
                ]
            else:
                cmd["print"]["ams_mapping"] = [-1]
                cmd["print"]["ams_mapping2"] = [
                    {"ams_id": VIRTUAL_TRAY_MAIN_ID, "slot_id": 0}
                ]

        if model in AUTO_CALIBRATION_MODELS:
            cmd["print"]["bed_leveling"] = bedlevel == CalibrationMode.ON
            cmd["print"]["flow_cali"] = flow == CalibrationMode.ON
            cmd["print"]["auto_bed_leveling"] = int(bedlevel)
            cmd["print"]["extrude_cali_flag"] = int(flow)
        else:
            cmd["print"]["bed_leveling"] = bedlevel != CalibrationMode.OFF
            cmd["print"]["flow_cali"] = flow != CalibrationMode.OFF
        if model in NOZZLE_OFFSET_CALIBRATION_MODELS:
            cmd["print"]["nozzle_offset_cali"] = int(nozzle_offset)
        cmd["print"]["timelapse"] = timelapse

        # H2-family firmware (H2D, H2D Pro, H2C, X2D, and single-nozzle H2S) expects
        # the calibration/inspection flags as integer 0/1, not JSON booleans; other
        # families accept booleans. use_ams and timelapse stay boolean on all models.
        if getPrinterSeriesByModel(self.config.printer_model) in (
            PrinterSeries.H2,
            PrinterSeries.X2,
        ):
            for _field in (
                "bed_leveling",
                "flow_cali",
                "layer_inspect",
                "vibration_cali",
            ):
                cmd["print"][_field] = int(bool(cmd["print"][_field]))

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug("print_3mf_file - published PRINT_3MF_FILE print_command: [%s]", cmd)

    def refresh_nozzles(self):
        """
        Requests the printer to push back current nozzle state.
        Used for multi-extruder models (H2D, H2D Pro) where nozzles are manually swapped.
        """
        cmd = copy.deepcopy(REFRESH_NOZZLE)

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug("refresh_nozzles - published REFRESH_NOZZLE bambu_msg: [%s]", cmd)

    def refresh_spool_rfid(self, slot_id: int, ams_id: int = 0):
        """
        Request the printer to re-read the RFID tag for the specified AMS slot.

        Only RFID-equipped Bambu Lab spools carry tag data.  The printer will push
        an updated telemetry message containing the spool details after scanning.

        Parameters
        ----------
        * slot_id : int - The slot within the AMS unit to scan (0–3 for standard AMS).
        * ams_id : int = 0 - The AMS unit containing the slot (default is 0).
        """
        cmd = copy.deepcopy(AMS_GET_RFID)
        cmd["print"]["ams_id"] = ams_id
        cmd["print"]["slot_id"] = slot_id

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug("refresh_spool_rfid - published AMS_GET_RFID command: [%s]", cmd)

    def rename_printer(self, new_name: str):
        """
        Rename the printer to the specified new name.
        """
        cmd = copy.deepcopy(RENAME_PRINTER)
        cmd["update"]["name"] = new_name

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug("rename_printerq - published RENAME_PRINTER command: [%s]", cmd)

    def rename_sdcard_file(self, src: str, dest: str):
        """
        Renames the specified file on the printer and returns an updated dict of all files on the printer

        Parameters
        ----------
        * src : str - the full path name to be renamed
        * dest : str - the full path name to be renamed to
        """
        logger.debug("rename_sdcard_file - renaming printer file [%s] to [%s]", src, dest)
        with self.ftp_connection() as ftps:
            ftps.move_file(src, dest)
        return self.get_sdcard_contents()

    def resume_printing(self):
        """
        Resumes the current print job if one is paused.
        """
        self.client.publish(
            f"device/{self.config.serial_number}/request",
            json.dumps(RESUME_PRINT),
        )
        logger.debug("resume_printing - published RESUME_PRINT")

    def sdcard_file_exists(self, path: str) -> bool:
        """
        Checks to see if a file exists on the printer at the `path` specified

        Parameters
        ----------
        * path : str - the full path name to check
        """
        logger.debug("sdcard_file_exists - checking if printer file [%s] exists", path)
        with self.ftp_connection() as ftps:
            return ftps.fexists(path)

    def read_extrusion_calibrations(self, timeout: float = 5.0) -> list[dict]:
        """
        Reads the printer's saved pressure advance (K) table. Sends the read-only
        `extrusion_cali_get` query and waits for the reply. Changes nothing on the printer.

        Parameters
        ----------
        timeout : float - seconds to wait for the reply, defaults to 5.0

        Returns
        -------
        The saved rows as the printer reports them, ordered by `cali_idx`. Each row has
        `cali_idx`, `extruder_id`, `filament_id`, `k_value`, `name`, `nozzle_diameter` and
        `nozzle_id`. With two nozzle sizes the call returns after the first reply, so the
        other size's rows may be missing or old; with one size an empty list means the
        printer has no saved rows.

        Raises
        ------
        ConnectionError when the session is not connected or no nozzle size is known yet.
        TimeoutError when the printer does not answer in time.
        """
        if self.service_state != ServiceState.CONNECTED:
            raise ConnectionError("printer session is not connected")
        if not self._extrusion_cali_diameters():
            raise ConnectionError("nozzle size is not known yet")
        asked_at = time.monotonic()
        self._request_extrusion_cali(force=True)
        deadline = asked_at + timeout
        while self._extrusion_cali_updated_at < asked_at:
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"no extrusion_cali_get reply within {timeout:g} seconds"
                )
            time.sleep(0.05)
        return [
            copy.deepcopy(self._extrusion_cali[i]) for i in sorted(self._extrusion_cali)
        ]

    def _extrusion_cali_diameters(self) -> list[str]:
        """Nozzle sizes to ask the saved K table for, as the printer spells them ("0.6")."""
        sizes = [e.nozzle.diameter_mm for e in self._printer_state.extruders]
        sizes.append(self._nozzle_diameter)
        found: list[str] = []
        for size in sizes:
            try:
                value = float(size)
            except (TypeError, ValueError):
                # a size that is not a number is not a nozzle diameter
                continue
            text = f"{value:.1f}"
            if value > 0 and text not in found:
                found.append(text)
        return found

    def _request_extrusion_cali(self, force: bool = False):
        """
        Asks the printer for its saved pressure advance (K) rows. A read: the printer answers
        with `extrusion_cali_get` and changes nothing. Sent at most once per 30 seconds
        unless forced, and only while connected with a known nozzle size.
        """
        if self.service_state != ServiceState.CONNECTED:
            return
        now = time.monotonic()
        if (
            not force
            and self._extrusion_cali_requested_at
            and now - self._extrusion_cali_requested_at < 30.0
        ):
            return
        diameters = self._extrusion_cali_diameters()
        if not diameters:
            return
        self._extrusion_cali_requested_at = now
        for diameter in diameters:
            cmd = copy.deepcopy(EXTRUSION_CALI_GET)
            cmd["print"]["nozzle_diameter"] = diameter
            self.client.publish(
                f"device/{self.config.serial_number}/request", json.dumps(cmd)
            )
            logger.debug(
                "_request_extrusion_cali - published EXTRUSION_CALI_GET cmd: [%s]", cmd
            )

    def _is_ams_lite(self, ams: dict) -> bool:
        """True when a reported unit is an AMS Lite, which cannot measure its filament.

        Trays are read before `BambuState.fromJson`, so on a unit's first report the
        model is only in its `info`. After that the stored model answers."""
        ams_id = int(ams.get("id", -1))
        model = next(
            (u.model for u in self._printer_state.ams_units if u.ams_id == ams_id),
            AMSModel.UNKNOWN,
        )
        if model == AMSModel.UNKNOWN and "info" in ams:
            model = parseAMSInfo(ams["info"])["ams_type"]
        return model == AMSModel.AMS_LITE

    def _tray_k(self, tray: dict) -> float | None:
        """K for one tray: its own `k` when reported, else its saved row, else None."""
        try:
            if "k" in tray:
                return float(tray["k"])
            row = self._extrusion_cali.get(int(tray.get("cali_idx", -1)))
            return float(row["k_value"]) if row else None
        except (TypeError, ValueError, KeyError):
            # a tray with no usable K value has none
            return None

    def _on_extrusion_cali(self, status: dict):
        """Keeps an `extrusion_cali_get` reply and fills K on the spools that use its rows."""
        diameter = str(status.get("nozzle_diameter", ""))
        rows = {
            idx: row
            for idx, row in self._extrusion_cali.items()
            if str(row.get("nozzle_diameter", "")) != diameter
        }
        for row in status.get("filaments") or []:
            try:
                rows[int(row["cali_idx"])] = row
            except (TypeError, ValueError, KeyError) as exc:
                logger.debug(
                    "_on_extrusion_cali - skipped a calibration row that could not be read: %s",
                    type(exc).__name__,
                )
                continue
        self._extrusion_cali = rows
        self._extrusion_cali_updated_at = time.monotonic()
        for spool in self._printer_state.spools:
            row = rows.get(spool.cali_idx)
            if row is not None:
                try:
                    spool.k = float(row["k_value"])
                except (TypeError, ValueError, KeyError) as exc:
                    logger.debug(
                        "_on_extrusion_cali - a calibration row held no usable k_value: %s",
                        type(exc).__name__,
                    )
                    pass

    def _sync_extrusion_cali(self):
        """Asks for the saved K table when a spool names a row that has not been read."""
        if any(
            s.cali_idx >= 0 and s.cali_idx not in self._extrusion_cali
            for s in self._printer_state.spools
        ):
            self._request_extrusion_cali()

    def select_extrusion_calibration_profile(self, tray_id: int, cali_idx: int = -1):
        """
        Sets the k factor profile for the specified tray.

        Parameters
        ----------
        tray_id : int - Absolute tray ID: `ams_id * 4 + slot_id`, `ams_id` (128 and up) for
            an AMS HT, or `254` / `255` for an external holder.
        cali_idx : calibration index , optional, defaults to -1 (the default profile)
        """
        cmd = copy.deepcopy(EXTRUSION_CALI_SEL)

        ams_id = math.floor(tray_id / 4)
        slot_id = tray_id % 4
        if tray_id >= 128:
            # an AMS HT (128 and up) and an external holder are units of one tray
            ams_id = tray_id
            slot_id = 0

        cmd["print"]["ams_id"] = ams_id
        cmd["print"]["tray_id"] = tray_id
        cmd["print"]["slot_id"] = slot_id
        cmd["print"]["cali_idx"] = cali_idx

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug(
            "select_extrusion_calibration_profile - published EXTRUSION_CALI_SEL cmd: [%s]",
            cmd,
        )

    def send_ams_control_command(
        self, ams_control_cmd: AMSControlCommand, resume_print: bool = True
    ):
        """
        Send an `ams_control` command: pause, resume, reset, done or abort.

        `DONE` tells a waiting load the filament is extruded, and `ABORT` cancels a
        running load or unload. By default `AMSControlCommand.RESUME` also calls
        `resume_printing()` to restart a paused print job.

        Parameters
        ----------
        * ams_control_cmd : AMSControlCommand - The control command to send.
        * resume_print : bool - With `RESUME`, also resume the print (default True).
            Bambu Studio's load dialog buttons send only the `ams_control`, so
            `send_hms_action` passes False.
        """
        ams_cmd = ams_control_cmd.name.lower()
        cmd = copy.deepcopy(AMS_CONTROL)
        cmd["print"]["param"] = ams_cmd

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug("send_ams_control_commandpublished AMS_CONTROL bambu_msg: [%s]", cmd)

        # trigger resume print for good measure
        if ams_control_cmd == AMSControlCommand.RESUME and resume_print:
            self.resume_printing()

    def send_hms_action(self, action: HMSAction | int) -> bool:
        """
        Press a printer prompt's button, sending what Bambu Studio sends for it.

        The buttons for the current `print_error` are the `actions` of its
        `device_error` entry in `hms_errors` (`bambutools.hmsActions`). `resume`,
        `done` and `abort` go out as `ams_control` alone, `clean_print_error` clears
        the current `print_error`, and `assistant` and `close` send nothing.

        Parameters
        ----------
        * action : HMSAction | int - the button id.

        Returns True when a command was published, False for a button that sends
        nothing. Raises `ValueError` for an id bpm cannot send.
        """
        command = HMS_ACTION_COMMAND.get(HMSAction(action), "")
        if command in ("resume", "done", "abort"):
            self.send_ams_control_command(
                AMSControlCommand[command.upper()], resume_print=False
            )
            return True
        if command == "clean_print_error":
            self.clean_print_error(print_error=self.printer_state.print_error)
            return True
        if command in ("assistant", "close"):
            return False
        raise ValueError(f"send_hms_action - bpm cannot send button [{action}]")

    def send_anything(self, anything: str):
        """
        Publish an arbitrary JSON string directly to the printer's MQTT request topic.

        Intended for advanced use / debugging — bypasses all validation and command
        abstraction.  The string is parsed then re-serialised before publishing, so
        it must be valid JSON.

        Parameters
        ----------
        * anything : str - A valid JSON string to publish.
        """
        self.client.publish(
            f"device/{self.config.serial_number}/request",
            json.dumps(json.loads(anything)),
        )
        logger.debug(
            "send_anything - published a message of %d characters", len(anything)
        )

    def send_gcode(self, gcode: str):
        """
        Submit one, or more, gcode commands to the printer.  To submit multiple gcode commands, separate them with a newline (\\n) character.

        Parameters
        ----------
        gcode : str

        Examples
        --------
        * `send_gcode("G91\\nG0 X0\\nG0 X50")` - queues 3 gcode commands on the printer for processing
        * `send_gcode("G28")` - queues 1 gcode command on the printer for processing
        """
        cmd = copy.deepcopy(SEND_GCODE_TEMPLATE)
        cmd["print"]["param"] = f"{gcode} \n"
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug("send_gcode - published SEND_GCODE_TEMPLATE gcode: [%s]", gcode)

    def set_active_tool(self, id: int):
        """
        Set the active extruder on multi-tool machines (H2D / H2D Pro).

        Sends a `SET_ACTIVE_TOOL` command that switches which extruder the printer
        uses for subsequent moves and extrusions.

        Parameters
        ----------
        * id : int - The extruder index to activate (`0` = right extruder, `1` = left extruder
            on H2D; see `ActiveTool` enum for named constants).
        """
        cmd = copy.deepcopy(SET_ACTIVE_TOOL)
        cmd["print"]["extruder_index"] = id
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug("set_active_tool - published SET_ACTIVE_TOOL command: [%s]", cmd)

    def set_airprinting_detector(
        self, enabled: bool, sensitivity: DetectorSensitivity = DetectorSensitivity.MEDIUM
    ):
        """
        Enable or disable the air-printing / no-extrusion detector (X-Cam AI vision).

        When triggered, the printer halts the print because the nozzle is detected to
        be extruding into open air rather than onto the bed or model.  State is persisted
        to `config.airprinting_detector` and `config.airprinting_detector_sensitivity`.

        Parameters
        ----------
        * enabled : bool - `True` to enable the detector, `False` to disable it.
        * sensitivity : DetectorSensitivity = `DetectorSensitivity.MEDIUM` - Detection threshold.
        """
        cmd = copy.deepcopy(XCAM_CONTROL_SET)
        cmd["xcam"]["module_name"] = "airprint_detector"
        cmd["xcam"]["control"] = enabled
        cmd["xcam"]["enable"] = enabled
        cmd["xcam"]["print_halt"] = True
        cmd["xcam"]["halt_print_sensitivity"] = sensitivity.value

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )

        self.config.airprinting_detector = enabled
        self.config.airprinting_detector_sensitivity = sensitivity.value

        logger.debug(
            "set_airprinting_detector - published XCAM_CONTROL_SET bambu_msg: [%s]", cmd
        )

    def set_ams_user_setting(
        self, setting: AMSUserSetting, enabled: bool, ams_id: int = 0
    ):
        """
        Enable or disable one of the `AMSUserSetting` options on the specified AMS unit.

        The three settings — `CALIBRATE_REMAIN_FLAG`, `STARTUP_READ_OPTION`, and
        `TRAY_READ_OPTION` — are all sent together in a single command, with only
        `setting` toggled to the new value.  The corresponding `BambuConfig` attribute
        is also updated.

        Parameters
        ----------
        * setting : AMSUserSetting - The AMS user setting to change.
        * enabled : bool - `True` to enable the setting, `False` to disable it.
        * ams_id : int = 0 - The AMS unit to target (default is 0).
        """
        cmd = copy.deepcopy(AMS_USER_SETTING)
        cmd["print"]["ams_id"] = ams_id
        cmd["print"][AMSUserSetting.CALIBRATE_REMAIN_FLAG.name.lower()] = (
            self.config.calibrate_remain_flag
        )
        cmd["print"][AMSUserSetting.STARTUP_READ_OPTION.name.lower()] = (
            self.config.startup_read_option
        )
        cmd["print"][AMSUserSetting.TRAY_READ_OPTION.name.lower()] = (
            self.config.tray_read_option
        )

        cmd["print"][setting.name.lower()] = enabled

        if setting == AMSUserSetting.STARTUP_READ_OPTION:
            self.config.startup_read_option = enabled
        elif setting == AMSUserSetting.TRAY_READ_OPTION:
            self.config.tray_read_option = enabled
        elif setting == AMSUserSetting.CALIBRATE_REMAIN_FLAG:
            self.config.calibrate_remain_flag = enabled

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug(
            "set_ams_user_setting - published AMS_USER_SETTING bambu_msg: [%s]", cmd
        )

    def set_aux_fan_speed_target_percent(self, value: int):
        """
        sets the aux (chamber recirculation) fan speed target represented in percent

        Parameters
        ----------
        * value : int - The target speed in percent
        """
        if value < 0:
            value = 0
        self._printer_state.climate.zone_aux_percent = value
        speed = round(value * 2.55, 0)
        gcode = copy.deepcopy(SEND_GCODE_TEMPLATE)
        gcode["print"]["param"] = f"M106 P2 S{speed}\n"
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(gcode)
        )
        logger.debug(
            "set_aux_fan_speed_target_percent - published SEND_GCODE_TEMPLATE command: [%s]",
            gcode,
        )
        # self._fan_speed_target_time = round(time.time())

    def set_bed_temp_target(self, value: int):
        """
        Sets the bed temperature target.

        Parameters
        ----------
        * value : int - The target bed temperature.
        """
        if value < 0:
            value = 0
        gcode = copy.deepcopy(SEND_GCODE_TEMPLATE)
        gcode["print"]["param"] = f"M140 S{value}\n"
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(gcode)
        )
        logger.debug(
            "set_bed_temp_target - published SEND_GCODE_TEMPLATE command: [%s]", gcode
        )
        self._bed_temp_target_time = round(time.time())

    def set_buildplate_marker_detector(self, enabled: bool):
        """
        Enable or disable the buildplate marker detector (X-Cam AI vision).

        When enabled, the printer's camera checks for the calibration marker on the
        build plate before starting a print.  The state is also written to
        `config.buildplate_marker_detector`.

        Parameters
        ----------
        * enabled : bool - `True` to enable the detector, `False` to disable it.
        """
        cmd = copy.deepcopy(XCAM_CONTROL_SET)
        cmd["xcam"]["module_name"] = "buildplate_marker_detector"
        cmd["xcam"]["control"] = enabled
        cmd["xcam"]["enable"] = enabled

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )

        self.config.buildplate_marker_detector = enabled

        logger.debug(
            "set_buildplate_marker_detector - published XCAM_CONTROL_SET bambu_msg: [%s]",
            cmd,
        )

    def set_chamber_temp(self, value: float):
        """
        for printers that do not have managed chambers, this enables you to inject
        a chamber temperature value from an external source

        Parameters
        ----------
        * value : float - The chamber temperature.
        """
        self._printer_state.climate.chamber_temp = value

    def set_exhaust_fan_speed(self, value: int):
        """
        for printers whose exhaust fan is external, injects its speed in percent
        from an external source. Publishes nothing.

        Parameters
        ----------
        * value : int - The exhaust fan speed in percent.
        """
        self._printer_state.climate.exhaust_fan_speed_percent = int(value)
        self._printer_state.climate.zone_exhaust_percent = int(value)

    def set_chamber_temp_target(self, value: int, temper_check: bool = True):
        """
        set chamber temperature target if printer supports it, otherwise just
        store the value

        On such a printer it also sets the air duct mode: cooling below 40 °C, heating at
        40 °C and above.

        Parameters
        ----------
        * value : int - The target chamber temperature.
        * temper_check : OPTIONAL bool - perform a temperature check?
        """
        if self.config.capabilities.has_chamber_temp:
            cmd = copy.deepcopy(SET_CHAMBER_TEMP_TARGET)
            cmd["print"]["ctt_val"] = value
            cmd["print"]["temper_check"] = temper_check

            self.client.publish(
                f"device/{self.config.serial_number}/request", json.dumps(cmd)
            )
            logger.debug(
                "set_chamber_temp_target - published SET_CHAMBER_TEMP_TARGET command: [%s]",
                cmd,
            )

            cmd = copy.deepcopy(SET_CHAMBER_AC_MODE)

            if value < 40:
                cmd["print"]["modeId"] = 0
            else:
                cmd["print"]["modeId"] = 1
            self.client.publish(
                f"device/{self.config.serial_number}/request", json.dumps(cmd)
            )
            logger.debug(
                "set_chamber_temp_target - published SET_CHAMBER_AC_MODE command: [%s]",
                cmd,
            )

        self._printer_state.climate.chamber_temp_target = value
        self._chamber_temp_target_time = round(time.time())

    def set_air_filtration(self, on: bool) -> bool:
        """
        switch the cooling-mode filter ("Use cooling filter") on or off

        Sends `set_airduct` with `modeId` 0 and `submode` 1 (on) or 0 (off), the
        command Bambu Studio's Filter switch sends. The command carries `modeId`,
        so it would also move a printer that is in heating mode over to cooling
        mode; it is therefore refused unless the printer reports cooling mode.

        Parameters
        ----------
        * on : bool - True turns the filter on, False turns it off.

        Returns
        -------
        True when the command was published. False, with nothing sent, when the
        printer does not report the switch (`capabilities.has_cooling_filter`)
        or is not in cooling mode (`climate.airduct_mode` 0).
        """
        if not self.config.capabilities.has_cooling_filter:
            logger.warning(
                "set_air_filtration - refused, printer reports no cooling filter switch"
            )
            return False
        if self._printer_state.climate.airduct_mode != 0:
            logger.warning(
                "set_air_filtration - refused, printer is not in cooling mode (airduct_mode [%s])",
                self._printer_state.climate.airduct_mode,
            )
            return False

        cmd = copy.deepcopy(SET_AIR_FILTRATION)
        cmd["print"]["submode"] = 1 if on else 0
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug(
            "set_air_filtration - published SET_AIR_FILTRATION command: [%s]", cmd
        )
        return True

    def set_enhanced_cooling_fan_speed_target_percent(self, value: int):
        """
        sets the toolhead enhanced cooling fan (M106 P9) speed target represented in percent

        The printer publishes no telemetry for this fan, so the commanded value
        is recorded as sticky state (`BambuClimate.enhanced_cooling_fan_target_percent`)
        and is reset only when the extension tool leaves the MOUNTED state
        (see `BambuState.extension_tool`). Firmware-observed behavior is
        effectively on/off — stock slicer G-code only issues S255 or S0;
        intermediate PWM values are untested. Commands sent while the fan is
        unplugged are acknowledged by the printer and are harmless no-ops.

        Parameters
        ----------
        * value : int - The target speed in percent
        """
        if value < 0:
            value = 0
        self._printer_state.climate.enhanced_cooling_fan_target_percent = value
        speed = round(value * 2.55, 0)
        gcode = copy.deepcopy(SEND_GCODE_TEMPLATE)
        gcode["print"]["param"] = f"M106 P9 S{speed}\n"
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(gcode)
        )
        logger.debug(
            "set_enhanced_cooling_fan_speed_target_percent - published SEND_GCODE_TEMPLATE command: [%s]",
            gcode,
        )

    def set_exhaust_fan_speed_target_percent(self, value: int):
        """
        sets the exhaust (chamber) fan speed target represented in percent

        With `config.external_exhaust_fan` set, the value is only stored and nothing is
        sent to the printer.

        Parameters
        ----------
        * value : int - The target speed in percent
        """
        if value < 0:
            value = 0
        self._printer_state.climate.zone_exhaust_percent = value
        if self.config.external_exhaust_fan:
            return
        speed = round(value * 2.55, 0)
        gcode = copy.deepcopy(SEND_GCODE_TEMPLATE)
        gcode["print"]["param"] = f"M106 P3 S{speed}\n"
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(gcode)
        )
        logger.debug(
            "set_exhaust_fan_speed_target_percent - published SEND_GCODE_TEMPLATE command: [%s]",
            gcode,
        )
        # self._fan_speed_target_time = round(time.time())

    def set_nozzle_details(
        self,
        nozzle_diameter: NozzleDiameter,
        nozzle_type: NozzleType,
        nozzle_flow: NozzleFlowType = NozzleFlowType.STANDARD,
        extruder_id: int = -1,
    ):
        """
        Inform the printer of the nozzle currently installed.

        For single extruder setups, sends a `SET_ACCESSORIES` command so the
        firmware can apply the correct temperature limits, flow rates, and material
        compatibility checks.

        For dual extruder setups, sends a `SET_NOZZLE` command so the firmware can
        apply the correct temperature limits, flow rates, and material compatibility
        checks.

        Parameters
        ----------
        * nozzle_diameter : NozzleDiameter - The physical nozzle diameter
            (e.g. `NozzleDiameter.DIAMETER_0_4`).
        * nozzle_type : NozzleType - The nozzle material / type
            (e.g. `NozzleType.HARDENED_STEEL`, `NozzleType.STAINLESS_STEEL`).
        * nozzle_flow : NozzleFlowType - The flow type of the nozzle (default is `NozzleFlowType.STANDARD`).
        * extruder_id : int - The extruder ID where the nozzle is installed (default is -1 (use current)).
        """
        if not self.config.capabilities.has_dual_extruder:
            cmd = copy.deepcopy(SET_ACCESSORIES)
            cmd["system"]["nozzle_diameter"] = nozzle_diameter.value
            cmd["system"]["nozzle_type"] = nozzle_type_to_telemetry(nozzle_type)

            self.client.publish(
                f"device/{self.config.serial_number}/request", json.dumps(cmd)
            )
            logger.debug(
                "set_nozzle_details - published SET_ACCESSORIES bambu_msg: [%s]", cmd
            )
        else:
            cmd = copy.deepcopy(SET_NOZZLE)
            cmd["print"]["id"] = (
                extruder_id if extruder_id != -1 else self.printer_state.active_tool
            )
            cmd["print"]["diameter"] = nozzle_diameter.value
            cmd["print"]["type"] = build_nozzle_identifier(
                nozzle_flow, nozzle_type, nozzle_diameter.value
            ).split("-")[0]

            self.client.publish(
                f"device/{self.config.serial_number}/request", json.dumps(cmd)
            )
            logger.debug("set_nozzle_details - published SET_NOZZLE bambu_msg: [%s]", cmd)

    def set_nozzle_temp_target(self, value: int, tool_num: int = -1):
        """
        Sets the nozzle temperature target.

        Parameters
        ----------
        * value : int - The target nozzle temperature.
        * tool_num : int - The tool number (default is -1: no `T` word, the current tool).
        """
        if value < 0:
            value = 0
        gcode = copy.deepcopy(SEND_GCODE_TEMPLATE)
        gcode["print"]["param"] = (
            f"M104 S{value}{'' if tool_num == -1 else ' T' + str(tool_num)}\n"
        )
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(gcode)
        )
        logger.debug(
            "set_nozzle_temp_target - published SEND_GCODE_TEMPLATE command: [%s]", gcode
        )
        self._tool_temp_target_time = round(time.time())

    def set_nozzleclumping_detector(
        self, enabled: bool, sensitivity: DetectorSensitivity = DetectorSensitivity.MEDIUM
    ):
        """
        Enable or disable the nozzle clumping / blob detector (X-Cam AI vision).

        When triggered, the printer halts the print to prevent damage from filament
        build-up on the nozzle.  State is persisted to `config.nozzleclumping_detector`
        and `config.nozzleclumping_detector_sensitivity`.

        Parameters
        ----------
        * enabled : bool - `True` to enable the detector, `False` to disable it.
        * sensitivity : DetectorSensitivity = `DetectorSensitivity.MEDIUM` - Detection threshold.
        """
        cmd = copy.deepcopy(XCAM_CONTROL_SET)
        cmd["xcam"]["module_name"] = "clump_detector"
        cmd["xcam"]["control"] = enabled
        cmd["xcam"]["enable"] = enabled
        cmd["xcam"]["print_halt"] = True
        cmd["xcam"]["halt_print_sensitivity"] = sensitivity.value

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )

        self.config.nozzleclumping_detector = enabled
        self.config.nozzleclumping_detector_sensitivity = sensitivity.value

        logger.debug(
            "set_nozzleclumping_detector - published XCAM_CONTROL_SET bambu_msg: [%s]",
            cmd,
        )

    def set_part_cooling_fan_speed_target_percent(self, value: int):
        """
        sets the part cooling fan speed target represented in percent

        Parameters
        ----------
        * value : int - The target speed in percent
        """
        if value < 0:
            value = 0
        self._printer_state.climate.part_cooling_fan_speed_target_percent = value
        speed = round(value * 2.55, 0)
        gcode = copy.deepcopy(SEND_GCODE_TEMPLATE)
        gcode["print"]["param"] = f"M106 P1 S{speed}\n"
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(gcode)
        )
        logger.debug(
            "set_part_cooling_fan_speed_target_percent - published SEND_GCODE_TEMPLATE command: [%s]",
            gcode,
        )
        self._fan_speed_target_time = round(time.time())

    def set_print_option(self, option: PrintOption, enabled: bool):
        """
        Enable or disable one of the `PrintOption` options.

        The corresponding `BambuConfig` attribute is also updated so the new state
        persists in the local configuration object.

        Parameters
        ----------
        * option : PrintOption - The print option to change (e.g. `PrintOption.AUTO_RECOVERY`).
        * enabled : bool - `True` to enable the option, `False` to disable it.
        """
        cmd = copy.deepcopy(PRINT_OPTION_COMMAND)
        cmd["print"][option.name.lower()] = enabled

        if option == PrintOption.AUTO_RECOVERY:
            cmd["print"]["option"] = 1 if enabled else 0
            self.config.auto_recovery = enabled
        elif option == PrintOption.AUTO_SWITCH_FILAMENT:
            self.config.auto_switch_filament = enabled
        elif option == PrintOption.FILAMENT_TANGLE_DETECT:
            self.config.filament_tangle_detect = enabled
        elif option == PrintOption.SOUND_ENABLE:
            self.config.sound_enable = enabled
        elif option == PrintOption.NOZZLE_BLOB_DETECT:
            self.config.nozzle_blob_detect = enabled
        elif option == PrintOption.AIR_PRINT_DETECT:
            self.config.air_print_detect = enabled

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug(
            "set_print_option - published PRINT_OPTION_COMMAND bambu_msg: [%s]", cmd
        )

    def set_purgechutepileup_detector(
        self, enabled: bool, sensitivity: DetectorSensitivity = DetectorSensitivity.MEDIUM
    ):
        """
        Enable or disable the purge chute pile-up detector (X-Cam AI vision).

        When triggered, the printer halts the print to prevent purge waste from
        blocking the toolhead.  State is persisted to `config.purgechutepileup_detector`
        and `config.purgechutepileup_detector_sensitivity`.

        Parameters
        ----------
        * enabled : bool - `True` to enable the detector, `False` to disable it.
        * sensitivity : DetectorSensitivity = `DetectorSensitivity.MEDIUM` - Detection threshold.
        """
        cmd = copy.deepcopy(XCAM_CONTROL_SET)
        cmd["xcam"]["module_name"] = "pileup_detector"
        cmd["xcam"]["control"] = enabled
        cmd["xcam"]["enable"] = enabled
        cmd["xcam"]["print_halt"] = True
        cmd["xcam"]["halt_print_sensitivity"] = sensitivity.value

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )

        self.config.purgechutepileup_detector = enabled
        self.config.purgechutepileup_detector_sensitivity = sensitivity.value

        logger.debug(
            "set_purgechutepileup_detector - published XCAM_CONTROL_SET bambu_msg: [%s]",
            cmd,
        )

    def set_spaghetti_detector(
        self, enabled: bool, sensitivity: DetectorSensitivity = DetectorSensitivity.MEDIUM
    ):
        """
        Enable or disable the spaghetti / failed print detector (X-Cam AI vision).

        When triggered, the printer halts the print.  Sensitivity controls how
        aggressively the camera flags anomalies.  State is persisted to
        `config.spaghetti_detector` and `config.spaghetti_detector_sensitivity`.

        Parameters
        ----------
        * enabled : bool - `True` to enable the detector, `False` to disable it.
        * sensitivity : DetectorSensitivity = `DetectorSensitivity.MEDIUM` - Detection threshold.
        """
        cmd = copy.deepcopy(XCAM_CONTROL_SET)
        cmd["xcam"]["module_name"] = "spaghetti_detector"
        cmd["xcam"]["control"] = enabled
        cmd["xcam"]["enable"] = enabled
        cmd["xcam"]["print_halt"] = True
        cmd["xcam"]["halt_print_sensitivity"] = sensitivity.value

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )

        self.config.spaghetti_detector = enabled
        self.config.spaghetti_detector_sensitivity = sensitivity.value

        logger.debug(
            "set_spaghetti_detector - published XCAM_CONTROL_SET bambu_msg: [%s]", cmd
        )

    def set_spool_details(
        self,
        tray_id: int,
        tray_info_idx: str,
        tray_id_name: str | None = "",
        tray_type: str | None = "",
        tray_color: str | None = "",
        nozzle_temp_min: int | None = -1,
        nozzle_temp_max: int | None = -1,
        ams_id: int | None = 0,
    ):
        """
        Sets spool / tray details such as filament type, color, and nozzle temperature range.

        `ams_id` and `slot_id` are derived automatically from `tray_id`.
        For the external tray (254), pass `"no_filament"` as `tray_info_idx` to
        clear the tray entirely.  Colors may be supplied as CSS color names (e.g.
        `"red"`) or as 6- or 8-character hex strings (e.g. `"FF0000"` / `"FF0000FF"`).

        A single-nozzle printer (`has_two_nozzles` false) addresses its external
        spool as `ams_id` 255 with `tray_id` 254, as BambuStudio does.  The A1 ignores
        the command with `ams_id` 254, and it is the only model measured.  A
        dual-nozzle printer keeps `ams_id` equal to `tray_id`.

        Parameters
        ----------
        * tray_id : int - Absolute tray ID.  For standard 4-slot AMS: `ams_id * 4 + slot_id`.
                    For an AMS HT: its `ams_id`, 128 and up.
                    An external holder: `254`, or `255` for the right one of two.
        * tray_info_idx : str - Filament info index string as defined by Bambu Lab (e.g. `"GFA00"`).
                    Pass `"no_filament"` to clear the tray.
        * tray_id_name : Optional[str] - Friendly filament name (e.g. `"Bambu PLA Basic"`).
        * tray_type : Optional[str] - Short filament type string (e.g. `"PLA"`, `"PETG"`, `"ABS"`).
        * tray_color : Optional[str] - Filament color as a CSS name or RRGGBB/RRGGBBAA hex string.
        * nozzle_temp_min : Optional[int] = -1 - Minimum nozzle temperature in °C (pass -1 to leave unchanged).
        * nozzle_temp_max : Optional[int] = -1 - Maximum nozzle temperature in °C (pass -1 to leave unchanged).
        * ams_id : Optional[int] = 0 - Unused; derived automatically from `tray_id`.
        """
        cmd = copy.deepcopy(AMS_FILAMENT_SETTING)

        ams_id = math.floor(tray_id / 4)
        slot_id = tray_id % 4
        # external spool handling
        if tray_id == 254 or tray_id == 255:
            ams_id = tray_id
            slot_id = 0
            # single extruder external spool handling
            if tray_id == 254 and not has_two_nozzles(self.config):
                ams_id = 255
        elif tray_id >= 128:
            # an AMS HT is a unit of one tray, and BambuStudio names that tray 0 here
            ams_id = tray_id
            slot_id = 0
            tray_id = 0

        cmd["print"]["ams_id"] = ams_id
        cmd["print"]["tray_id"] = tray_id
        cmd["print"]["slot_id"] = slot_id

        if tray_info_idx == "no_filament":
            tray_info_idx = ""
            tray_id_name = ""
            tray_type = ""
            tray_color = "FFFFFF00"
            nozzle_temp_min = 0
            nozzle_temp_max = 0

        cmd["print"]["tray_info_idx"] = tray_info_idx
        cmd["print"]["tray_id_name"] = tray_id_name
        cmd["print"]["tray_type"] = tray_type

        if tray_color and tray_color != "":
            color = ""
            try:
                color = f"{name_to_hex(tray_color)}FF".replace("#", "").upper()
            except Exception:
                # not a colour name: send the value as given
                color = tray_color
            cmd["print"]["tray_color"] = color

        cmd["print"]["nozzle_temp_min"] = nozzle_temp_min
        cmd["print"]["nozzle_temp_max"] = nozzle_temp_max

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug(
            "set_spool_details - published AMS_FILAMENT_SETTING bambu_msg: [%s]", cmd
        )

    def set_spool_k_factor(
        self,
        tray_id: int,
        k_value: float,
        n_coef: float | None = 1.399999976158142,
        nozzle_temp: int | None = -1,
        bed_temp: int | None = -1,
        max_volumetric_speed: int | None = -1,
    ):
        """
        Set the linear advance (pressure advance) k factor for a specific spool tray.

        !!! warning "Deprecated"
            Broken in recent Bambu firmware.  Use
            [`select_extrusion_calibration_profile`][bpm.bambuprinter.BambuPrinter.select_extrusion_calibration_profile]
            instead.

        Parameters
        ----------
        * tray_id : int - Absolute tray ID (`ams_id * 4 + slot_id`), or `254` / `255` for an external holder.
        * k_value : float - The linear advance k factor to apply.
        * n_coef : Optional[float] = 1.4 - Pressure advance n coefficient.
        * nozzle_temp : Optional[int] = -1 - Nozzle temperature in °C (pass -1 to omit).
        * bed_temp : Optional[int] = -1 - Bed temperature in °C (pass -1 to omit).
        * max_volumetric_speed : Optional[int] = -1 - Max volumetric speed (pass -1 to omit).
        """
        cmd = copy.deepcopy(EXTRUSION_CALI_SET)

        cmd["print"]["tray_id"] = tray_id
        cmd["print"]["slot_id"] = tray_id % 4

        cmd["print"]["k_value"] = k_value
        cmd["print"]["n_coef"] = n_coef

        if nozzle_temp != -1:
            cmd["print"]["nozzle_temp"] = nozzle_temp
        if bed_temp != -1:
            cmd["print"]["bed_temp"] = bed_temp
        if max_volumetric_speed != -1:
            cmd["print"]["max_volumetric_speed"] = max_volumetric_speed

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug(
            "set_spool_k_factor - published EXTRUSION_CALI_SET bambu_msg: [%s]", cmd
        )

    def skip_objects(self, objects):
        """
        Instructs the printer to skip (cancel) a list of objects during the current print job.

        The printhead physically avoids skipped objects for the remainder of the print.
        This is equivalent to the "Cancel Object" feature in BambuStudio.

        **Object ID mapping**

        Object IDs sent here are the `identify_id` values from `Metadata/slice_info.config`
        inside the `.3mf`.  `get_project_info` extracts them and writes each one into the
        corresponding `bbox_objects[N]["id"]` entry in `ProjectInfo.metadata["map"]`.

        To get the IDs for the current plate:

        ```python
        info = get_project_info(file_id, printer, plate_num=1)
        ids = [obj["id"] for obj in info.metadata["map"]["bbox_objects"] if "id" in obj]
        printer.skip_objects(ids)   # cancel all objects on the plate
        ```

        The `bbox_objects` list also carries `name` and bounding-box coordinates so a UI
        can let the user pick individual objects before calling this method.

        Parameters
        ----------
        * objects : list[int | str] - One or more `identify_id` values to cancel.
            Values are coerced to `int` before being sent to the printer.
        """
        objs = []
        for obj in objects:
            objs.append(int(obj))

        cmd = copy.deepcopy(SKIP_OBJECTS)
        cmd["print"]["obj_list"] = objs
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug("skip_objects - published SKIP_OBJECTS bambu_msg: [%s]", cmd)

    def stop_printing(self):
        """
        Requests the printer to stop printing if a job is currently running.
        """
        self.client.publish(
            f"device/{self.config.serial_number}/request",
            json.dumps(STOP_PRINT),
        )
        logger.debug("stop_printing - published STOP_PRINT")

    def toJson(self):
        """
        Returns a `dict` (json document) representing this object's private class
        level attributes that are serializable (most are).

        The output includes `config.access_code`; remove it before logging or serving the
        result.
        """
        response = json.dumps(self, default=jsonSerializer, indent=4, sort_keys=True)
        # logger.debug(f"toJson - json: [{response}]")

        return json.loads(response)

    def turn_off_ams_dryer(self, ams_id: int = 0):
        """
        Sends a command to the printer to turn off the AMS dryer.

        Raises `ValueError` before publishing if `ams_id` does not match a
        connected AMS unit, or the unit has no dryer.

        Parameters
        ----------
        * ams_id : int = 0 - The AMS unit whose dryer should be turned off (default is 0).
        """
        self._require_ams_dryer(ams_id)
        cmd = copy.deepcopy(AMS_FILAMENT_DRYING)
        cmd["print"]["ams_id"] = ams_id
        cmd["print"]["mode"] = 0  # Turn off drying mode
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )

        logger.debug(
            "turn_off_ams_dryer - published AMS_FILAMENT_DRYING command: [%s]", cmd
        )

    def turn_on_ams_dryer(
        self,
        target_temp: int,
        duration: int,
        target_humidity: int = 0,
        cooling_temp: int = 45,
        rotate_tray: bool = False,
        ams_id: int = 0,
        filament_type: str = "",
    ):
        """
        Sends a command to the printer to turn on the AMS dryer with specified parameters.

        Parameters
        ----------
        * target_temp : int - The target drying temperature.
        * duration : int - The drying duration in hours.
        * target_humidity : int - The target humidity level.
        * cooling_temp : int - The cooling temperature after drying (default is 45).
        * rotate_tray : bool - Whether to rotate the tray during drying (default is False).
        * ams_id : int - The AMS ID to control (default is 0).
        * filament_type : str - The filament type string (e.g. 'ABS'). Passed to firmware for validation.

        Raises `ValueError` before publishing if `ams_id` does not match a
        connected AMS unit, or the unit has no dryer.
        """
        self._require_ams_dryer(ams_id)
        cmd = copy.deepcopy(AMS_FILAMENT_DRYING)
        cmd["print"]["ams_id"] = ams_id
        cmd["print"]["mode"] = 1  # Turn on drying mode
        cmd["print"]["filament"] = filament_type
        cmd["print"]["temp"] = target_temp
        cmd["print"]["duration"] = duration
        cmd["print"]["humidity"] = target_humidity
        cmd["print"]["cooling_temp"] = cooling_temp
        cmd["print"]["rotate_tray"] = rotate_tray
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )

        logger.debug(
            "turn_on_ams_dryer - published AMS_FILAMENT_DRYING command: [%s]", cmd
        )

    def clear_command_errors(self):
        """
        Drops every refused-command entry (`type` `command_error`) from
        `BambuState.hms_errors`, e.g. when the user dismisses it. Nothing is sent to the
        printer.
        """
        self._clear_command_error()

    def unload_filament(self, ams_id: int = 0):
        """
        Requests the printer to unload whatever filament / spool is currently loaded.

        Parameters
        ----------
        * ams_id : int = 0 - The AMS unit, or external holder (254/255), to unload from
          (default is 0). The command is `slot_id` 255, `target` 255, `curr_temp` and
          `tar_temp` 210, as Bambu Studio sends. The A1 refuses it without the temperatures.

        A refusal appears in `BambuState.hms_errors` as a `command_error` entry, as for
        `load_filament`.
        """
        msg = copy.deepcopy(AMS_CHANGE_FILAMENT)
        msg["print"]["ams_id"] = ams_id
        # Studio's defaults (DeviceManager.hpp); the A1 refuses an unload without them
        msg["print"]["curr_temp"] = 210
        msg["print"]["tar_temp"] = 210

        self._clear_command_error("ams_change_filament")
        self.client.publish(
            f"device/{self.config.serial_number}/request",
            json.dumps(msg),
        )
        logger.debug(
            "unload_filament - published AMS_CHANGE_FILAMENT - bambu_msg: [%s]", msg
        )

    def upload_sdcard_file(self, src: str, dest: str):
        """
        Uploads the local filesystem file to the printer and returns an updated dict of all files on the printer

        Parameters
        ----------
        * src : str - the full path filename on the host to be uploaded to the printer
        * dest : str - the full path filename on the printer to upload to
        """
        logger.debug(
            "upload_sdcard_file - uploading file src: [%s] dest: [%s]", src, dest
        )
        with self.ftp_connection() as ftps:
            ftps.upload_file(src, dest)

        if src.endswith(".3mf"):
            get_project_info(dest, self, local_file=src)

        remote_files = self.get_sdcard_contents()
        return remote_files

    # endregion

    # region public properties

    @property
    def config(self) -> BambuConfig:
        """The settings used to connect to and configure the printer's behavior."""
        return self._config

    @config.setter
    def config(self, value: BambuConfig):
        self._config = value

    @property
    def service_state(self):
        """The current service connection state."""
        return self._service_state

    @service_state.setter
    def service_state(self, value: ServiceState):
        self._service_state = value
        self._notify_update()  # make sure we notify about EVERY state change!

    @property
    def client(self) -> mqtt.Client:
        """The networking client used to communicate with the printer.

        This is a private property
        """
        if self._client:
            return self._client
        else:
            # return mqtt.Client()
            return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)  # type: ignore

    @client.setter
    def client(self, value: mqtt.Client):
        self._client = value

    @property
    def on_update(self):
        """The callback function executed whenever the printer's state is updated."""
        return self._on_update

    @on_update.setter
    def on_update(self, value):
        self._on_update = value

    @property
    def recent_update(self):
        """Indicates if the printer's state has been updated recently."""
        return self._recent_update

    @property
    def bed_temp_target_time(self):
        """Timestamp of the last change to the heatbed target temperature."""
        return self._bed_temp_target_time

    @property
    def tool_temp_target_time(self):
        """Timestamp of the last change to the nozzle target temperature."""
        return self._tool_temp_target_time

    @property
    def chamber_temp_target_time(self):
        """Timestamp of the last change to the chamber target temperature."""
        return self._chamber_temp_target_time

    @property
    def fan_speed_target_time(self):
        """Timestamp of the last change to the part fan target speed."""
        return self._fan_speed_target_time

    @property
    def light_state(self):
        """The status of the printer lights. Toggling this will update all lights on the machine."""
        return self._light_state == "on"

    @light_state.setter
    def light_state(self, value: bool):
        value = bool(value)
        cmd = copy.deepcopy(CHAMBER_LIGHT_TOGGLE)

        if value:
            cmd["system"]["led_mode"] = "on"
        else:
            cmd["system"]["led_mode"] = "off"

        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug(
            "light_state.setter - publishing CHAMBER_LIGHT_TOGGLE - chamber_light"
        )

        cmd["system"]["led_node"] = "chamber_light2"
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug(
            "light_state.setter - publishing CHAMBER_LIGHT_TOGGLE - chamber_light2"
        )

        cmd["system"]["led_node"] = "column_light"
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )
        logger.debug(
            "light_state.setter - publishing CHAMBER_LIGHT_TOGGLE - column_light"
        )

    @property
    def speed_level(self) -> SpeedLevel | int:
        """The active print speed mode. Returns a SpeedLevel enum member when the firmware
        value is recognised (1–4); returns the raw integer otherwise (e.g. 0 at startup
        before the first telemetry push)."""
        try:
            return SpeedLevel(self._speed_level)
        except ValueError:
            # a level this library does not know is returned as the raw number
            return self._speed_level

    @speed_level.setter
    def speed_level(self, value: "SpeedLevel | int | str"):
        """Set the active print speed mode.

        Accepts a SpeedLevel enum member, an integer code (1–4), or a case-insensitive
        name string ('quiet', 'standard', 'sport', 'ludicrous').
        """
        if isinstance(value, SpeedLevel):
            code = str(value.value)
        elif isinstance(value, int):
            code = str(value)
        else:
            code = str(SpeedLevel[str(value).upper()].value)
        cmd = copy.deepcopy(SPEED_PROFILE_TEMPLATE)
        cmd["print"]["param"] = code
        self.client.publish(
            f"device/{self.config.serial_number}/request", json.dumps(cmd)
        )

    @property
    def printer_state(self) -> BambuState:
        """The current status and sensor data for the printer."""
        return self._printer_state

    @property
    def active_job_info(self) -> ActiveJobInfo:
        """Details related to the current / last active job"""
        return self._active_job_info

    @property
    def internalException(self):
        """The last error captured during printer communication."""
        return self._internalException

    @property
    def cached_sd_card_contents(self):
        """A list of all files and folders found on the printer's SD card."""
        return self._sdcard_contents

    @property
    def cached_sd_card_3mf_files(self):
        """The `.3mf` files from the most recent SD card listing; `None` when it failed."""
        return self._sdcard_3mf_files

    @property
    def last_good_sd_card_3mf_files(self):
        """The `.3mf` files from the last SD card listing that succeeded, kept through later
        failures. A delete made through bpm reaches it only while the latest listing is
        good. `None` until a listing succeeds."""
        return self._last_good_sdcard_3mf_files

    @property
    @deprecated("This property is deprecated (v1.0.0). No replacement yet.")
    def skipped_objects(self):
        """A list of objects that have been excluded from the current print."""
        return self._skipped_objects

    @property
    @deprecated(
        "This property is deprecated (v1.0.0). Use `_printer_state.active_nozzle.diameter_mm` instead."
    )
    def nozzle_diameter(self) -> NozzleDiameter:
        """The diameter of the nozzle currently installed on the printer.

        !!! danger "Deprecated"
            This property is deprecated (v1.0.0). Use
            `printer_state.active_nozzle.diameter_mm` instead.
        """
        try:
            return NozzleDiameter(float(self._nozzle_diameter))
        except (ValueError, TypeError, KeyError) as e:
            logger.warning("nozzle_diameter - exception: [%s]", e)
            return NozzleDiameter.UNKNOWN

    @property
    @deprecated(
        "This property is deprecated (v1.0.0). Use `_printer_state.active_nozzle.material` instead."
    )
    def nozzle_type(self) -> NozzleType:
        """The type of nozzle currently installed on the printer.

        !!! danger "Deprecated"
            This property is deprecated (v1.0.0). Use
            `printer_state.active_nozzle.material` instead.
        """
        if not self._nozzle_type:
            return NozzleType.UNKNOWN
        return parse_nozzle_type(str(self._nozzle_type))

    # endregion

    # region private methods

    def _clear_command_error(self, command: str | None = None):
        """Drops `command_error` entries from `hms_errors`: those of `command`, or all."""
        with self._state_lock:
            self._printer_state.hms_errors = [
                e
                for e in self._printer_state.hms_errors
                if not (
                    e.get("type") == "command_error"
                    and (command is None or e.get("command") == command)
                )
            ]

    def _require_ams_dryer(self, ams_id: int):
        """Raises `ValueError` unless `ams_id` is a connected AMS unit with a dryer."""
        ams = next((u for u in self._printer_state.ams_units if u.ams_id == ams_id), None)
        if not ams:
            raise ValueError(f"invalid ams_id provided: {ams_id}")
        if ams.dryer is None:
            raise ValueError(f"AMS unit {ams_id} ({ams.model.name}) has no dryer")

    def _resolve_external_spool_trays(self, file: str, plate: int) -> list[int]:
        """
        Derive the external spool holder for each filament of a dual-nozzle plate
        from the `.3mf` itself, so callers never build the mapping.
        """
        info = get_project_info(file, self, plate_num=plate)
        if info is None:
            raise ValueError(
                f"print_3mf_file - no project metadata for [{file}] plate [{plate}]"
            )

        metadata = info.metadata
        return resolve_external_spool_trays(
            metadata.get("filament_extruders", []),
            metadata.get("physical_extruder_map", []),
            [int(filament["id"]) for filament in metadata.get("filament", [])],
        )

    def _check_holders_match(self, mapping: list[int], trays: list[int]) -> None:
        """
        Raises `ValueError` unless each holder in `mapping` is the holder its filament's
        own extruder needs (`trays`, from `_resolve_external_spool_trays`).
        """
        for index, tray_id in enumerate(mapping):
            if tray_id not in self._EXTERNAL_HOLDERS:
                continue
            needed = trays[index] if index < len(trays) else None
            if needed == tray_id:
                continue
            if needed is None:
                reason = "the plate has no such filament"
            elif needed == -1:
                reason = "the plate does not use it"
            else:
                reason = f"the plate feeds it from holder {needed}"
            raise ValueError(
                f"print_3mf_file - holder {tray_id} for filament {index + 1} is refused: {reason}"
            )

    def _warn_shared_external_spool(
        self, holders: list[int], file: str, plate: int
    ) -> None:
        """Warns when the holders sent name one external spool more than once."""
        if len(holders) != len(set(holders)):
            logger.warning(
                "print_3mf_file - more than one filament of [%s] plate [%s] maps to the same external spool; the printer will not pause to swap it",
                file,
                plate,
            )

    def _elapsed_dir(self) -> Path:
        # filed per printer like the job record, so containers sharing one cache folder
        # never read each other's start time for a same-named job
        return (
            printer_cache_dir(self.config.bpm_cache_path, self.config.serial_number)
            / "elapsed"
        )

    def _elapsed_key(self) -> str | None:
        raw = (
            self._active_job_info.subtask_name or self._active_job_info.gcode_file or ""
        ).strip()
        return make_cache_key(raw)

    def _persist_job_start(self) -> None:
        key = self._elapsed_key()
        if key and self._active_job_info.wall_start_time >= 0:
            cache_write(
                self._elapsed_dir(),
                key,
                {"wall_start_time": self._active_job_info.wall_start_time},
            )

    def _load_job_start(self) -> float:
        key = self._elapsed_key()
        if not key:
            return -1.0
        data = cache_read(self._elapsed_dir(), key)
        if data and "wall_start_time" in data:
            return float(data["wall_start_time"])
        return -1.0

    # The last job's project, persisted so it survives a restart of the process that
    # runs bpm (GH #59), one record per printer. Every path that identifies a job's
    # file writes it: the project_file frame, the name lookup and the metadata cache.
    # It is kept through FINISH and FAILED, so a restart after a job ends still shows
    # that job, and deleted only at IDLE. A record is trusted only once it is sealed
    # with the running job's telemetry fingerprint, and only when the printer still
    # reports that fingerprint after the restart; anything else deletes it and leaves
    # project_info empty rather than showing another job's project. The fingerprint,
    # not the printer state, is what keeps a stale record from being shown.
    _JOB_RECORD_KEY = "active"

    def _job_record_dir(self) -> Path:
        return (
            printer_cache_dir(self.config.bpm_cache_path, self.config.serial_number)
            / "job"
        )

    def _job_fingerprint(self) -> dict:
        return {
            "task_id": self._task_id,
            "gcode_file": self._active_job_info.gcode_file,
            "subtask_name": self._active_job_info.subtask_name,
            "total_layers": self._active_job_info.total_layers,
        }

    def _persist_job_record(
        self, path: str, md5: str | None, plate_num: int, plate_num_assumed: bool = False
    ) -> None:
        cache_write(
            self._job_record_dir(),
            self._JOB_RECORD_KEY,
            {
                "path": path,
                "md5": md5,
                "plate_num": plate_num,
                "plate_num_assumed": plate_num_assumed,
                "fingerprint": None,
            },
        )
        self._job_record_sealed = False

    def _seal_job_record(self) -> None:
        """Record the fingerprint once the running job reports its task id and layers."""
        info = self._active_job_info
        if (
            self._job_record_sealed
            or not (info.project_info and info.project_info.id)
            or not self._task_id
            or info.total_layers <= 0
        ):
            return
        record = cache_read(self._job_record_dir(), self._JOB_RECORD_KEY)
        if record:
            record["fingerprint"] = self._job_fingerprint()
            cache_write(self._job_record_dir(), self._JOB_RECORD_KEY, record)
        self._job_record_sealed = True

    def _clear_job_record(self) -> None:
        cache_delete(self._job_record_dir(), self._JOB_RECORD_KEY)
        self._job_record_sealed = True

    def _recover_project_info(self, ended: bool = False) -> bool:
        """
        Restore project_info from the persisted record after a restart.

        Returns True only when a trusted record produced a project, so a failed
        fetch still falls through to the name-based lookup. Waits, keeping the
        record, while the task id or layer count is not yet reported; deletes it
        on an unsealed record or any fingerprint mismatch. `ended` is set when the
        printer reports FINISH or FAILED: the A1 then reports an empty gcode_file
        (2026-09-29), so an ended job is matched on the other fields.
        """
        record = cache_read(self._job_record_dir(), self._JOB_RECORD_KEY)
        if not record:
            return False
        live = self._job_fingerprint()
        if not live["task_id"] or live["total_layers"] <= 0:
            return False
        sealed = record.get("fingerprint")
        if ended and sealed:
            sealed = {k: v for k, v in sealed.items() if k != "gcode_file"}
            live = {k: v for k, v in live.items() if k != "gcode_file"}
        if sealed != live:
            logger.info(
                "_recover_project_info - persisted job record does not match the running job, deleting it"
            )
            self._clear_job_record()
            return False
        plate_num = int(record.get("plate_num") or 1)
        try:
            project_info = get_project_info(
                record["path"], self, record.get("md5"), plate_num
            )
        except Exception as e:
            logger.warning(
                "get_project_info from job record failed for [%.200r]: %s",
                str(record.get("path")).split("?", 1)[0],
                type(e).__name__,
            )
            return False
        if not (project_info and project_info.id):
            return False
        self._active_job_info.project_info = project_info
        self._active_job_info.plate_num = plate_num
        self._active_job_info.project_info_fetch_attempted = True
        self._active_job_info.plate_num_assumed = bool(record.get("plate_num_assumed"))
        return True

    def _maybe_read_job_project_over_tunnel(self, gcode_state: str) -> None:
        """
        Start a read of the running job's project over the file tunnel, for a job whose
        `.3mf` FTPS could not find: Studio's "Print Plate" on an H2 series or P2S keeps
        the file in the internal eMMC cache, which FTPS cannot read.

        Tried on the printers Bambu Studio gives a local file tunnel
        (`print.ipcam.file.local`): the H2 series, P2S, X2D and H3C. The read is measured
        on an H2D only; on any other model a refusal just leaves the job without a project.

        Runs once the FTPS lookups have failed and the layer count is known, on a thread
        so a slow printer never stalls the MQTT loop. The printer can still hold the
        previous job's project while this one prepares, so a read that does not match
        the job is retried once, when the job reaches RUNNING.
        """
        info = self._active_job_info
        if (
            gcode_state not in ("PREPARE", "RUNNING")
            or not info.project_info_fetch_attempted
            or (info.project_info and info.project_info.id)
            or info.total_layers <= 0
            or getPrinterSeriesByModel(self.config.printer_model)
            not in (
                PrinterSeries.H2,
                PrinterSeries.P2,
                PrinterSeries.X2,
                PrinterSeries.H3,
            )
        ):
            return
        if self._job_tunnel_attempts >= 2 or (
            self._job_tunnel_attempts == 1
            and not (self._job_tunnel_state == "PREPARE" and gcode_state == "RUNNING")
        ):
            return

        self._job_tunnel_attempts += 1
        self._job_tunnel_state = gcode_state
        match = re.search(r"plate_(\d{1,2})", info.gcode_file)
        plate_num = int(match.group(1)) if match else None
        if plate_num is None and info.plate_num > 0:
            plate_num = info.plate_num
        threading.Thread(
            target=self._read_job_project_over_tunnel,
            args=(
                (self._task_id, info.subtask_name, info.wall_start_time),
                info.subtask_name,
                info.total_layers,
                info.remaining_minutes,
                plate_num,
            ),
            name="bambuprinter-job-project",
            daemon=True,
        ).start()

    def _read_job_project_over_tunnel(
        self,
        job: tuple,
        subtask_name: str,
        total_layers: int,
        remaining_minutes: int,
        plate_num: int | None,
    ) -> None:
        try:
            project = job_project_info(
                self.config.hostname,
                self.config.access_code,
                subtask_name,
                total_layers,
                remaining_minutes,
                plate_num,
            )
        except Exception as e:
            # Never let a tunnel problem reach the MQTT loop. FTPS found nothing either,
            # so the job simply stays without a project.
            logger.warning("job project over the file tunnel failed: %s", e)
            return

        info = self._active_job_info
        if (
            project is None
            or job != (self._task_id, info.subtask_name, info.wall_start_time)
            or (info.project_info and info.project_info.id)
        ):
            return  # not this job's project, or the job moved on meanwhile
        info.project_info = project
        info.plate_num = project.plate_num
        logger.info("job project read over the file tunnel for [%s]", subtask_name)
        self._notify_update()

    def _notify_update(self):
        if self.on_update:
            self.on_update(self)

    def _start_watchdog(self):
        def watchdog_thread(printer):
            try:
                while printer.service_state != ServiceState.QUIT:
                    if printer.service_state == ServiceState.CONNECTED and (
                        printer._lastMessageTime is None
                        or printer._lastMessageTime + printer.config.watchdog_timeout
                        < time.monotonic()
                    ):
                        if printer._lastMessageTime:
                            logger.debug("watchdog_thread - watchdog timeout")
                        printer._lastMessageTime = time.monotonic()
                        printer._recent_update = False
                        printer.client.publish(
                            f"device/{printer.config.serial_number}/request",
                            json.dumps(ANNOUNCE_VERSION),
                        )
                        printer.client.publish(
                            f"device/{printer.config.serial_number}/request",
                            json.dumps(ANNOUNCE_PUSH),
                        )
                    time.sleep(0.1)
            except Exception as e:
                logger.exception("watchdog_thread - an internal exception occurred")
                printer._internalException = e
                if printer.client and printer.client.is_connected():
                    printer.client.disconnect()

        self._watchdog_thread = threading.Thread(
            target=watchdog_thread,
            name="bambuprinter-session-watchdog",
            args=(self,),
            daemon=True,
        )
        self._watchdog_thread.start()

    def _merge_spools(
        self,
        ams_spools: list[BambuSpool] | None = None,
        holders: dict[int, BambuSpool] | None = None,
    ) -> None:
        """Publish a new spool list: AMS spools, then holders 254 and 255.

        `ams_spools` replaces the AMS spools, or keeps them when None. `holders` replaces
        the named holders; an unnamed holder keeps its entry. The old list is never
        changed in place, since other threads read it.
        """
        current = self._printer_state.spools
        if ams_spools is None:
            ams_spools = [s for s in current if s.id not in self._EXTERNAL_HOLDERS]
        known = {s.id: s for s in current if s.id in self._EXTERNAL_HOLDERS}
        known.update(holders or {})
        self._printer_state.spools = ams_spools + [
            known[h] for h in self._EXTERNAL_HOLDERS if h in known
        ]

    def _on_message(self, msg: str):
        if self.config.verbose:
            logger.debug("_on_message - bambu_msg: [%s]", msg)

        # A null means the printer reported nothing for that field, so it reads as absent:
        # the last value stands and no int(None) ends the session (GH #68).
        message = json.loads(
            msg, object_pairs_hook=lambda f: {k: v for k, v in f if v is not None}
        )

        if "system" in message:
            # system = message["system"]
            logger.info(
                "_on_message - system message type received - command: [%s]",
                message["system"].get("command")
                if isinstance(message["system"], dict)
                else None,
            )

        elif "print" in message:
            if (
                "command" in message["print"]
                and not message["print"]["command"] == "push_status"
            ):
                # a refused command is worth seeing at the default log level
                refused = str(message["print"].get("result", "")).lower() == "fail"
                logger.log(
                    logging.WARNING if refused else logging.INFO,
                    "_on_message - command message type received - command: [%.40r] result: [%.40r] reason: [%.80r]",
                    message["print"]["command"],
                    message["print"].get("result"),
                    message["print"].get("reason"),
                )

            status = message["print"]

            if (
                status.get("command", "") == "project_file"
                and str(status.get("result", "")).lower() == "success"
            ):
                self._active_job_info.project_file_command = message
                self._project_file_seen = True
                md5 = status.get("md5", None)
                subtask_name = status.get("subtask_name", "")
                plate_num = 1

                param = status.get("param", None)
                if param:
                    match = re.search(r"plate_(\d{1,2})", param)
                    if match:
                        plate_num = int(match.group(1))

                bed_type = status.get("bed_type", None)
                plate_type = (
                    PlateType[bed_type.upper()]
                    if bed_type and bed_type.upper() in PlateType.__members__
                    else PlateType.NONE
                )

                # media/usb0 and sdcard
                url = status.get("url", "")
                parts = (
                    url.replace("/media/usb0", "").replace("/sdcard", "").split("://", 1)
                )
                if len(parts) == 2:
                    # A new job invalidates the previous job's record. Persist only a
                    # path bpm could read: an unreadable one (e.g. the internal eMMC
                    # URL of a touchscreen reprint) would block the name lookup later.
                    self._clear_job_record()
                    # Nor may the previous job's project outlive it: if this job's file
                    # cannot be read, show nothing rather than the job before, and let
                    # the name lookup run again for this job.
                    self._active_job_info.project_info = ProjectInfo()
                    self._active_job_info.project_info_fetch_attempted = False
                    self._active_job_info.plate_num_assumed = False
                    self._job_tunnel_attempts = 0
                    try:
                        self._active_job_info.project_info = get_project_info(
                            parts[1], self, md5, plate_num
                        )
                        self._persist_job_record(parts[1], md5, plate_num)
                    except Exception as e:
                        logger.warning(
                            "get_project_info failed for [%.200r]: %s",
                            parts[1].split("?", 1)[0],
                            type(e).__name__,
                        )
                self._active_job_info.subtask_name = subtask_name
                self._active_job_info.plate_num = plate_num
                self._active_job_info.plate_type = plate_type

            if (
                status.get("command", "") == "extrusion_cali_get"
                and str(status.get("result", "")).lower() == "success"
            ):
                self._on_extrusion_cali(status)

            # if ams filament settings have changed
            if "command" in status and status["command"] == "ams_filament_setting":

                def _delayed_refresh():
                    # let's sleep for a couple seconds and do a full refresh
                    time.sleep(10.0)
                    logger.debug("filament change triggered publishing ANNOUNCE_VERSION")
                    self.client.publish(
                        f"device/{self.config.serial_number}/request",
                        json.dumps(ANNOUNCE_VERSION),
                    )
                    logger.debug("filament change triggered publishing ANNOUNCE_PUSH")
                    self.client.publish(
                        f"device/{self.config.serial_number}/request",
                        json.dumps(ANNOUNCE_PUSH),
                    )

                threading.Thread(
                    target=_delayed_refresh, name="bambuprinter-ams-refresh"
                ).start()

            if "bed_target_temper" in status:
                bed_temp_target = int(status["bed_target_temper"])
                if bed_temp_target != self._printer_state.climate.bed_temp_target:
                    self._bed_temp_target_time = round(time.time())

            if "nozzle_target_temper" in status:
                tool_temp_target = int(status["nozzle_target_temper"])
                if tool_temp_target != self._printer_state.active_nozzle_temp_target:
                    self._tool_temp_target_time = round(time.time())

            if status.get("lights_report"):
                self._light_state = (status["lights_report"])[0]["mode"]
            if "spd_lvl" in status:
                self._speed_level = status["spd_lvl"]
            if "stg_cur" in status:
                self._active_job_info.stage_id = status["stg_cur"]
                self._active_job_info.stage_name = parseStage(
                    self._active_job_info.stage_id
                )
            if "subtask_name" in status:
                self._active_job_info.subtask_name = status["subtask_name"]
            if "gcode_file" in status:
                self._active_job_info.gcode_file = status["gcode_file"]
            if "task_id" in status:
                self._task_id = str(status["task_id"])
            if "print_type" in status:
                self._active_job_info.print_type = status["print_type"]
            if "layer_num" in status:
                self._active_job_info.current_layer = int(status["layer_num"])
            if "total_layer_num" in status:
                self._active_job_info.total_layers = int(status["total_layer_num"])
            if "mc_percent" in status:
                self._active_job_info.print_percentage = int(status["mc_percent"])

            gcode_state = self._printer_state.gcode_state
            if "gcode_state" in status:
                gcode_state = status["gcode_state"]
                # The printer is idle, so the last job's record is stale: it ended,
                # possibly while this process was down (GH #59). FINISH and FAILED
                # keep it, so the job that just ended survives a restart.
                if gcode_state == "IDLE" and (
                    gcode_state != self._printer_state.gcode_state
                    or not self._job_record_checked
                ):
                    self._clear_job_record()
                self._job_record_checked = True
                if gcode_state != self._printer_state.gcode_state:
                    if (
                        gcode_state in ("PREPARE", "RUNNING")
                        and self._printer_state.gcode_state
                        not in ("PREPARE", "RUNNING", "PAUSE")
                        and not self._project_file_seen
                    ):
                        # A new job with no project_file frame (a touchscreen start):
                        # the job before's project must not carry over to it
                        self._active_job_info.project_info = ProjectInfo()
                        self._active_job_info.project_info_fetch_attempted = False
                        self._active_job_info.plate_num_assumed = False
                        self._job_tunnel_attempts = 0
                    if gcode_state in ("PREPARE", "RUNNING"):
                        # consumed by the job it announced, whatever state came between
                        self._project_file_seen = False
                    if gcode_state in ("FAILED", "FINISH"):
                        self._active_job_info.wall_start_time = -1.0
                        key = self._elapsed_key()
                        if key:
                            cache_delete(
                                self._elapsed_dir(),
                                key,
                            )
                    elif gcode_state in ("PREPARE", "RUNNING"):
                        if self._active_job_info.wall_start_time == -1.0:
                            # Try to recover persisted start time first; fall back to now
                            persisted = self._load_job_start()
                            self._active_job_info.wall_start_time = (
                                persisted if persisted > 0 else time.time()
                            )
                            self._persist_job_start()
                        if (
                            (
                                not self._active_job_info.project_info
                                or not self._active_job_info.project_info.id
                            )
                            and not self._active_job_info.project_info_fetch_attempted
                            and not self._recover_project_info()
                            and self._active_job_info.gcode_file
                            and self._active_job_info.subtask_name
                        ):
                            self._active_job_info.project_info_fetch_attempted = True
                            match = re.search(
                                r"plate_(\d{1,2})", self._active_job_info.gcode_file
                            )
                            # None: the printer named no plate (an A1 touchscreen start),
                            # so the file's lowest plate is shown and flagged as a guess
                            reported_plate = (
                                int(match.group(1))
                                if match
                                else self._active_job_info.plate_num
                                if self._active_job_info.plate_num > 0
                                else None
                            )
                            plate_num = reported_plate or 1
                            # A touchscreen history start reports the eMMC copy's url and
                            # the project title as subtask_name, so the url's file name is
                            # tried first. The fixed staging name matches no real file.
                            # An A1 touchscreen start sends no project_file at all and
                            # names the file itself, extension included, as subtask_name.
                            url = self._active_job_info.project_file_command.get(
                                "print", {}
                            ).get("url", "")
                            url_name = url.rsplit("/", 1)[-1] if "://" in url else ""
                            subtask = self._active_job_info.subtask_name
                            names = [
                                n
                                for n in (
                                    url_name,
                                    subtask if subtask.endswith(".3mf") else "",
                                    f"{self._active_job_info.subtask_name}.gcode.3mf",
                                    f"{self._active_job_info.subtask_name}.3mf",
                                )
                                if n and n != "project_file.gcode.3mf"
                            ]
                            remote_files = self.get_sdcard_3mf_files()
                            file_entry = None
                            for n in names:
                                file_entry = get_3mf_entry_by_name(remote_files, n)
                                if file_entry:
                                    break
                            if file_entry:
                                try:
                                    self._active_job_info.project_info = get_project_info(
                                        file_entry["id"], self, plate_num=plate_num
                                    )
                                except Exception as e:
                                    logger.warning(
                                        "get_project_info fallback failed for [%.200r]: %s",
                                        str(file_entry["id"]).split("?", 1)[0],
                                        type(e).__name__,
                                    )
                            elif remote_files is None:
                                # The live listing failed (the A1 drops FTPS as a print
                                # starts). Use bpm's own cache, no FTPS: the last good
                                # listing for the folder, then the cached file names.
                                logger.warning(
                                    "SD card listing failed at job start, looking in the metadata cache"
                                )
                                cached = cached_project_info(
                                    self,
                                    names,
                                    reported_plate,
                                    self.last_good_sd_card_3mf_files,
                                )
                                if cached is not None:
                                    self._active_job_info.project_info = cached
                            found = self._active_job_info.project_info
                            self._active_job_info.plate_num_assumed = bool(
                                reported_plate is None
                                and found
                                and found.id
                                and len(found.plates) > 1
                            )
                            if found and found.id:
                                self._persist_job_record(
                                    found.id,
                                    found.md5 or None,
                                    found.plate_num,
                                    self._active_job_info.plate_num_assumed,
                                )

            self._maybe_read_job_project_over_tunnel(gcode_state)

            if gcode_state == "RUNNING":
                self._seal_job_record()

            # This process started after the job ended: restore the ended job from its
            # record, once the printer has reported the fields its fingerprint needs.
            # Not once a project_file has announced the next job: the printer can still
            # report FINISH after it, and taking the attempt here would cost that job its
            # name lookup when the project_file download fails (A1, 2026-09-30).
            info = self._active_job_info
            if (
                gcode_state in ("FAILED", "FINISH")
                and not self._project_file_seen
                and not (info.project_info and info.project_info.id)
                and not info.project_info_fetch_attempted
                and self._task_id
                and info.total_layers > 0
            ):
                info.project_info_fetch_attempted = True
                self._recover_project_info(ended=True)

            if "mc_remaining_time" in status:
                remaining_minutes = int(status["mc_remaining_time"])
                if remaining_minutes != self._active_job_info.remaining_minutes:
                    self._active_job_info.remaining_minutes = remaining_minutes
                    if gcode_state == "RUNNING":
                        self._active_job_info.elapsed_minutes = int(
                            max(0.0, time.time() - self._active_job_info.wall_start_time)
                            / 60.0
                        )

            if (
                "ams" in status
                and "ams" in status["ams"]
                and "ams_exist_bits" in status["ams"]
            ):
                # hex text, one bit per unit: 0 to 3, then 4 and up for the AMS HTs. Read as
                # `BambuState.ams_exist_bits` is
                exist_bits = status["ams"]["ams_exist_bits"]
                if isinstance(exist_bits, str):
                    exist_bits = int(exist_bits, 16)
                if exist_bits:
                    spools: list[BambuSpool] = []
                    self.config.startup_read_option = status["ams"].get(
                        "power_on_flag", False
                    )
                    self.config.tray_read_option = status["ams"].get("insert_flag", False)

                    for ams in status["ams"]["ams"]:
                        # an AMS Lite sends 0 whatever is on the spool
                        is_lite = self._is_ams_lite(ams)
                        for tray in ams["tray"]:
                            try:
                                tray_color = hex_to_name("#" + tray["tray_color"][:6])
                            except Exception:
                                # most colours have no name: fall back to the hex value
                                try:
                                    tray_color = "#" + tray["tray_color"]
                                except Exception:
                                    # the tray reports no colour
                                    tray_color = ""
                            ams_id = int(ams.get("id", -1))
                            slot_id = int(tray.get("id", -1))
                            if slot_id != -1 and ams_id != -1:
                                if ams_id >= 128:
                                    # one slot per AMS HT, numbered after the 4-slot units
                                    tray_id = ams_id - 128 + 16
                                else:
                                    tray_id = int(ams_id * 4 + slot_id)
                                spool = BambuSpool(
                                    tray_id,
                                    tray.get("tray_id_name", ""),
                                    tray.get("tray_type", ""),
                                    tray.get("tray_sub_brands", ""),
                                    tray_color,
                                    tray.get("tray_info_idx", ""),
                                    self._tray_k(tray),
                                    tray.get("bed_temp", 0),
                                    tray.get("nozzle_temp_min", 0),
                                    tray.get("nozzle_temp_max", 0),
                                    tray.get("drying_temp", 0),
                                    tray.get("drying_time", 0),
                                    -1 if is_lite else tray.get("remain", -1),
                                    tray.get("state", -1),
                                    tray.get("total_len", 0),
                                    tray.get("tray_weight", 0),
                                    slot_id,
                                    ams_id,
                                    cali_idx=int(tray.get("cali_idx", -1)),
                                )
                                spools.append(spool)

                    self._merge_spools(ams_spools=spools)

            if "vt_tray" in status:
                tray = status.get("vt_tray", {})
                if int(tray.get("id", -1)) in self._EXTERNAL_HOLDERS:
                    try:
                        tray_color = hex_to_name("#" + tray["tray_color"][:6])
                    except Exception:
                        # most colours have no name: fall back to the hex value
                        try:
                            tray_color = "#" + tray["tray_color"]
                        except Exception:
                            # the tray reports no colour
                            tray_color = ""

                    spool = BambuSpool(
                        int(tray.get("id")),
                        tray.get("tray_id_name", ""),
                        tray.get("tray_type", ""),
                        tray.get("tray_sub_brands", ""),
                        tray_color,
                        tray.get("tray_info_idx", ""),
                        self._tray_k(tray),
                        tray.get("bed_temp", 0),
                        tray.get("nozzle_temp_min", 0),
                        tray.get("nozzle_temp_max", 0),
                        tray.get("drying_temp", 0),
                        tray.get("drying_time", 0),
                        -1,
                        tray.get("state", -1),
                        tray.get("total_len", 0),
                        tray.get("tray_weight", 0),
                        int(tray.get("id", -1)),
                        -1,
                        cali_idx=int(tray.get("cali_idx", -1)),
                    )
                    self._merge_spools(holders={spool.id: spool})

            if "vir_slot" in status:
                virt_spools = status.get("vir_slot", [])
                updates: dict[int, BambuSpool] = {}

                for ext_spool_id in (254, 255):
                    tray_found = False
                    for tray in virt_spools:
                        if int(tray.get("id", -1)) == ext_spool_id:
                            try:
                                tray_color = hex_to_name("#" + tray["tray_color"][:6])
                            except Exception:
                                # most colours have no name: fall back to the hex value
                                try:
                                    tray_color = "#" + tray["tray_color"]
                                except Exception:
                                    # the tray reports no colour
                                    tray_color = ""
                            updates[ext_spool_id] = BambuSpool(
                                int(tray.get("id", -1)),
                                tray.get("tray_id_name", ""),
                                tray.get("tray_type", ""),
                                tray.get("tray_sub_brands", ""),
                                tray_color,
                                tray.get("tray_info_idx", ""),
                                self._tray_k(tray),
                                tray.get("bed_temp", 0),
                                tray.get("nozzle_temp_min", 0),
                                tray.get("nozzle_temp_max", 0),
                                tray.get("drying_temp", 0),
                                tray.get("drying_time", 0),
                                -1,
                                tray.get("state", -1),
                                tray.get("total_len", 0),
                                tray.get("tray_weight", 0),
                                int(tray.get("id", -1)),
                                -1,
                                cali_idx=int(tray.get("cali_idx", -1)),
                            )
                            tray_found = True
                            break
                    if not tray_found and not any(
                        s.id == ext_spool_id for s in self._printer_state.spools
                    ):
                        updates[ext_spool_id] = BambuSpool(ext_spool_id)
                self._merge_spools(holders=updates)

            if "home_flag" in status:
                flag = int(status["home_flag"])
                self.config.auto_recovery = (flag >> 4) & 0x1 != 0
                self.config.auto_switch_filament = (flag >> 10) & 0x1 != 0
                self.config.calibrate_remain_flag = (flag >> 7) & 0x1 != 0
                self.config.capabilities.has_auto_recovery_support = True
                self.config.capabilities.has_auto_switch_filament_support = (
                    self.config.capabilities.has_ams
                )
                self.config.capabilities.has_sound_enable_support = (
                    flag >> 18
                ) & 0x1 != 0
                self.config.capabilities.has_filament_tangle_detect_support = (
                    flag >> 19
                ) & 0x1 != 0
                self.config.capabilities.has_nozzle_blob_detect_support = (
                    flag >> 25
                ) & 0x1 != 0
                self.config.capabilities.has_air_print_detect_support = (
                    flag >> 29
                ) & 0x1 != 0

                if self.config.capabilities.has_sound_enable_support:
                    self.config.sound_enable = (flag >> 17) & 0x1 != 0
                if self.config.capabilities.has_filament_tangle_detect_support:
                    self.config.filament_tangle_detect = (flag >> 20) & 0x1 != 0
                if self.config.capabilities.has_nozzle_blob_detect_support:
                    self.config.nozzle_blob_detect = (flag >> 24) & 0x1 != 0
                if self.config.capabilities.has_air_print_detect_support:
                    self.config.air_print_detect = (flag >> 28) & 0x1 != 0

            if "s_obj" in status:
                self._skipped_objects = status["s_obj"]

            if "nozzle_type" in status:
                self._nozzle_type = status["nozzle_type"]
            if "nozzle_diameter" in status:
                self._nozzle_diameter = status["nozzle_diameter"]

            if "ams" in status or "vt_tray" in status or "vir_slot" in status:
                self._sync_extrusion_cali()

            if "xcam" in status and "buildplate_marker_detector" in status["xcam"]:
                self.config.capabilities.has_buildplate_marker_detector_support = True
                self.config.buildplate_marker_detector = status["xcam"][
                    "buildplate_marker_detector"
                ]

            if "xcam" in status:
                xcam = status["xcam"]
                has_fun_support = "fun" in status

                if "cfg" in xcam:
                    if not has_fun_support:
                        self.config.capabilities.has_spaghetti_detector_support = True
                        self.config.capabilities.has_purgechutepileup_detector_support = (
                            True
                        )
                        self.config.capabilities.has_nozzleclumping_detector_support = (
                            True
                        )
                        self.config.capabilities.has_airprinting_detector_support = True
                    xcam_cfg = int(xcam["cfg"])
                    self.config.spaghetti_detector = (xcam_cfg >> 7) & 0x1 != 0
                    self.config.purgechutepileup_detector = (xcam_cfg >> 10) & 0x1 != 0
                    self.config.nozzleclumping_detector = (xcam_cfg >> 13) & 0x1 != 0
                    self.config.airprinting_detector = (xcam_cfg >> 16) & 0x1 != 0

                    sensitivity_value = (xcam_cfg >> 8) & 0x3
                    sensitivity_map = {
                        0: "low",
                        1: "medium",
                        2: "high",
                    }
                    if sensitivity_value in sensitivity_map:
                        self.config.spaghetti_detector_sensitivity = sensitivity_map[
                            sensitivity_value
                        ]

                    sensitivity_value = (xcam_cfg >> 11) & 0x3
                    if sensitivity_value in sensitivity_map:
                        self.config.purgechutepileup_detector_sensitivity = (
                            sensitivity_map[sensitivity_value]
                        )

                    sensitivity_value = (xcam_cfg >> 14) & 0x3
                    if sensitivity_value in sensitivity_map:
                        self.config.nozzleclumping_detector_sensitivity = sensitivity_map[
                            sensitivity_value
                        ]

                    sensitivity_value = (xcam_cfg >> 17) & 0x3
                    if sensitivity_value in sensitivity_map:
                        self.config.airprinting_detector_sensitivity = sensitivity_map[
                            sensitivity_value
                        ]

                else:
                    if "spaghetti_detector" in xcam:
                        if not has_fun_support:
                            self.config.capabilities.has_spaghetti_detector_support = True
                        self.config.spaghetti_detector = xcam["spaghetti_detector"]

                        if xcam.get("print_halt"):
                            self.config.spaghetti_detector_sensitivity = "medium"

                    if "pileup_detector" in xcam:
                        if not has_fun_support:
                            self.config.capabilities.has_purgechutepileup_detector_support = True
                        self.config.purgechutepileup_detector = xcam["pileup_detector"]

                        if xcam.get("print_halt"):
                            self.config.purgechutepileup_detector_sensitivity = "medium"

                    if "clump_detector" in xcam:
                        if not has_fun_support:
                            self.config.capabilities.has_nozzleclumping_detector_support = True
                        self.config.nozzleclumping_detector = xcam["clump_detector"]

                        if xcam.get("print_halt"):
                            self.config.nozzleclumping_detector_sensitivity = "medium"

                    if "airprint_detector" in xcam:
                        if not has_fun_support:
                            self.config.capabilities.has_airprinting_detector_support = (
                                True
                            )
                        self.config.airprinting_detector = xcam["airprint_detector"]

                        if xcam.get("print_halt"):
                            self.config.airprinting_detector_sensitivity = "medium"

        elif "info" in message and "module" in message["info"]:
            self._recent_update = True
            info = message["info"]
            for module in info["module"]:
                if "ota" in module["name"]:
                    self.config.firmware_version = module["sw_ver"]
                if "ams" in module.get("product_name", "").lower():
                    self.config.ams_firmware_version = module["sw_ver"]
        elif (
            "xcam" in message
            and "result" in message["xcam"]
            and message["xcam"]["result"] == "SUCCESS"
        ):
            # logger.debug("xcam update message received", extra={"bambu_msg": message})
            pass

        else:
            logger.warning(
                "\r_on_message - unknown message type received - bambu_msg: [%s]", message
            )

        with self._state_lock:
            self._printer_state = BambuState.fromJson(message, self)
        self._notify_update()

    def _get_sftp_files(
        self,
        ftps: IoTFTPSClient,
        directory: str,
        mask: str | None = None,
    ) -> dict | None:
        try:
            files = ftps.list_files_ex(directory)
        except Exception:
            logger.exception("_get_sftp_files - unexpected ftps exception")
            return None

        if files is None:
            logger.warning("_get_sftp_files - listing [%s] failed", directory)
            return None

        dir: dict = {
            "id": directory + ("/" if directory != "/" else ""),
            "name": (
                directory[directory.rindex("/") + 1 :]
                if "/" in directory and directory != "/"
                else directory
            ),
        }

        items = []

        for entry in files if files else {}:
            if entry.is_dir:
                item = self._get_sftp_files(ftps, entry.path)
                if item is None:
                    # a folder that failed to list makes the whole listing a failure,
                    # rather than a silent partial tree
                    return None

                item["timestamp"] = entry.timestamp.timestamp()
                items.append(item)

            else:
                if mask and not entry.name.lower().endswith(mask):
                    continue

                items.append(
                    {
                        "id": entry.path,
                        "name": entry.name,
                        "size": entry.size,
                        "timestamp": entry.timestamp.timestamp(),
                    }
                )

        dir["children"] = items
        return dir


# endregion
