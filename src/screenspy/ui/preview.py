"""Live preview window with a freeze/capture button.

Its one job is to let a human confirm the camera is aimed at the monitor and
then hand a full-resolution still to the next pipeline stage: calibration. The
preview is downscaled to fit the window; the captured frame never is.
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import filedialog, messagebox, ttk
from typing import TYPE_CHECKING

import cv2
from PIL import Image, ImageTk

from screenspy.calibration.screen_profile import ScreenProfile
from screenspy.camera.capture import Camera, capture_still
from screenspy.errors import CameraError, ScreenSpyError
from screenspy.imaging.frame import Frame
from screenspy.imaging.geometry import Size
from screenspy.imaging.transform import fit_preview

if TYPE_CHECKING:
    from screenspy.ui.calibrate import CalibrationWindow

PREVIEW_INTERVAL_MS = 33
DEFAULT_PREVIEW_BOUNDS = Size(960, 540)


def frame_to_photo(frame: Frame, bounds: Size) -> ImageTk.PhotoImage:
    """Convert a BGR frame into a Tk image scaled to fit ``bounds``."""
    preview = fit_preview(frame.image, bounds)
    return ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(preview, cv2.COLOR_BGR2RGB)))


class PreviewApp:
    """Tk window driving one already-configured camera."""

    def __init__(
        self,
        camera: Camera,
        master: tk.Misc | None = None,
        on_capture: Callable[[Frame], None] | None = None,
        preview_bounds: Size = DEFAULT_PREVIEW_BOUNDS,
    ) -> None:
        self.camera = camera
        self.on_capture = on_capture
        self.preview_bounds = preview_bounds
        self.captured_frame: Frame | None = None
        self.screen_profile: ScreenProfile | None = None
        self.rectified_frame: Frame | None = None
        self._photo: ImageTk.PhotoImage | None = None
        self._frozen = False
        self._after_id: str | None = None

        self.root = master or tk.Tk()
        self.root.title("ScreenSpy - camera preview")
        self._build_widgets()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _build_widgets(self) -> None:
        self.image_label = ttk.Label(self.root, anchor="center")
        self.image_label.pack(padx=8, pady=8)

        controls = ttk.Frame(self.root)
        controls.pack(fill="x", padx=8)
        self.capture_button = ttk.Button(controls, text="Capture still", command=self.capture)
        self.capture_button.pack(side="left")
        self.resume_button = ttk.Button(
            controls, text="Resume preview", command=self.resume, state="disabled"
        )
        self.resume_button.pack(side="left", padx=6)
        self.save_button = ttk.Button(
            controls, text="Save still...", command=self.save_still, state="disabled"
        )
        self.save_button.pack(side="left")
        self.calibrate_button = ttk.Button(
            controls, text="Calibrate screen...", command=self.calibrate, state="disabled"
        )
        self.calibrate_button.pack(side="left", padx=6)

        self.status = tk.StringVar(value="starting camera...")
        ttk.Label(self.root, textvariable=self.status).pack(fill="x", padx=8, pady=(4, 8))

    def start(self) -> None:
        if not self.camera.is_open:
            self.camera.open()
        self._set_status(f"live - {self.camera.profile.label} at {self.camera.resolution}")
        self._tick()

    def _tick(self) -> None:
        if self._frozen:
            return
        try:
            frame = self.camera.read()
        except CameraError as error:
            self._fail(str(error))
            return
        self._show(frame)
        self._after_id = self.root.after(PREVIEW_INTERVAL_MS, self._tick)

    def _show(self, frame: Frame) -> None:
        self._photo = frame_to_photo(frame, self.preview_bounds)
        self.image_label.configure(image=self._photo)

    def capture(self) -> Frame | None:
        """Freeze a full-resolution still and hand it to the capture callback."""
        try:
            frame = capture_still(self.camera)
        except ScreenSpyError as error:
            self._fail(str(error))
            return None
        self._frozen = True
        self._cancel_tick()
        self.captured_frame = frame
        self._show(frame)
        self.resume_button.configure(state="normal")
        self.save_button.configure(state="normal")
        self.calibrate_button.configure(state="normal")
        self._set_status(f"frozen - captured {frame.size} from {frame.source_id}")
        if self.on_capture is not None:
            self.on_capture(frame)
        return frame

    def resume(self) -> None:
        if not self._frozen:
            return
        self._frozen = False
        self.resume_button.configure(state="disabled")
        self._set_status(f"live - {self.camera.profile.label} at {self.camera.resolution}")
        self._tick()

    def calibrate(self) -> CalibrationWindow | None:
        """Open corner picking on the frozen frame; the still itself is unchanged."""
        if self.captured_frame is None:
            return None
        from screenspy.ui.calibrate import CalibrationWindow

        window = CalibrationWindow(
            self.captured_frame,
            master=tk.Toplevel(self.root),
            on_calibrated=self._on_calibrated,
        )
        return window

    def _on_calibrated(self, profile: ScreenProfile, rectified: Frame) -> None:
        self.screen_profile = profile
        self.rectified_frame = rectified
        self._set_status(f"calibrated - flat screen image is {rectified.size}")

    def save_still(self) -> str | None:
        """Write the frozen frame to disk. Nothing is saved unless asked."""
        if self.captured_frame is None:
            return None
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG image", "*.png"), ("JPEG image", "*.jpg")],
            title="Save captured frame",
        )
        if not path:
            return None
        cv2.imwrite(path, self.captured_frame.image)
        self._set_status(f"saved {self.captured_frame.size} still to {path}")
        return path

    def _set_status(self, message: str) -> None:
        self.status.set(message)

    def _fail(self, message: str) -> None:
        self._cancel_tick()
        self._set_status(f"error - {message}")
        messagebox.showerror("ScreenSpy camera error", message)

    def _cancel_tick(self) -> None:
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None

    def close(self) -> None:
        self._cancel_tick()
        self.camera.close()
        self.root.destroy()

    def run(self) -> None:
        self.start()
        self.root.mainloop()


def run_preview(camera: Camera, on_capture: Callable[[Frame], None] | None = None) -> None:
    PreviewApp(camera, on_capture=on_capture).run()
