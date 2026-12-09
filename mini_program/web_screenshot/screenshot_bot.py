import logging
import threading
import time
from dataclasses import dataclass
from typing import Final, Optional, Union

import pygetwindow as gw
import pyperclip
from pynput import keyboard
from pynput.keyboard import Controller, Key

# --- Configuration Constants ---
DEFAULT_LIVE_SERVER_DELAY: Final[float] = 4.0
DEFAULT_BROWSER_LOAD_DELAY: Final[float] = 4.0
DEFAULT_DEVTOOLS_DELAY: Final[float] = 2.0
DEFAULT_COMMAND_MENU_DELAY: Final[float] = 1.0
DEFAULT_SEARCH_DELAY: Final[float] = 1.0
DEFAULT_SCREENSHOT_DELAY: Final[float] = 3.0
DEFAULT_SAVE_DIALOG_DELAY: Final[float] = 2.0
DEFAULT_SAVE_DELAY: Final[float] = 2.0

# pynput hotkey syntax uses <ctrl>, <shift>, <alt>, <cmd>, <esc>
DEFAULT_HOTKEY: Final[str] = "<ctrl>+<shift>+t"
DEFAULT_EXIT_HOTKEY: Final[str] = "<esc>"
DEFAULT_COMMAND_TEXT: Final[str] = "Сделать полноразмерный скриншот"
DEFAULT_FILENAME: Final[str] = "preview"

KeySpec = Union[Key, str]


@dataclass(frozen=True)
class ScreenshotConfig:
    """Immutable configuration for screenshot automation delays and hotkeys."""

    live_server_delay: float = DEFAULT_LIVE_SERVER_DELAY
    browser_load_delay: float = DEFAULT_BROWSER_LOAD_DELAY
    devtools_delay: float = DEFAULT_DEVTOOLS_DELAY
    command_menu_delay: float = DEFAULT_COMMAND_MENU_DELAY
    search_delay: float = DEFAULT_SEARCH_DELAY
    screenshot_delay: float = DEFAULT_SCREENSHOT_DELAY
    save_dialog_delay: float = DEFAULT_SAVE_DIALOG_DELAY
    save_delay: float = DEFAULT_SAVE_DELAY

    hotkey: str = DEFAULT_HOTKEY
    exit_hotkey: str = DEFAULT_EXIT_HOTKEY

    command_text: str = DEFAULT_COMMAND_TEXT
    filename: str = DEFAULT_FILENAME


