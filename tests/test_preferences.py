from __future__ import annotations

import asyncio
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from reportlab.pdfgen import canvas
from textual.widgets import Button, Input, Log, RadioButton, Static

from pdf_double_page_cropper.preferences import AppPreferences, load_preferences, save_preferences
from pdf_double_page_cropper.tui import PdfDoublePageCropperApp, build_suggested_output_path


class PreferencesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = Path(tempfile.mkdtemp(prefix="pdf-cropper-prefs-"))
        self.preferences_path = self.temp_dir / "preferences.json"

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_save_and_load_preferences(self) -> None:
        original = AppPreferences(
            input_path=r'"D:\Docs\input.pdf"',
            output_path=r'"D:\Docs\output.pdf"',
            page_range="3-10",
            order="rl",
            language="es",
            last_suggested_output=r"D:\Docs\input_ordenado.pdf",
        )

        save_preferences(original, self.preferences_path)
        loaded = load_preferences(self.preferences_path)

        self.assertEqual(loaded, original)

    def test_tui_restores_saved_preferences(self) -> None:
        save_preferences(
            AppPreferences(
                input_path=r'"D:\Docs\input.pdf"',
                output_path=r"D:\Docs\custom.pdf",
                page_range="2-5",
                order="rl",
                language="en",
                last_suggested_output=r"D:\Docs\input_ordered.pdf",
            ),
            self.preferences_path,
        )

        async def scenario() -> None:
            app = PdfDoublePageCropperApp(preferences_path=self.preferences_path)
            async with app.run_test(size=(120, 40)) as pilot:
                await pilot.pause()
                self.assertEqual(app.query_one("#input_path", Input).value, r'"D:\Docs\input.pdf"')
                self.assertEqual(app.query_one("#output_path", Input).value, r"D:\Docs\custom.pdf")
                self.assertEqual(app.query_one("#range_input", Input).value, "2-5")
                self.assertTrue(app.query_one("#order_rl", RadioButton).value)
                self.assertTrue(app.query_one("#lang_en", RadioButton).value)

        asyncio.run(scenario())

    def test_tui_updates_status_logs_and_reveals_output_when_processing_finishes(self) -> None:
        source_pdf = self.temp_dir / "source.pdf"
        output_pdf = self.temp_dir / "result.pdf"
        pdf = canvas.Canvas(str(source_pdf), pagesize=(600, 400))
        pdf.setFont("Helvetica", 24)
        pdf.drawString(50, 200, "LEFT-1")
        pdf.drawString(350, 200, "RIGHT-2")
        pdf.showPage()
        pdf.save()

        async def scenario() -> None:
            with patch.object(PdfDoublePageCropperApp, "_reveal_output_file", return_value=True) as reveal_mock:
                app = PdfDoublePageCropperApp(language="zh", preferences_path=self.preferences_path)
                async with app.run_test(size=(120, 40)) as pilot:
                    app.query_one("#input_path", Input).value = str(source_pdf)
                    await pilot.pause()
                    app.query_one("#output_path", Input).value = str(output_pdf)
                    await pilot.pause()
                    app.query_one("#process_button", Button).press()
                    for _ in range(30):
                        await pilot.pause(0.1)

                    self.assertTrue(output_pdf.exists())
                    self.assertIn("完成", str(app.query_one("#status_line", Static).content))
                    log_text = "\n".join(str(line) for line in app.query_one("#event_log", Log).lines)
                    self.assertIn("完成", log_text)
                    self.assertIn(str(output_pdf), log_text)
                    self.assertIn("已打开输出文件夹", log_text)

                self.assertEqual(reveal_mock.call_count, 1)
                self.assertEqual(reveal_mock.call_args.args[0], output_pdf)

        asyncio.run(scenario())

    def test_build_suggested_output_path_preserves_quotes(self) -> None:
        suggested = build_suggested_output_path(r'"D:\Docs\my file.pdf"')
        self.assertEqual(suggested, r'"D:\Docs\my file_ordered.pdf"')

    def test_build_suggested_output_path_ignores_incomplete_roots(self) -> None:
        self.assertEqual(build_suggested_output_path("D"), "")
        self.assertEqual(build_suggested_output_path("D:"), "")
        self.assertEqual(build_suggested_output_path("D:\\"), "")

    def test_tui_clears_invalid_saved_suggestion_on_mount(self) -> None:
        save_preferences(
            AppPreferences(
                input_path="D:\\",
                output_path=r"D_ordered.pdf",
                page_range="",
                order="lr",
                language="zh",
                last_suggested_output=r"D_ordered.pdf",
            ),
            self.preferences_path,
        )

        async def scenario() -> None:
            app = PdfDoublePageCropperApp(preferences_path=self.preferences_path)
            async with app.run_test(size=(120, 40)) as pilot:
                await pilot.pause()
                self.assertEqual(app.query_one("#input_path", Input).value, "D:\\")
                self.assertEqual(app.query_one("#output_path", Input).value, "")

        asyncio.run(scenario())

    def test_reveal_output_file_uses_explorer_select_command(self) -> None:
        output_pdf = self.temp_dir / "result file.pdf"
        output_pdf.touch()
        app = PdfDoublePageCropperApp(preferences_path=self.preferences_path)

        with patch("pdf_double_page_cropper.tui.os.name", "nt"), patch(
            "pdf_double_page_cropper.tui.subprocess.Popen"
        ) as popen_mock:
            revealed = app._reveal_output_file(output_pdf)

        self.assertTrue(revealed)
        expected = f'explorer.exe /select,"{output_pdf.resolve()}"'
        popen_mock.assert_called_once_with(expected)


if __name__ == "__main__":
    unittest.main()
