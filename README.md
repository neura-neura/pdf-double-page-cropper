<p align="center">
  <img src="assets/logo-preview.png" alt="PDF Double Page Cropper logo" width="112">
</p>

# PDF Double Page Cropper

Windows TUI utility to split PDF spreads into ordered single pages while preserving OCR, searchable text, vector content, and images whenever the source PDF already contains them.

## What it does

- Splits each PDF sheet into two pages.
- Keeps the output in reading order: left-to-right or right-to-left.
- Supports processing only a page range while leaving the rest of the PDF unchanged.
- Preserves PDF-level text and OCR because the split is done with PyMuPDF at PDF level instead of rasterizing pages.
- Supports Spanish, English, and Simplified Chinese in both TUI and CLI.
- Remembers the last selected input path, output path, range, order, and language.
- Accepts paths with or without quotes.
- Automatically opens the output folder with the generated PDF selected after a successful run.

## Example

If the source PDF contains:

- page 1: left side = logical page 1, right side = logical page 2
- page 2: left side = logical page 3, right side = logical page 4

The output PDF becomes:

- page 1
- page 2
- page 3
- page 4

## Requirements

- Windows 10 or Windows 11
- Python 3.12 or newer for source builds

## End-user install

### Option 1: Windows installer

Use the generated installer:

- `PDFDoublePageCropperSetup.exe`

The installer:

- installs the app under `%LOCALAPPDATA%\Programs\PDF Double Page Cropper`
- adds a Start Menu shortcut
- can optionally create a Desktop shortcut
- installs a normal app entry with uninstaller support

### Option 2: Portable executable

You can also run the standalone executable directly:

- `PDFDoublePageCropper.exe`

## Using the app

### TUI

Run:

```powershell
PDFDoublePageCropper.exe
```

Or if installed from source:

```powershell
.\venv\Scripts\pdf-double-page-cropper.exe
```

In the TUI you can:

- type or paste the input/output paths
- drag a PDF path into the input field
- choose the output order
- choose the language
- leave the range blank to process all pages

### CLI

Spanish:

```powershell
.\venv\Scripts\python .\main.py --input "\"D:\ruta con espacios\archivo.pdf\"" --output "\"D:\ruta con espacios\archivo_ordenado.pdf\"" --range "3-10" --order lr --language es
```

English:

```powershell
.\venv\Scripts\python .\main.py --input "\"D:\path with spaces\file.pdf\"" --output "\"D:\path with spaces\file_ordered.pdf\"" --range "3-10" --order lr --language en
```

Simplified Chinese:

```powershell
.\venv\Scripts\python .\main.py --input "\"D:\带空格的路径\文件.pdf\"" --output "\"D:\带空格的路径\文件_已排序.pdf\"" --range "3-10" --order lr --language zh
```

## Range syntax

- blank: split all pages
- `3-10`: split only pages 3 through 10
- `1-3,8,12-`: supports multiple blocks and open-ended ranges

Pages outside the selected range are copied unchanged to the final PDF.

## Output order

- `lr`: left page first, then right page
- `rl`: right page first, then left page

## OCR and text preservation

This project uses PyMuPDF and `show_pdf_page(..., clip=...)` to crop the original PDF content directly.

That means:

- searchable text remains searchable if it already existed
- OCR remains intact if it already existed
- vector graphics remain vector graphics
- image-only PDFs remain image-only PDFs

## Project structure

- `main.py`: CLI entrypoint
- `pdf_double_page_cropper/__main__.py`: app bootstrap
- `pdf_double_page_cropper/tui.py`: TUI and workflow
- `pdf_double_page_cropper/processor.py`: PDF splitting engine
- `pdf_double_page_cropper/localization.py`: translations
- `pdf_double_page_cropper/preferences.py`: persisted preferences
- `scripts/build_windows_exe.py`: builds icon assets and one-file executable
- `scripts/build_windows_installer.py`: builds the installer
- `scripts/pdf_double_page_cropper_installer.iss`: Inno Setup installer script
- `tests/`: automated tests

## Development setup

Create the environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Install the package with dev dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install -e .[dev]
```

Run tests:

```powershell
python -m unittest discover -s tests -v
```

Run the TUI from source:

```powershell
python .\main.py
```

## Build the portable executable

Install build dependencies:

```powershell
.\venv\Scripts\python -m pip install -e .[build]
```

Build:

```powershell
.\venv\Scripts\python .\scripts\build_windows_exe.py
```

Artifacts:

- `assets/app.ico`
- `assets/logo-preview.png`
- `dist/PDFDoublePageCropper.exe`

## Build the installer

Install Inno Setup 6 first.

If you already use `winget`:

```powershell
winget install --id JRSoftware.InnoSetup --exact --accept-package-agreements --accept-source-agreements
```

Then build the installer:

```powershell
.\venv\Scripts\python .\scripts\build_windows_installer.py
```

Artifacts:

- `dist/PDFDoublePageCropper.exe`
- `dist/PDFDoublePageCropperSetup.exe`

## Publish a new release manually

Typical flow:

1. Update version numbers if needed.
2. Run tests.
3. Build `PDFDoublePageCropper.exe`.
4. Build `PDFDoublePageCropperSetup.exe`.
5. Create a GitHub release and attach both files.

## Security / repository hygiene

This repository is meant to stay public-safe:

- `venv/`, `build/`, `dist/`, and `.egg-info/` are ignored
- no API keys, tokens, or local environment files should be committed
- the project does not require any secret to build or run locally

## Troubleshooting

### The TUI says processing started but I do not see the final message

Use the latest build. This was fixed in the current version.

### Dragging a file path into the input field broke the app

Use the latest build. Incomplete drag/drop path fragments are now handled safely.

### The generated PDF exists but I want to open it quickly

After a successful run, the app opens the output folder with the file selected automatically.

### The input and output files are the same

The app rejects that on purpose. Choose a different output path.

## License

MIT. See [LICENSE](LICENSE).
