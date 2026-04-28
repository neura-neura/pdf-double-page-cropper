from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import cast

from textual import on, work
from textual.app import App, ComposeResult
from textual.containers import Center, Horizontal, VerticalGroup, VerticalScroll
from textual.widgets import Button, Footer, Header, Input, Label, Log, RadioButton, RadioSet, Static
from textual.worker import Worker, WorkerState

from .localization import DEFAULT_LANGUAGE, LANGUAGE_BUTTON_LABELS, Language, SUPPORTED_LANGUAGES, get_language, tr
from .preferences import AppPreferences, get_preferences_path, load_preferences, save_preferences
from .processor import SplitSummary, normalize_path_text, split_pdf


def build_suggested_output_path(raw_input: str) -> str:
    normalized_input = normalize_path_text(raw_input)
    if not normalized_input:
        return ""

    source_path = Path(normalized_input)
    if _is_incomplete_path_for_suggestion(normalized_input, source_path):
        return ""

    ordered_name = f"{source_path.stem or source_path.name}_ordered.pdf"
    try:
        suggested = str(source_path.with_name(ordered_name))
    except ValueError:
        return ""

    stripped = raw_input.strip()
    if len(stripped) >= 2 and stripped[0] == stripped[-1] and stripped[0] in {'"', "'"}:
        return f"{stripped[0]}{suggested}{stripped[0]}"
    return suggested


def _is_incomplete_path_for_suggestion(normalized_input: str, source_path: Path) -> bool:
    if len(normalized_input) == 1 and normalized_input.isalpha():
        return True
    if normalized_input.endswith((":", "\\", "/")):
        return True
    if not source_path.name:
        return True
    return False


