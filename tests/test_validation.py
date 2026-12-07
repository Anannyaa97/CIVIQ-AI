import io

import pytest
from PIL import Image

from services.report_service import ValidationError, submit_report
from services.validation import parse_coordinates, process_image, validate_report


def picture(fmt):
    out = io.BytesIO()
    Image.new("RGB", (50, 50), "red").save(out, fmt)
    return out.getvalue()


def test_required_fields():
    assert len(validate_report("", "", "")) == 3
    assert validate_report("aaaaaaaaaa", "b" * 40, "Road")


def test_coordinates():
    assert parse_coordinates("", "") == (None, None)
    for bad in [("1", ""), ("x", "2"), ("99", "2"), ("nan", "nan")]:
        with pytest.raises(ValueError):
            parse_coordinates(*bad)


def test_valid_image_is_reencoded():
    assert process_image(picture("PNG"))[:2] == b"\xff\xd8"


@pytest.mark.parametrize("data", [b"<script>alert(1)</script>", picture("GIF"),
                                  b"0" * (6 * 1024 * 1024)])
def test_invalid_uploads_rejected(data):
    with pytest.raises(ValueError):
        process_image(data)


def test_bad_image_blocks_submission(db, report):
    with pytest.raises(ValidationError):
        submit_report(db, **report, image=b"not an image")
    assert db.list_issues() == []