class LiveServerScreenshotter:
    """Production-grade automation engine for VS Code Live Server full-size screenshots.

    Uses pynput for input simulation and global hotkeys, paired with deterministic
    window focus, polling loops, clipboard injection, and strict error handling.
    """

    def __init__(self, config: Optional[ScreenshotConfig] = None) -> None:
        self.config: ScreenshotConfig = config or ScreenshotConfig()
        self.is_running: bool = True
        self._workflow_lock: threading.Lock = threading.Lock()
        self._stop_event: threading.Event = threading.Event()
        self._kbd: Controller = Controller()
        self._hotkey_listener: Optional[keyboard.GlobalHotKeys] = None

        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%H:%M:%S",
        )
        self.logger = logging.getLogger(self.__class__.__name__)

    @staticmethod
    def _pause(duration: float) -> None:
        """Wait for a configurable amount of time safely."""
        time.sleep(duration)

    def _press_key(self, key: KeySpec, hold_time: float = 0.05) -> None:
        """Press and release a single key or character with a brief hold."""
        self._kbd.press(key)
        time.sleep(hold_time)
        self._kbd.release(key)
        time.sleep(0.05)

    def _hotkey(self, *keys: KeySpec, step_delay: float = 0.05) -> None:
        """Press a key combination in order and release in reverse order."""
        for key in keys:
            self._kbd.press(key)
            time.sleep(step_delay)
        for key in reversed(keys):
            self._kbd.release(key)
            time.sleep(step_delay)

    def _release_all_modifiers(self) -> None:
        """Explicitly release common modifier keys to clear stuck keyboard states."""
        modifiers: list[KeySpec] = [
            Key.ctrl,
            Key.ctrl_l,
            Key.ctrl_r,
            Key.shift,
            Key.shift_l,
            Key.shift_r,
            Key.alt,
            Key.alt_l,
            Key.alt_r,
            Key.cmd,
            Key.cmd_l,
            Key.cmd_r,
        ]
        for modifier in modifiers:
            try:
                self._kbd.release(modifier)
            except Exception:
                pass

    def _focus_window_by_title(self, title_keyword: str, timeout: float = 10.0) -> bool:
        """Deterministic polling loop to find and focus a window containing the title keyword."""
        start_time = time.time()
        self.logger.info(f"Polling for window containing keyword: '{title_keyword}'...")

        while time.time() - start_time < timeout:
            try:
                windows = gw.getWindowsWithTitle(title_keyword)
                if windows:
                    target_window = windows[0]
                    if target_window.isMinimized:
                        target_window.restore()
                    target_window.activate()
                    time.sleep(0.3)
                    self.logger.info(f"Successfully focused window: {target_window.title}")
                    return True
            except Exception as e:
                self.logger.debug(f"Window search iteration error: {e}")
            time.sleep(0.5)

        self.logger.warning(f"Timeout reached: Window with keyword '{title_keyword}' not found.")
        return False

    def _paste_text(self, text: str) -> None:
        """Safely paste Unicode / Cyrillic text via clipboard injection and Ctrl+V."""
        try:
            pyperclip.copy(text)
            self._pause(0.3)
            self._hotkey(Key.ctrl, "v")
            self._pause(0.3)
        except Exception as e:
            self.logger.error(f"Failed to paste text via clipboard: {e}")
            raise

    def _start_live_server(self) -> None:
        """Trigger Live Server chord (Alt + L + O) with explicit separate down/up steps."""
        self.logger.info("Triggering Live Server chord (Alt + L + O)...")

        if not self._focus_window_by_title("Visual Studio Code", timeout=5.0):
            self.logger.warning("VS Code window title not explicitly matched; proceeding with current focus.")

        self._kbd.press(Key.alt)
        time.sleep(0.1)

        self._press_key("l", hold_time=0.05)
        time.sleep(0.1)

        self._press_key("o", hold_time=0.05)
        time.sleep(0.1)

        self._kbd.release(Key.alt)
        self._pause(self.config.live_server_delay)

    def _open_devtools(self) -> None:
        """Open browser Developer Tools using deterministic focus verification."""
        self.logger.info("Waiting for browser window to acquire focus...")

        if not self._focus_window_by_title("localhost", timeout=6.0):
            self._focus_window_by_title("127.0.0.1", timeout=3.0)

        self.logger.info("Opening browser DevTools...")
        self._hotkey(Key.ctrl, Key.shift, "i")
        self._pause(self.config.devtools_delay)

    def _open_command_menu(self) -> None:
        """Open the DevTools Command Menu."""
        self.logger.info("Opening DevTools Command Menu...")
        self._hotkey(Key.ctrl, Key.shift, "p")
        self._pause(self.config.command_menu_delay)

    def _search_screenshot_command(self) -> None:
        """Search for the full-size screenshot command using clipboard injection."""
        self.logger.info("Searching screenshot command...")
        self._paste_text(self.config.command_text)
        self._pause(self.config.search_delay)

    def _capture_screenshot(self) -> None:
        """Execute the full-size screenshot command."""
        self.logger.info("Executing full-size screenshot command...")
        self._press_key(Key.enter)
        self._pause(self.config.screenshot_delay)

    def _save_screenshot(self) -> None:
        """Save the generated screenshot using clipboard-injected filename."""
        self.logger.info("Saving screenshot file...")
        self._pause(self.config.save_dialog_delay)

        self._paste_text(self.config.filename)
        self._pause(0.5)

        self._press_key(Key.enter)
        self._pause(self.config.save_delay)
        self.logger.info("Screenshot save command completed successfully.")

    def execute_workflow(self) -> None:
        """Execute the complete screenshot automation sequence safely inside a guarded thread lock."""
        if not self._workflow_lock.acquire(blocking=False):
            self.logger.warning("Screenshot automation sequence is already in progress.")
            return

        try:
            self.logger.info("--- Screenshot Workflow Initiated ---")

            self.logger.info("Waiting 4.0s for startup keys to clear and releasing modifiers...")
            self._release_all_modifiers()
            time.sleep(4.0)
            self._release_all_modifiers()

            self._start_live_server()

            self.logger.info(f"Waiting {self.config.browser_load_delay}s for browser to render and focus...")
            self._pause(self.config.browser_load_delay)

            self._open_devtools()
            self._open_command_menu()
            self._search_screenshot_command()
            self._capture_screenshot()
            self._save_screenshot()

            self.logger.info("--- Workflow Completed Successfully ---")

        except Exception as e:
            self.logger.exception(f"Critical error during screenshot automation workflow: {e}")
        finally:
            self._release_all_modifiers()
            self._workflow_lock.release()

    def _threaded_execute(self) -> None:
        """Wrapper to run workflow in a daemon thread keeping hotkey hooks responsive."""
        threading.Thread(target=self.execute_workflow, daemon=True).start()

    def stop(self) -> None:
        """Stop global hotkey listener and clean up hooks."""
        if not self.is_running:
            return
        self.logger.info("Stopping automation service...")
        self.is_running = False
        self._release_all_modifiers()
        if self._hotkey_listener is not None:
            try:
                self._hotkey_listener.stop()
            except Exception:
                pass
            self._hotkey_listener = None
        self._stop_event.set()

    def run(self) -> None:
        """Start listening for global hotkeys using pynput.keyboard.GlobalHotKeys."""
        self.logger.info("----------------------------------------")
        self.logger.info("Live Server Screenshotter Engine Running (pynput).")
        self.logger.info(f"Trigger Hotkey : {self.config.hotkey}")
        self.logger.info(f"Exit Hotkey    : {self.config.exit_hotkey}")
        self.logger.info("----------------------------------------")

        hotkeys = {
            self.config.hotkey: self._threaded_execute,
            self.config.exit_hotkey: self.stop,
        }

        self._hotkey_listener = keyboard.GlobalHotKeys(hotkeys)
        self._hotkey_listener.start()

        try:
            while not self._stop_event.wait(timeout=0.2):
                pass
        except KeyboardInterrupt:
            self.logger.info("Keyboard interrupt received. Terminating.")
        finally:
            self.stop()
            self.logger.info("Application successfully shutdown.")


if __name__ == "__main__":
    custom_config = ScreenshotConfig(
        live_server_delay=5.0,
        browser_load_delay=4.0,
        devtools_delay=2.0,
        command_menu_delay=1.0,
        search_delay=1.0,
        screenshot_delay=3.0,
        save_dialog_delay=2.0,
        save_delay=2.0,
    )

    screenshotter = LiveServerScreenshotter(custom_config)
    screenshotter.run()