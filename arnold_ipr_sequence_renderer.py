
import maya.cmds as cmds
import maya.mel as mel
import os
import time
import re

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QAction, QKeySequence


class ArnoldIPRSequenceUI:

    WINDOW = "ArnoldIPRSequenceV23"

    def __init__(self):

        self.running = False
        self.frames = []
        self.index = 0
        self.frame = None

        self.seen_rendering = False
        self.idle_since = None
        self.last_arv_status = None
        self.refresh_attempted = False

        self.frame_start = 0
        self.frame_times = []
        self.save_retries = 0

        self.timer = QTimer()
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.check_status)

        self.switch_timer = QTimer()
        self.switch_timer.setSingleShot(True)
        self.switch_timer.timeout.connect(
            self.advance_frame
        )

        self.refresh_timer = QTimer()
        self.refresh_timer.setSingleShot(True)
        self.refresh_timer.timeout.connect(
            self.refresh_if_needed
        )

    # ==================================
    # User Interface
    # ==================================

    def show(self):

        if cmds.window(self.WINDOW, exists=True):
            cmds.deleteUI(self.WINDOW)

        self.window = cmds.window(
            self.WINDOW,
            title="Arnold IPR Sequence Renderer V2.3",
            widthHeight=(500, 780),
            sizeable=True,
            closeCommand=self.close
        )

        cmds.columnLayout(
            adjustableColumn=True,
            rowSpacing=7
        )

        cmds.text(
            label="FRAME SETTINGS",
            align="left",
            font="boldLabelFont"
        )

        self.start_field = cmds.intFieldGrp(
            label="Start Frame",
            value1=int(
                cmds.playbackOptions(q=True, min=True)
            )
        )

        self.end_field = cmds.intFieldGrp(
            label="End Frame",
            value1=int(
                cmds.playbackOptions(q=True, max=True)
            )
        )

        self.step_field = cmds.intFieldGrp(
            label="Frame Step",
            value1=1
        )

        cmds.separator(height=12)

        cmds.text(
            label="OUTPUT SETTINGS",
            align="left",
            font="boldLabelFont"
        )

        self.folder_field = cmds.textFieldButtonGrp(
            label="Output Folder",
            text=os.path.join(
                cmds.workspace(q=True, rootDirectory=True),
                "images",
                "IPR"
            ).replace("\\", "/"),
            buttonLabel="Browse",
            buttonCommand=self.browse
        )

        self.prefix_field = cmds.textFieldGrp(
            label="File Prefix",
            text="render"
        )

        self.format_field = cmds.optionMenuGrp(
            label="Image Format"
        )

        cmds.menuItem(label="exr")
        cmds.menuItem(label="png")
        cmds.menuItem(label="jpg")

        self.padding_field = cmds.intFieldGrp(
            label="Frame Padding",
            value1=4
        )

        self.skip_field = cmds.checkBox(
            label="Skip Existing Frames",
            value=True
        )

        self.stop_ipr_field = cmds.checkBox(
            label="Stop IPR When Finished",
            value=True
        )

        cmds.separator(height=12)

        cmds.text(
            label="RENDER STABILITY",
            align="left",
            font="boldLabelFont"
        )

        self.delay_field = cmds.floatFieldGrp(
            label="Save Delay (sec)",
            value1=3.0,
            precision=1
        )

        self.switch_delay_field = cmds.floatFieldGrp(
            label="Frame Switch Delay (sec)",
            value1=1.0,
            precision=1
        )

        self.refresh_delay_field = cmds.floatFieldGrp(
            label="Refresh Wait (sec)",
            value1=2.0,
            precision=1
        )

        self.force_refresh_field = cmds.checkBox(
            label="Auto Refresh If Needed",
            value=True
        )

        self.retries_field = cmds.intFieldGrp(
            label="Save Retries",
            value1=5
        )

        self.timeout_field = cmds.intFieldGrp(
            label="Frame Timeout (sec)",
            value1=600
        )

        self.debug_field = cmds.checkBox(
            label="Show ARV Status Log",
            value=True
        )

        cmds.separator(height=12)

        cmds.text(
            label="RENDER PROGRESS",
            align="left",
            font="boldLabelFont"
        )

        self.status_text = cmds.text(
            label="Ready",
            align="left"
        )

        self.frame_text = cmds.text(
            label="Frame: -- / --",
            align="left"
        )

        self.progress = cmds.progressBar(
            maxValue=1000,
            height=22
        )

        self.avg_text = cmds.text(
            label="Average Frame Time: --",
            align="left"
        )

        self.eta_text = cmds.text(
            label="Estimated Remaining: --",
            align="left"
        )

        cmds.separator(height=12)

        self.start_button = cmds.button(
            label="Start Rendering",
            height=40,
            backgroundColor=(0.22, 0.42, 0.30),
            command=self.start
        )

        self.stop_button = cmds.button(
            label="Stop Rendering",
            height=36,
            enable=False,
            command=self.stop
        )

        self.setting_controls = [
            self.start_field,
            self.end_field,
            self.step_field,
            self.folder_field,
            self.prefix_field,
            self.format_field,
            self.padding_field,
            self.skip_field,
            self.stop_ipr_field,
            self.delay_field,
            self.switch_delay_field,
            self.refresh_delay_field,
            self.force_refresh_field,
            self.retries_field,
            self.timeout_field,
            self.debug_field
        ]

        cmds.showWindow(self.window)

    # ==================================
    # UI Functions
    # ==================================

    def browse(self, *_):

        result = cmds.fileDialog2(
            fileMode=3,
            dialogStyle=2
        )

        if result:
            cmds.textFieldButtonGrp(
                self.folder_field,
                e=True,
                text=result[0]
            )

    def set_status(self, message):

        print("[IPR Sequence]", message)

        if cmds.text(self.status_text, exists=True):
            cmds.text(
                self.status_text,
                e=True,
                label=message
            )

    def set_buttons(self, running):

        if cmds.button(self.start_button, exists=True):
            cmds.button(
                self.start_button,
                e=True,
                enable=not running
            )

        if cmds.button(self.stop_button, exists=True):
            cmds.button(
                self.stop_button,
                e=True,
                enable=running
            )

        for control in self.setting_controls:

            if cmds.control(control, exists=True):
                cmds.control(
                    control,
                    e=True,
                    enable=not running
                )

    # ==================================
    # Arnold RenderView Detection
    # ==================================

    def get_arv_widget(self):

        for widget in QApplication.allWidgets():

            if widget.objectName() == "arvStatusBar":

                if widget.isVisible():
                    return widget

        return None

    def get_arv_status(self):

        widget = self.get_arv_widget()

        if widget is None:
            return None

        try:
            return widget.text()

        except RuntimeError:
            return None

    def log_arv_status(self, status):

        if not self.debug:
            return

        if status != self.last_arv_status:

            print(
                "ARV_STATUS | Frame:",
                self.frame,
                "|",
                status
            )

            self.last_arv_status = status

    # ==================================
    # Refresh Render
    # ==================================


    def trigger_refresh(self):

        try:
            print(
                "REFRESH_METHOD | Native MEL | Frame:",
                self.frame
            )

            mel.eval('arnoldRenderView -mode "refresh"')

            return True

        except Exception as e:

            print("REFRESH_ERROR |", str(e))

            return False


        # Method 2: MEL option fallback.

        try:

            print(
                "REFRESH_METHOD | MEL | Refresh Render"
            )

            mel.eval(
                'arnoldRenderView -opt '
                '"Refresh Render" "1"'
            )

            # MEL can return None even when successful.
            # Actual success must be confirmed by
            # the render status monitor.

            return True

        except Exception as e:

            print("REFRESH_ERROR |", str(e))

            return False

    def refresh_if_needed(self):

        if not self.running:
            return

        if self.seen_rendering:
            return

        if self.refresh_attempted:
            return

        if abs(
            cmds.currentTime(q=True) - self.frame
        ) > 0.001:

            self.halt(
                "Unexpected timeline change.",
                stop_ipr=False
            )

            return

        status = self.get_arv_status() or ""

        if "rendering" in status.lower():

            self.seen_rendering = True
            self.idle_since = None

            self.set_status(
                f"RENDER_STARTED | Frame {self.frame}"
            )

            return

        if not self.force_refresh:
            return

        self.refresh_attempted = True

        self.set_status(
            f"FORCE_REFRESH | Frame {self.frame}"
        )

        try:

            success = self.trigger_refresh()

            if not success:

                self.halt(
                    "Refresh Render command failed.",
                    stop_ipr=False
                )

        except Exception as e:

            self.halt(
                "Refresh failed: " + str(e),
                stop_ipr=False
            )

    # ==================================
    # File Output
    # ==================================

    def output_path(self, frame):

        filename = (
            f"{self.prefix}."
            f"{frame:0{self.padding}d}."
            f"{self.ext}"
        )

        return os.path.join(
            self.folder,
            filename
        ).replace("\\", "/")

    def save_frame(self):

        final_path = self.output_path(self.frame)

        temp_path = (
            final_path.rsplit(".", 1)[0]
            + ".partial."
            + self.ext
        )

        try:

            if os.path.exists(temp_path):
                os.remove(temp_path)

            mel.eval(
                'arnoldRenderView -opt '
                '"Save Image (original)" '
                f'"{temp_path}"'
            )

            if not os.path.isfile(temp_path):

                raise RuntimeError(
                    "Image was not saved."
                )

            if os.path.getsize(temp_path) <= 0:

                raise RuntimeError(
                    "Saved image is empty."
                )

            if self.skip and os.path.isfile(final_path):

                if os.path.getsize(final_path) > 0:

                    raise RuntimeError(
                        "Output file already exists."
                    )

            os.replace(temp_path, final_path)

            self.save_retries = 0

            print("SAVED |", final_path)

            return True

        except Exception as e:

            self.save_retries += 1

            print(
                f"SAVE_FAILED | Frame {self.frame} | "
                f"Attempt {self.save_retries}/"
                f"{self.max_retries} | {e}"
            )

            if self.save_retries >= self.max_retries:

                self.halt(
                    f"Save failed after "
                    f"{self.max_retries} attempts: {e}",
                    stop_ipr=False
                )

            else:

                self.idle_since = None

                self.set_status(
                    f"Save retry "
                    f"{self.save_retries}/"
                    f"{self.max_retries}"
                )

            return False

    # ==================================
    # Start Sequence
    # ==================================

    def start(self, *_):

        if self.running:
            return

        start = cmds.intFieldGrp(
            self.start_field, q=True, value1=True
        )

        end = cmds.intFieldGrp(
            self.end_field, q=True, value1=True
        )

        step = cmds.intFieldGrp(
            self.step_field, q=True, value1=True
        )

        self.folder = cmds.textFieldButtonGrp(
            self.folder_field, q=True, text=True
        ).strip().replace("\\", "/")

        self.prefix = cmds.textFieldGrp(
            self.prefix_field, q=True, text=True
        ).strip()

        self.ext = cmds.optionMenuGrp(
            self.format_field, q=True, value=True
        )

        self.padding = cmds.intFieldGrp(
            self.padding_field, q=True, value1=True
        )

        self.timeout = cmds.intFieldGrp(
            self.timeout_field, q=True, value1=True
        )

        self.save_delay = cmds.floatFieldGrp(
            self.delay_field, q=True, value1=True
        )

        self.switch_delay = cmds.floatFieldGrp(
            self.switch_delay_field, q=True, value1=True
        )

        self.refresh_delay = cmds.floatFieldGrp(
            self.refresh_delay_field, q=True, value1=True
        )

        self.force_refresh = cmds.checkBox(
            self.force_refresh_field, q=True, value=True
        )

        self.max_retries = cmds.intFieldGrp(
            self.retries_field, q=True, value1=True
        )

        self.skip = cmds.checkBox(
            self.skip_field, q=True, value=True
        )

        self.stop_ipr = cmds.checkBox(
            self.stop_ipr_field, q=True, value=True
        )

        self.debug = cmds.checkBox(
            self.debug_field, q=True, value=True
        )

        if (
            step < 1
            or end < start
            or self.padding < 1
            or self.timeout < 1
            or self.save_delay < 0.2
            or self.switch_delay < 0.1
            or self.refresh_delay < 0.2
            or self.max_retries < 1
            or not self.folder
            or not self.prefix
        ):

            cmds.warning("Invalid settings.")
            return

        if re.search(r'[<>:"/\\|?*]', self.prefix):

            cmds.warning("Invalid file prefix.")
            return

        if '"' in self.folder:

            cmds.warning("Invalid output folder.")
            return

        try:

            os.makedirs(
                self.folder,
                exist_ok=True
            )

        except OSError as e:

            self.set_status(str(e))
            return

        self.frames = []

        for frame in range(start, end + 1, step):

            path = self.output_path(frame)

            if (
                self.skip
                and os.path.isfile(path)
                and os.path.getsize(path) > 0
            ):

                print("SKIP EXISTING |", path)

            else:

                self.frames.append(frame)

        if not self.frames:

            self.set_status(
                "All frames already exist."
            )

            return

        self.index = 0
        self.frame_times = []
        self.running = True
        self.sequence_start = time.monotonic()

        self.set_buttons(True)

        cmds.progressBar(
            self.progress,
            e=True,
            progress=0
        )

        cmds.text(
            self.avg_text,
            e=True,
            label="Average Frame Time: --"
        )

        cmds.text(
            self.eta_text,
            e=True,
            label="Estimated Remaining: --"
        )

        try:

            mel.eval(
                'arnoldRenderView -mode open'
            )

            # Stop previous IPR only at sequence startup.

            mel.eval(
                'arnoldRenderView -opt '
                '"Run IPR" "False"'
            )

            mel.eval(
                'arnoldRenderView -opt '
                '"Scene Updates" "True"'
            )

            self.prepare_frame()

            cmds.refresh(force=True)

            self.timer.start()

            # Start IPR once.

            mel.eval(
                'arnoldRenderView -opt '
                '"Run IPR" "True"'
            )

            print("SEQUENCE STARTED")
            print("OUTPUT:", self.folder)
            print("FRAMES:", self.frames)

        except Exception as e:

            self.halt(
                "Start failed: " + str(e),
                stop_ipr=True
            )

    # ==================================
    # Frame Preparation
    # ==================================

    def prepare_frame(self):

        self.refresh_timer.stop()

        self.frame = self.frames[self.index]

        self.seen_rendering = False
        self.idle_since = None
        self.save_retries = 0
        self.last_arv_status = None
        self.refresh_attempted = False

        self.frame_start = time.monotonic()

        cmds.text(
            self.frame_text,
            e=True,
            label=(
                f"Frame: {self.frame} | "
                f"{self.index + 1}/"
                f"{len(self.frames)}"
            )
        )

        self.set_status(
            f"Waiting for frame {self.frame}"
        )

        cmds.currentTime(
            self.frame,
            update=True
        )

    # ==================================
    # Independent Frame Switching
    # ==================================


    def advance_frame(self):

        if not self.running:
            return

        try:

            # Prepare the next frame.
            self.prepare_frame()

            # Force Maya scene evaluation.
            cmds.refresh(force=True)

            # Start monitoring render status.
            self.timer.start()

            print(
                "FRAME_SWITCHED | Frame:",
                self.frame
            )

            # Trigger native Arnold refresh if needed.
            self.refresh_timer.start(
                int(self.refresh_delay * 1000)
            )

        except Exception as e:

            self.halt(
                "Frame switch failed: " + str(e),
                stop_ipr=False
            )

    def schedule_next_frame(self):

        self.timer.stop()
        self.refresh_timer.stop()

        self.set_status(
            f"Switching to frame "
            f"{self.frames[self.index]} "
            f"in {self.switch_delay:.1f}s"
        )

        self.switch_timer.start(
            int(self.switch_delay * 1000)
        )

    # ==================================
    # Render Monitoring
    # ==================================

    def check_status(self):

        if not self.running:
            return

        try:

            self.process_status()

        except Exception as e:

            self.halt(
                "Sequence error: " + str(e),
                stop_ipr=False
            )

    def process_status(self):

        if abs(
            cmds.currentTime(q=True) - self.frame
        ) > 0.001:

            self.halt(
                "Unexpected timeline change.",
                stop_ipr=True
            )

            return

        now = time.monotonic()

        elapsed = now - self.frame_start

        if elapsed > self.timeout:

            self.halt(
                f"Frame {self.frame} timed out. "
                f"Seen rendering: "
                f"{self.seen_rendering} | "
                f"Refresh attempted: "
                f"{self.refresh_attempted}",
                stop_ipr=False
            )

            return

        raw_status = self.get_arv_status()

        if not raw_status:

            self.idle_since = None

            self.log_arv_status("<Unavailable>")

            return

        self.log_arv_status(raw_status)

        status = raw_status.strip().lower()

        rendering = "rendering" in status

        if any(
            word in status
            for word in (
                "aborted",
                "cancelled",
                "canceled",
                "error",
                "failed",
                "paused",
                "stopped"
            )
        ):

            self.halt(
                "Render interrupted: " + status,
                stop_ipr=False
            )

            return

        # Confirm a new render has started.

        if rendering:

            self.idle_since = None

            if not self.seen_rendering:

                self.seen_rendering = True

                self.refresh_timer.stop()

                self.set_status(
                    f"RENDER_STARTED | "
                    f"Frame {self.frame}"
                )

            return

        # Prevent saving the previous frame.

        if not self.seen_rendering:
            return

        completed = re.match(
            r"^\d+:\d{2}:\d{2}\s*\|",
            status
        )

        if not completed:

            self.idle_since = None
            return

        if self.idle_since is None:

            self.idle_since = now

            self.set_status(
                f"Frame {self.frame} ready. "
                f"Waiting {self.save_delay:.1f}s..."
            )

            return

        if now - self.idle_since < self.save_delay:
            return

        self.timer.stop()
        self.refresh_timer.stop()

        self.set_status(
            f"RENDER_FINISHED | Frame {self.frame}"
        )

        if not self.save_frame():

            if self.running:
                self.timer.start()

            return

        self.frame_times.append(
            time.monotonic() - self.frame_start
        )

        self.index += 1

        self.update_progress()

        if self.index >= len(self.frames):

            self.finish()
            return

        self.schedule_next_frame()

    # ==================================
    # Progress and ETA
    # ==================================

    def format_time(self, seconds):

        seconds = max(0, int(seconds))

        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        seconds = seconds % 60

        return (
            f"{hours:02d}:"
            f"{minutes:02d}:"
            f"{seconds:02d}"
        )

    def update_progress(self):

        completed = self.index
        total = len(self.frames)

        progress = int(
            completed / total * 1000
        )

        cmds.progressBar(
            self.progress,
            e=True,
            progress=progress
        )

        times = self.frame_times

        if len(times) > 1:
            times = times[1:]

        average = sum(times) / len(times)

        remaining = (
            total - completed
        ) * (average + self.switch_delay)

        cmds.text(
            self.avg_text,
            e=True,
            label=(
                f"Average Frame Time: "
                f"{average:.2f}s"
            )
        )

        cmds.text(
            self.eta_text,
            e=True,
            label=(
                "Estimated Remaining: "
                + self.format_time(remaining)
            )
        )

        self.set_status(
            f"Saved {completed}/{total} "
            f"({completed / total * 100:.1f}%)"
        )

    # ==================================
    # Finish / Stop
    # ==================================

    def finish(self):

        self.halt(
            "All frames completed.",
            stop_ipr=self.stop_ipr
        )

        cmds.text(
            self.eta_text,
            e=True,
            label="Estimated Remaining: 00:00:00"
        )

        print(
            "Total elapsed:",
            self.format_time(
                time.monotonic()
                - self.sequence_start
            )
        )

    def halt(self, message, stop_ipr=False):

        self.timer.stop()
        self.switch_timer.stop()
        self.refresh_timer.stop()

        was_running = self.running

        self.running = False
        self.seen_rendering = False
        self.idle_since = None

        if stop_ipr and was_running:

            try:

                mel.eval(
                    'arnoldRenderView -opt '
                    '"Run IPR" "False"'
                )

            except Exception as e:

                print("IPR stop warning:", e)

        self.set_buttons(False)

        self.set_status(message)

    def stop(self, *_):

        self.halt(
            "Stopped.",
            stop_ipr=True
        )

    def close(self, *_):

        if self.running:

            self.stop()

        else:

            self.timer.stop()
            self.switch_timer.stop()
            self.refresh_timer.stop()


# ==================================
# Stop Previous Instances
# ==================================

if "arv_monitor" in globals():

    try:
        arv_monitor.stop()
    except Exception:
        pass

for old_name in (
    "ipr_seq_monitor",
    "ipr_sequence",
    "arnold_ipr_ui"
):

    old_instance = globals().get(old_name)

    if old_instance is not None:

        try:

            if getattr(
                old_instance,
                "running",
                False
            ):

                old_instance.stop()

            for timer_name in (
                "timer",
                "switch_timer",
                "refresh_timer"
            ):

                if hasattr(old_instance, timer_name):

                    getattr(
                        old_instance,
                        timer_name
                    ).stop()

        except Exception:
            pass

for old_window in (
    "ArnoldIPRSequence",
    "ArnoldIPRSequenceV2",
    "ArnoldIPRSequenceV21",
    "ArnoldIPRSequenceV22",
    "ArnoldIPRSequenceV23"
):

    if cmds.window(old_window, exists=True):

        cmds.deleteUI(old_window)


# ==================================
# Open New Window
# ==================================

arnold_ipr_ui = ArnoldIPRSequenceUI()
arnold_ipr_ui.show()
