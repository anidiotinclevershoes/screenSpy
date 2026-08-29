"""Click the four monitor corners on a frozen frame, then see it flattened.

Manual calibration, deliberately: a human pointing at four corners is more
reliable than detecting a monitor in an arbitrary photograph. The clicks happen
on a downscaled view but are stored normalized, so the calibration applies to
the full-resolution frame and to any other frame from the same camera position.
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from PIL import ImageTk

from screenspy.calibration.rectify import rectify
from screenspy.calibration.screen_profile import ScreenProfile
from screenspy.errors import ScreenSpyError
from screenspy.imaging.frame import Frame
from screenspy.imaging.geometry import NormalizedPoint, Size
from screenspy.imaging.transform import fit_preview
from screenspy.ui.preview import frame_to_photo

DEFAULT_VIEW_BOUNDS = Size(960, 540)
CORNER_RADIUS = 5
CORNER_LABELS = ("1", "2", "3", "4")
INSTRUCTION = "Click the four corners of the monitor (any order)."


class CalibrationWindow:
    """Corner picking and perspective correction for one frozen frame."""

    def __init__(
        self,
        frame: Frame,
        master: tk.Misc | None = None,
        on_calibrated: Callable[[ScreenProfile, Frame], None] | None = None,
        view_bounds: Size = DEFAULT_VIEW_BOUNDS,
        profile_name: str = "monitor",
    ) -> None:
        self.frame = frame
        self.on_calibrated = on_calibrated
        self.view_bounds = view_bounds
        self.profile_name = profile_name
        self.points: list[NormalizedPoint] = []
        self.profile: ScreenProfile | None = None
        self.rectified: Frame | None = None
        self._photo: ImageTk.PhotoImage | None = None
        self._result_photo: ImageTk.PhotoImage | None = None

        self.root = master or tk.Tk()
        self.root.title("ScreenSpy - screen calibration")
        self._build_widgets()

    def _build_widgets(self) -> None:
        self._photo = frame_to_photo(self.frame, self.view_bounds)
        self.view_size = Size(self._photo.width(), self._photo.height())

        self.canvas = tk.Canvas(
            self.root,
            width=self.view_size.width,
            height=self.view_size.height,
            highlightthickness=0,
        )
        self.canvas.pack(padx=8, pady=8)
        self.canvas.create_image(0, 0, anchor="nw", image=self._photo)
        self.canvas.bind("<Button-1>", self._on_click)

        controls = ttk.Frame(self.root)
        controls.pack(fill="x", padx=8)
        self.rectify_button = ttk.Button(
            controls, text="Rectify screen", command=self.apply, state="disabled"
        )
        self.rectify_button.pack(side="left")
        ttk.Button(controls, text="Reset corners", command=self.reset).pack(side="left", padx=6)

        self.status = tk.StringVar(value=INSTRUCTION)
        ttk.Label(self.root, textvariable=self.status).pack(fill="x", padx=8, pady=(4, 8))

        self.result_label = ttk.Label(self.root, anchor="center")
        self.result_label.pack(padx=8, pady=(0, 8))

    def _on_click(self, event: tk.Event) -> None:
        self.add_point(event.x, event.y)

    def add_point(self, x: int, y: int) -> None:
        """Record a corner from a click in view coordinates."""
        if len(self.points) == 4:
            return
        x = min(max(x, 0), self.view_size.width - 1)
        y = min(max(y, 0), self.view_size.height - 1)
        self.points.append(
            NormalizedPoint(x / (self.view_size.width - 1), y / (self.view_size.height - 1))
        )
        self._draw_marker(x, y, CORNER_LABELS[len(self.points) - 1])
        if len(self.points) == 4:
            self.rectify_button.configure(state="normal")
            self._set_status("Four corners set. Rectify, or reset and try again.")
        else:
            self._set_status(f"{len(self.points)} of 4 corners set.")

    def _draw_marker(self, x: int, y: int, label: str) -> None:
        self.canvas.create_oval(
            x - CORNER_RADIUS,
            y - CORNER_RADIUS,
            x + CORNER_RADIUS,
            y + CORNER_RADIUS,
            outline="#00ff88",
            width=2,
            tags="corner",
        )
        self.canvas.create_text(
            x + CORNER_RADIUS + 6, y, text=label, fill="#00ff88", anchor="w", tags="corner"
        )

    def reset(self) -> None:
        self.points.clear()
        self.profile = None
        self.rectified = None
        self.canvas.delete("corner")
        self.result_label.configure(image="")
        self._result_photo = None
        self.rectify_button.configure(state="disabled")
        self._set_status(INSTRUCTION)

    def apply(self) -> Frame | None:
        """Build the profile and show the flattened screen. Bad corners are reported."""
        if len(self.points) != 4:
            return None
        try:
            profile = ScreenProfile.from_points(self.profile_name, self.points)
            rectified = rectify(self.frame, profile)
        except ScreenSpyError as error:
            self._set_status(f"invalid calibration - {error}")
            return None
        self.profile = profile
        self.rectified = rectified
        self._show_result(rectified)
        self._set_status(f"rectified {self.frame.size} frame to {rectified.size} screen image")
        if self.on_calibrated is not None:
            self.on_calibrated(profile, rectified)
        return rectified

    def _show_result(self, rectified: Frame) -> None:
        bounds = Size(self.view_bounds.width, max(1, self.view_bounds.height // 2))
        preview = rectified.derive(fit_preview(rectified.image, bounds))
        self._result_photo = frame_to_photo(preview, bounds)
        self.result_label.configure(image=self._result_photo)

    def _set_status(self, message: str) -> None:
        self.status.set(message)

    def run(self) -> None:
        self.root.mainloop()
