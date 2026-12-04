import sys

import bpy
from bpy.types import Context
from specklepy.api.connector_versions import get_latest_version

# Get current version from ADDON_INFO
from ... import ADDON_INFO


def _latest_release():
    """The latest version number and its download url for the running platform"""
    if sys.platform == "darwin":
        latest = get_latest_version("blender-mac", False)
        return latest.number, latest.url

    latest = get_latest_version("blender", False)
    if sys.platform == "win32":
        return latest.number, latest.url

    # No installer elsewhere, so offer the zip for a manual install
    return latest.number, latest.build_artifact


class SPECKLE_OT_version_check(bpy.types.Operator):
    """Operator for checking if a newer version of the Speckle Blender connector is available"""

    bl_idname = "speckle.version_check"
    bl_label = "Check for Updates"
    bl_description = (
        "Check if a newer version of the Speckle Blender connector is available"
    )

    def execute(self, context: Context) -> set[str]:
        wm = context.window_manager

        # Reset previous state
        wm.update_available = False
        wm.latest_version = ""
        wm.update_url = ""

        try:
            current_version = ADDON_INFO["version"]
            current_version_str = (
                f"{current_version[0]}.{current_version[1]}.{current_version[2]}"
            )

            latest_version_str, update_url = _latest_release()

            if latest_version_str == current_version_str:
                self.report({"INFO"}, "You have the latest version")
            elif update_url:
                wm.update_available = True
                wm.latest_version = latest_version_str
                wm.update_url = str(update_url)
                self.report({"INFO"}, f"Update available: v{latest_version_str}")
            else:
                self.report(
                    {"INFO"},
                    f"v{latest_version_str} is out, with no download for this platform",
                )

        except Exception as e:
            # This runs unprompted at startup, so a failed check stays out of the UI
            print(f"[Speckle] Failed to check for updates: {e}")

        return {"FINISHED"}
