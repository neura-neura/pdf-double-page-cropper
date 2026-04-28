from __future__ import annotations

import argparse
import sys

from .localization import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES, tr
from .processor import split_pdf
from .tui import PdfDoublePageCropperApp


def build_parser(language: str = DEFAULT_LANGUAGE) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=tr(language, "parser_description"))
    parser.add_argument("--input", help=tr(language, "parser_input_help"))
    parser.add_argument("--output", help=tr(language, "parser_output_help"))
    parser.add_argument(
        "--range",
        dest="page_range",
        default="",
        help=tr(language, "parser_range_help"),
    )
    parser.add_argument(
        "--order",
        choices=("lr", "rl"),
        default="lr",
        help=tr(language, "parser_order_help"),
    )
    parser.add_argument(
        "--language",
        choices=SUPPORTED_LANGUAGES,
        default=DEFAULT_LANGUAGE,
        help=tr(language, "parser_language_help"),
    )
    return parser


def main() -> int:
    raw_args = sys.argv[1:]
    explicit_language = any(
        argument == "--language" or argument.startswith("--language=")
        for argument in raw_args
    )

    pre_parser = argparse.ArgumentParser(add_help=False)
    pre_parser.add_argument("--language", choices=SUPPORTED_LANGUAGES, default=DEFAULT_LANGUAGE)
    pre_args, _ = pre_parser.parse_known_args()

    parser = build_parser(pre_args.language)
    args = parser.parse_args()
    language = args.language

    cli_requested = any(
        [
            args.input,
            args.output,
            bool(args.page_range),
            args.order != "lr",
        ]
    )

    if not cli_requested:
        app_language = language if explicit_language else None
        PdfDoublePageCropperApp(language=app_language).run()
        return 0

    if not args.input or not args.output:
        parser.error(tr(language, "parser_cli_missing"))

    try:
        summary = split_pdf(
            input_path=args.input,
            output_path=args.output,
            page_range=args.page_range,
            order=args.order,
            language=language,
        )
    except Exception as exc:
        print(tr(language, "error_prefix", message=str(exc)), file=sys.stderr)
        return 1

    print(
        tr(
            language,
            "done_summary",
            original_pages=summary.original_pages,
            output_pages=summary.output_pages,
        )
    )
    print(tr(language, "output_file", path=summary.output_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
