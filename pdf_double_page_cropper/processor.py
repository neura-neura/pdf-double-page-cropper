from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import fitz

from .localization import DEFAULT_LANGUAGE, Language, tr

SplitOrder = Literal["lr", "rl"]


@dataclass(slots=True)
class SplitSummary:
    input_path: Path
    output_path: Path
    original_pages: int
    output_pages: int
    split_source_pages: list[int]
    untouched_source_pages: list[int]


def split_pdf(
    input_path: str | Path,
    output_path: str | Path,
    page_range: str | None = None,
    order: SplitOrder = "lr",
    language: Language = DEFAULT_LANGUAGE,
) -> SplitSummary:
    normalized_input = normalize_path_text(input_path)
    normalized_output = normalize_path_text(output_path)

    if not normalized_input:
        raise ValueError(tr(language, "error_missing_input_path"))
    if not normalized_output:
        raise ValueError(tr(language, "error_missing_output_path"))

    source_path = Path(normalized_input).expanduser().resolve()
    target_path = Path(normalized_output).expanduser().resolve()

    if not source_path.exists():
        raise FileNotFoundError(tr(language, "error_input_missing", path=source_path))
    if source_path == target_path:
        raise ValueError(tr(language, "error_same_paths"))
    if source_path.suffix.lower() != ".pdf":
        raise ValueError(tr(language, "error_input_not_pdf"))
    if target_path.suffix.lower() != ".pdf":
        raise ValueError(tr(language, "error_output_not_pdf"))
    if order not in {"lr", "rl"}:
        raise ValueError(tr(language, "error_invalid_order"))

    target_path.parent.mkdir(parents=True, exist_ok=True)

    with fitz.open(source_path) as source_doc:
        total_pages = source_doc.page_count
        if total_pages == 0:
            raise ValueError(tr(language, "error_empty_pdf"))

        selected_pages = parse_page_range(page_range, total_pages, language=language)
        split_pages = sorted(selected_pages)
        untouched_pages = [
            page_number
            for page_number in range(total_pages)
            if page_number not in selected_pages
        ]

        output_doc = fitz.open()
        try:
            _copy_metadata(source_doc, output_doc)

            for page_number in range(total_pages):
                if page_number in selected_pages:
                    _append_split_pages(output_doc, source_doc, page_number, order)
                else:
                    output_doc.insert_pdf(
                        source_doc,
                        from_page=page_number,
                        to_page=page_number,
                        start_at=output_doc.page_count,
                    )

            if target_path.exists():
                target_path.unlink()
            output_doc.save(target_path, garbage=3, deflate=True)
            output_pages = output_doc.page_count
        finally:
            output_doc.close()

    return SplitSummary(
        input_path=source_path,
        output_path=target_path,
        original_pages=total_pages,
        output_pages=output_pages,
        split_source_pages=[page + 1 for page in split_pages],
        untouched_source_pages=[page + 1 for page in untouched_pages],
    )


def parse_page_range(
    expression: str | None,
    total_pages: int,
    language: Language = DEFAULT_LANGUAGE,
) -> set[int]:
    if total_pages < 1:
        return set()
    if expression is None or not expression.strip():
        return set(range(total_pages))

    selected: set[int] = set()

    for raw_token in expression.split(","):
        token = raw_token.strip()
        if not token:
            continue

        if "-" in token:
            if token.count("-") > 1:
                raise ValueError(tr(language, "error_invalid_range", token=token))

            start_text, end_text = (part.strip() for part in token.split("-", 1))
            start = 1 if not start_text else _parse_positive_int(start_text, token, language)
            end = total_pages if not end_text else _parse_positive_int(end_text, token, language)

            if start > end:
                raise ValueError(tr(language, "error_inverted_range", token=token))
            if start < 1 or end > total_pages:
                raise ValueError(
                    tr(
                        language,
                        "error_range_out_of_bounds",
                        token=token,
                        total_pages=total_pages,
                    )
                )

            selected.update(range(start - 1, end))
            continue

        page_number = _parse_positive_int(token, token, language)
        if not 1 <= page_number <= total_pages:
            raise ValueError(
                tr(
                    language,
                    "error_page_out_of_bounds",
                    page_number=page_number,
                    total_pages=total_pages,
                )
            )
        selected.add(page_number - 1)

    if not selected:
        raise ValueError(tr(language, "error_empty_selection"))

    return selected


def _append_split_pages(
    output_doc: fitz.Document,
    source_doc: fitz.Document,
    page_number: int,
    order: SplitOrder,
) -> None:
    source_page = source_doc[page_number]
    source_rect = source_page.rect
    half_width = source_rect.width / 2

    left_clip = fitz.Rect(
        source_rect.x0,
        source_rect.y0,
        source_rect.x0 + half_width,
        source_rect.y1,
    )
    right_clip = fitz.Rect(
        source_rect.x0 + half_width,
        source_rect.y0,
        source_rect.x1,
        source_rect.y1,
    )

    clips = [left_clip, right_clip] if order == "lr" else [right_clip, left_clip]

    for clip in clips:
        target_page = output_doc.new_page(width=clip.width, height=clip.height)
        target_page.show_pdf_page(target_page.rect, source_doc, page_number, clip=clip)


def _copy_metadata(source_doc: fitz.Document, output_doc: fitz.Document) -> None:
    metadata = {
        key: value
        for key, value in source_doc.metadata.items()
        if isinstance(value, str) and value.strip()
    }
    if metadata:
        output_doc.set_metadata(metadata)


def _parse_positive_int(text: str, token: str, language: Language) -> int:
    try:
        number = int(text)
    except ValueError as exc:
        raise ValueError(tr(language, "error_invalid_range_value", token=token)) from exc
    if number < 1:
        raise ValueError(tr(language, "error_page_number_starts_at_one", token=token))
    return number


def normalize_path_text(raw_path: str | Path) -> str:
    text = str(raw_path).strip()
    while len(text) >= 2 and text[0] == text[-1] and text[0] in {"'", '"'}:
        text = text[1:-1].strip()
    return text.strip().strip('"').strip("'")
