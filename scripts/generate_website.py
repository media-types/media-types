#!/usr/bin/python3

# Copyright (C) 2026 Benjamin Drung <bdrung@posteo.de>
#
# Permission to use, copy, modify, and/or distribute this software for any
# purpose with or without fee is hereby granted, provided that the above
# copyright notice and this permission notice appear in all copies.
#
# THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
# WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
# MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
# ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
# WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
# ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
# OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.

"""Render website html pages from Jinja 2 template and CSV files."""

import argparse
import pathlib
import re
import unittest
from typing import Any

import jinja2

from media_types import MEDIA_TYPES_URL, EnhancedMediaTypeList, MediaType, MediaTypeList

TEMPLATE_DIRECTORY = "website"


def link_references(value: str) -> str:
    """Replace references with HTML links."""

    def _replace_rfc_with_sections(match: re.Match[str]) -> str:
        rfc_number = match.group(1)
        sections_raw = match.group(2)
        base_url = f"https://www.rfc-editor.org/info/rfc{rfc_number}/"

        if not sections_raw:
            return f'<a href="{base_url}">RFC {rfc_number}</a>'

        sections = [s.strip() for s in sections_raw.split(",") if s.strip()]
        urls: list[str] = []
        for i, section in enumerate(sections):
            if i == 0:
                label = f"RFC {rfc_number}, Section {section}"
            else:
                label = section
            urls.append(f'<a href="{base_url}#section-{section}">{label}</a>')
        return ", ".join(urls)

    return re.sub(
        r"\[([^\]]+)\]",
        rf'<a data-contact="\1" href="{MEDIA_TYPES_URL}#\1">\1</a>',
        re.sub(
            r"\[RFC-([a-z0-9-]+[0-9])\]",
            r'<a href="https://datatracker.ietf.org/doc/html/draft-\1/">RFC-\1</a>',
            re.sub(
                r"\[RFC (\d+)(?:,\s*Section\s+([0-9., ]+))?\]",
                _replace_rfc_with_sections,
                re.sub(r"\[(https?://[^\]]+)\]", r'<a href="\1">\1</a>', value),
            ),
        ),
    )


def _render_html_pages(context: dict[str, Any], output_dir: pathlib.Path) -> None:
    output_dir.mkdir(exist_ok=True)
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(TEMPLATE_DIRECTORY))
    env.filters["link_references"] = link_references
    for template_name in env.list_templates(
        filter_func=lambda name: name.endswith(".jinja2")
    ):
        template = env.get_template(template_name)
        rendered = template.render(context)

        output_path = output_dir / template_name.removesuffix(".jinja2")
        output_path.write_text(rendered)


def main() -> None:
    """Render index.html from Jinja 2 template and CSV files."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "-m",
        "--media-types-csv",
        default=pathlib.Path("media-types.csv"),
        type=pathlib.Path,
    )
    parser.add_argument(
        "--mime-types", default=pathlib.Path("mime.types"), type=pathlib.Path
    )
    parser.add_argument(
        "--nginx-types", default=pathlib.Path("nginx.types"), type=pathlib.Path
    )
    parser.add_argument(
        "-i", "--iana-csv", default=pathlib.Path("iana.csv"), type=pathlib.Path
    )
    parser.add_argument(
        "-o", "--output", default=pathlib.Path("_site"), type=pathlib.Path
    )
    args = parser.parse_args()

    media_types = EnhancedMediaTypeList.from_files([args.media_types_csv])
    mime_types = args.mime_types.read_text("utf-8")
    nginx_types = args.nginx_types.read_text("utf-8")
    iana: MediaTypeList[MediaType] = MediaTypeList.from_files([args.iana_csv])
    context = {
        "media_types": media_types,
        "mime_types": mime_types,
        "nginx_types": nginx_types,
        "iana": iana,
    }
    _render_html_pages(context, args.output)


class TestLinkReferences(unittest.TestCase):
    # pylint: disable=missing-function-docstring
    """Test cases for link_references function."""
    maxDiff = None

    def test_contact_information(self) -> None:
        self.assertEqual(
            link_references("[ATSC]"),
            f'<a data-contact="ATSC" href="{MEDIA_TYPES_URL}#ATSC">ATSC</a>',
        )

    def test_draft_rfc(self) -> None:
        self.assertEqual(
            link_references("[RFC-ietf-cose-cbor-encoded-cert-20]"),
            '<a href="https://datatracker.ietf.org/doc/html'
            '/draft-ietf-cose-cbor-encoded-cert-20/">'
            "RFC-ietf-cose-cbor-encoded-cert-20</a>",
        )

    def test_published_rfc(self) -> None:
        self.assertEqual(
            link_references("[RFC 7285]"),
            '<a href="https://www.rfc-editor.org/info/rfc7285/">RFC 7285</a>',
        )

    def test_rfc_sections(self) -> None:
        self.assertEqual(
            link_references("[RFC 9999, Section 3.1, 3.2]"),
            '<a href="https://www.rfc-editor.org/info/rfc9999/#section-3.1">'
            "RFC 9999, Section 3.1</a>,"
            ' <a href="https://www.rfc-editor.org/info/rfc9999/#section-3.2">3.2</a>',
        )

    def test_url(self) -> None:
        self.assertEqual(
            link_references("[W3C]; [http://www.w3.org/TR/MathML3/appendixb.html]"),
            f'<a data-contact="W3C" href="{MEDIA_TYPES_URL}#W3C">W3C</a>;'
            f' <a href="http://www.w3.org/TR/MathML3/appendixb.html">'
            f"http://www.w3.org/TR/MathML3/appendixb.html</a>",
        )


if __name__ == "__main__":
    main()
