import re

from hypothesis import given, settings, strategies as st

from app.pii import pii_scrub


def test_phone_numbers():
    assert pii_scrub("gọi 0912345678 nhé") == "gọi [SĐT] nhé"
    assert pii_scrub("số +84 912 345 678") == "số [SĐT]"
    assert pii_scrub("0912.345.678") == "[SĐT]"


def test_account_and_cccd():
    assert pii_scrub("STK 1903 4567 8901 2") == "STK [STK]"
    assert pii_scrub("CCCD 079123456789") == "CCCD [CCCD]"
    assert pii_scrub("tk 12345678") == "tk [STK]"


def test_email_url():
    assert pii_scrub("mail a.b@gmail.com") == "mail [EMAIL]"
    assert pii_scrub("vào https://vneid-gov.top/x?a=1 đi") == "vào [URL] đi"
    assert pii_scrub("vào vneid-capnhat.com nhé") == "vào [URL] nhé"


def test_names_after_honorifics():
    assert pii_scrub("anh Nguyễn Văn An bảo chuyển") == "anh [TÊN] bảo chuyển"
    assert pii_scrub("Chị Lan gọi") == "Chị [TÊN] gọi"
    assert pii_scrub("mẹ đang gọi cho em") == "mẹ đang gọi cho em"  # no capitalised name


def test_truncated_to_200():
    assert len(pii_scrub("a" * 500)) == 200


def test_keeps_small_numbers_and_money():
    assert pii_scrub("chuyển 500k rồi 1,5 triệu lúc 21h") == "chuyển 500k rồi 1,5 triệu lúc 21h"


digits = st.text(alphabet="0123456789", min_size=8, max_size=19)
filler = st.text(alphabet="abc xyz ,.", max_size=30)


@settings(max_examples=300)
@given(a=filler, num=digits, b=filler, sep=st.sampled_from(["", " ", ".", "-"]))
def test_property_no_long_digit_runs_left(a, num, b, sep):
    spaced = sep.join(num[i:i + 3] for i in range(0, len(num), 3))
    out = pii_scrub(f"{a} {spaced} {b}")
    assert not re.search(r"\d{8,}", re.sub(r"[\s.\-]", "", out))