class PdfDoublePageCropperApp(App[None]):
    CSS = """
    Screen {
        layout: vertical;
    }

    #body {
        height: 1fr;
        padding: 1 2;
    }

    Center {
        width: 100%;
    }

    #form {
        width: 100%;
        max-width: 100;
    }

    .field-label {
        margin: 1 0 0 0;
        text-style: bold;
    }

    Input {
        width: 100%;
    }

    RadioSet {
        width: 100%;
        border: round $surface;
        padding: 0 1;
    }

    #buttons {
        width: 100%;
        height: auto;
        margin: 1 0 0 0;
    }

    #buttons Button {
        width: 1fr;
    }

    #status_line {
        width: 100%;
        min-height: 1;
        margin: 1 0 0 0;
        color: $text-muted;
    }

    #status_line.-success {
        color: $success;
    }

    #status_line.-error {
        color: $error;
    }

    #event_log {
        width: 100%;
        height: 10;
        min-height: 8;
        margin: 1 0 1 0;
        border: round $primary;
    }
    """

    BINDINGS = [
        ("ctrl+c", "quit", "Quit"),
        ("escape", "quit", "Quit"),
    ]

    def __init__(
        self,
        language: Language | None = None,
        preferences_path: str | Path | None = None,
    ) -> None:
        super().__init__()
        self._preferences_path = get_preferences_path(preferences_path)
        self._preferences = load_preferences(self._preferences_path)
        self._language = get_language(language) if language is not None else self._preferences.language
        self._preferences.language = self._language
        self._last_suggested_output = self._preferences.last_suggested_output
        self._active_worker: Worker[SplitSummary] | None = None
        self._processing = False

    @property
    def language(self) -> Language:
        return self._language

    def compose(self) -> ComposeResult:
        self._apply_title()

        yield Header(show_clock=True)
        with VerticalScroll(id="body"):
            with Center():
                with VerticalGroup(id="form"):
                    yield Label(tr(self.language, "input_label"), id="input_label", classes="field-label")
                    yield Input(
                        value=self._preferences.input_path,
                        placeholder=tr(self.language, "input_placeholder"),
                        id="input_path",
                    )
                    yield Label(tr(self.language, "output_label"), id="output_label", classes="field-label")
                    yield Input(
                        value=self._preferences.output_path,
                        placeholder=tr(self.language, "output_placeholder"),
                        id="output_path",
                    )
                    yield Label(tr(self.language, "range_label"), id="range_label", classes="field-label")
                    yield Input(
                        value=self._preferences.page_range,
                        placeholder=tr(self.language, "range_placeholder"),
                        id="range_input",
                    )
                    yield Label(tr(self.language, "order_label"), id="order_label", classes="field-label")
                    with RadioSet(id="order_set"):
                        yield RadioButton(
                            tr(self.language, "order_lr"),
                            value=self._preferences.order == "lr",
                            id="order_lr",
                        )
                        yield RadioButton(
                            tr(self.language, "order_rl"),
                            value=self._preferences.order == "rl",
                            id="order_rl",
                        )
                    yield Label(tr(self.language, "language_label"), id="language_label", classes="field-label")
                    with RadioSet(id="language_set"):
                        for option in SUPPORTED_LANGUAGES:
                            yield RadioButton(
                                LANGUAGE_BUTTON_LABELS[option],
                                value=self.language == option,
                                id=f"lang_{option}",
                            )
                    with Horizontal(id="buttons"):
                        yield Button(tr(self.language, "process_button"), variant="primary", id="process_button")
                        yield Button(tr(self.language, "exit_button"), id="exit_button")
                    yield Static("", id="status_line")
                    yield Log(highlight=False, auto_scroll=True, id="event_log")
        yield Footer()

    def on_mount(self) -> None:
        self._apply_language_to_widgets()
        self._sync_output_suggestion(self.query_one("#input_path", Input).value)
        self._set_status(tr(self.language, "status_ready"))
        self._log_message(tr(self.language, "startup_hint"))
        self.query_one("#input_path", Input).focus()
        self._persist_preferences()

    def action_quit(self) -> None:
        self._persist_preferences()
        self.exit()

    def on_unmount(self) -> None:
        self._persist_preferences()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "process_button":
            self._start_processing()
        elif event.button.id == "exit_button":
            self.action_quit()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "input_path":
            self._preferences.input_path = event.value
            self._sync_output_suggestion(event.value)
        elif event.input.id == "output_path":
            self._preferences.output_path = event.value
        elif event.input.id == "range_input":
            self._preferences.page_range = event.value
        self._persist_preferences()

    @on(RadioSet.Changed, "#order_set")
    def _on_order_changed(self, event: RadioSet.Changed) -> None:
        self._preferences.order = "rl" if event.pressed.id == "order_rl" else "lr"
        self._persist_preferences()

    @on(RadioSet.Changed, "#language_set")
    def _on_language_changed(self, event: RadioSet.Changed) -> None:
        pressed_id = event.pressed.id or f"lang_{DEFAULT_LANGUAGE}"
        self._language = get_language(pressed_id.removeprefix("lang_"))
        self._preferences.language = self.language
        self._apply_language_to_widgets()
        self._persist_preferences()

    @on(Worker.StateChanged)
    def _on_worker_state_changed(self, event: Worker.StateChanged) -> None:
        if event.worker is not self._active_worker:
            return

        if event.state in {WorkerState.PENDING, WorkerState.RUNNING}:
            return

        self._active_worker = None
        self._processing = False
        self._set_form_disabled(False)

        if event.state == WorkerState.SUCCESS:
            self._handle_success(cast(SplitSummary, event.worker.result))
            return

        if event.state == WorkerState.ERROR:
            error = event.worker.error or RuntimeError("Unknown worker error")
            self._handle_error(str(error))
            return

        if event.state == WorkerState.CANCELLED:
            self._handle_error("Cancelled.")

    @work(thread=True, exclusive=True, exit_on_error=False)
    def _run_split(
        self,
        input_path: str,
        output_path: str,
        page_range: str,
        order: str,
        language: Language,
    ) -> SplitSummary:
        return split_pdf(
            input_path=input_path,
            output_path=output_path,
            page_range=page_range,
            order=cast("str", order),
            language=language,
        )

    def _start_processing(self) -> None:
        if self._processing:
            return

        input_path = self.query_one("#input_path", Input).value
        output_path = self.query_one("#output_path", Input).value
        page_range = self.query_one("#range_input", Input).value
        order = "rl" if self.query_one("#order_rl", RadioButton).value else "lr"

        if not normalize_path_text(input_path) or not normalize_path_text(output_path):
            message = tr(self.language, "missing_paths")
            self._handle_error(message)
            return

        self._preferences.input_path = input_path
        self._preferences.output_path = output_path
        self._preferences.page_range = page_range
        self._preferences.order = order
        self._preferences.language = self.language
        self._persist_preferences()

        self._processing = True
        self._set_form_disabled(True)
        processing_message = tr(self.language, "status_processing")
        self._set_status(processing_message)
        self._log_message(processing_message)
        self._active_worker = self._run_split(
            input_path=input_path,
            output_path=output_path,
            page_range=page_range,
            order=order,
            language=self.language,
        )

    def _handle_success(self, summary: SplitSummary) -> None:
        summary_message = tr(
            self.language,
            "done_summary",
            original_pages=summary.original_pages,
            output_pages=summary.output_pages,
        )
        self._set_status(summary_message, success=True)
        self._log_message(summary_message)
        if summary.split_source_pages:
            split_pages = ", ".join(str(page) for page in summary.split_source_pages)
            self._log_message(tr(self.language, "split_pages", pages=split_pages))
        if summary.untouched_source_pages:
            untouched_pages = ", ".join(str(page) for page in summary.untouched_source_pages)
            self._log_message(tr(self.language, "untouched_pages", pages=untouched_pages))
        self._log_message(tr(self.language, "output_file", path=summary.output_path))
        self._reveal_output_file_with_feedback(summary.output_path)
        self.notify(summary_message, title=tr(self.language, "success_title"), severity="information")

    def _handle_error(self, message: str) -> None:
        rendered = tr(self.language, "error_prefix", message=message)
        self._set_status(rendered, error=True)
        self._log_message(rendered)
        self.notify(rendered, title=tr(self.language, "error_title"), severity="error")

    def _apply_title(self) -> None:
        self.title = tr(self.language, "app_title")
        self.sub_title = tr(self.language, "app_subtitle")

    def _apply_language_to_widgets(self) -> None:
        self._apply_title()
        self.query_one("#input_label", Label).update(tr(self.language, "input_label"))
        self.query_one("#output_label", Label).update(tr(self.language, "output_label"))
        self.query_one("#range_label", Label).update(tr(self.language, "range_label"))
        self.query_one("#order_label", Label).update(tr(self.language, "order_label"))
        self.query_one("#language_label", Label).update(tr(self.language, "language_label"))

        input_widget = self.query_one("#input_path", Input)
        input_widget.placeholder = tr(self.language, "input_placeholder")
        output_widget = self.query_one("#output_path", Input)
        output_widget.placeholder = tr(self.language, "output_placeholder")
        range_widget = self.query_one("#range_input", Input)
        range_widget.placeholder = tr(self.language, "range_placeholder")

        self.query_one("#order_lr", RadioButton).label = tr(self.language, "order_lr")
        self.query_one("#order_rl", RadioButton).label = tr(self.language, "order_rl")
        self.query_one("#process_button", Button).label = tr(self.language, "process_button")
        self.query_one("#exit_button", Button).label = tr(self.language, "exit_button")
        self.refresh(layout=True)

    def _set_form_disabled(self, disabled: bool) -> None:
        for widget_id in (
            "#input_path",
            "#output_path",
            "#range_input",
            "#order_set",
            "#language_set",
            "#process_button",
        ):
            self.query_one(widget_id).disabled = disabled

    def _set_status(self, message: str, *, success: bool = False, error: bool = False) -> None:
        status_line = self.query_one("#status_line", Static)
        status_line.update(message)
        status_line.remove_class("-success")
        status_line.remove_class("-error")
        if success:
            status_line.add_class("-success")
        elif error:
            status_line.add_class("-error")

    def _log_message(self, message: str) -> None:
        self.query_one("#event_log", Log).write_line(message)

    def _persist_preferences(self) -> None:
        self._preferences.language = self.language
        self._preferences.last_suggested_output = self._last_suggested_output
        try:
            save_preferences(self._preferences, self._preferences_path)
        except OSError:
            pass

    def _sync_output_suggestion(self, input_value: str) -> None:
        output_widget = self.query_one("#output_path", Input)
        current_output = output_widget.value
        suggestion = build_suggested_output_path(input_value)
        if not current_output or current_output == self._last_suggested_output:
            self._last_suggested_output = suggestion
            self._preferences.last_suggested_output = suggestion
            if current_output != suggestion:
                output_widget.value = suggestion
        else:
            self._preferences.last_suggested_output = self._last_suggested_output

    def _reveal_output_file_with_feedback(self, output_path: Path) -> None:
        try:
            if self._reveal_output_file(output_path):
                self._log_message(tr(self.language, "opened_output_folder"))
        except OSError as exc:
            self._log_message(tr(self.language, "open_output_folder_failed", message=str(exc)))

    def _reveal_output_file(self, output_path: Path) -> bool:
        resolved_path = output_path.resolve()
        if os.name == "nt":
            command = f'explorer.exe /select,"{resolved_path}"'
            subprocess.Popen(command)
            return True
        return False
