"""Checks that need no game files: imports, a synthetic option file round trip, the WESYS reader,
the Hungarian assignment and the name rules. Run: python tools/selftest.py"""
import os
import sys
import struct
import tempfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pes6stealer import fl, ftex, kitconv, pes6team, steal  # noqa: E402
from pes6stealer import optionfile as O  # noqa: E402


def main():
    # option file: encrypt/decrypt/checksum round trip on random data
    of = O.OptionFile()
    of.data[:] = os.urandom(O.LENGTH)
    pid = 1234
    of.set_player_name(pid, "Arturo Vidal")
    of.set_shirt_name(pid, "VIDAL")
    of.set(pid, O.age, 39 - 15)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "KONAMI-WIN32PES6OPT")
        of.save(p)
        of2 = O.OptionFile(p)
        assert of2.data == of.data, "round trip"
        assert of2.player_name(pid) == "Arturo Vidal" and of2.shirt_name(pid) == "VIDAL"
        assert of2.get(pid, O.age) + 15 == 39
    # WESYS
    raw = b"hello pesdb" * 50
    z = zlib.compress(raw)
    pack = b"\x00\x01\x01" + b"\x57" + b"WESYS" + struct.pack("<II", len(z), len(raw)) + z
    pack = b"\xff\x10\x81\x57" + pack[4:]
    assert fl.unpack(pack) == raw
    # Hungarian
    assert steal.hungarian([[4, 1, 3], [2, 0, 5]]) == [1, 0]
    # names
    assert steal.norm("Joaquín Sosa") == "joaquinsosa"
    assert steal.abbreviation("CSD Colo Colo") == "COL"
    assert steal.jround(2.5) == 3 and steal.avg(77, 78) == 78
    # FTEX: a 4x4 RGBA texture in two zlib chunks
    px = bytes(range(64))
    c1, c2 = zlib.compress(px[:32]), zlib.compress(px[32:])
    table = struct.pack("<HHI", len(c1), 32, 16) + struct.pack("<HHI", len(c2), 32, 16 + len(c1))
    body = table + c1 + c2
    hdr = bytearray(80)
    hdr[0:4] = b"FTEX"
    struct.pack_into("<HHH", hdr, 8, 0, 4, 4)
    hdr[16] = 1
    struct.pack_into("<IIIBBH", hdr, 64, 80, 64, len(body), 0, 0, 2)
    im = ftex.to_image(bytes(hdr) + body)
    assert im.size == (4, 4) and im.getpixel((0, 0)) == (2, 1, 0, 3)
    # kit converter: a flat red PES 2021 texture gives a red PES 6 kit
    from PIL import Image
    k6 = kitconv.convert(Image.new("RGB", (256, 256), (200, 10, 20)))
    assert k6.size == (kitconv.OUT_W, kitconv.OUT_H)
    assert kitconv.colours(k6)[0] == (200, 10, 20)
    assert "radar.color = C80A14" in kitconv.config_txt("Home", k6)
    assert kitconv.mini_kit(k6).getbbox() is not None
    # java.util.Properties escaping
    assert pes6team._esc("Colo-Colo: 1=a") == "Colo-Colo\\: 1\\=a"
    assert pes6team._esc("Ñuñoa") == "\\u00D1u\\u00F1oa"
    # FL tables through a reader (like the game's .cpk files)

    class Reader:
        def read(self, inner):
            return {"common/etc/pesdb/Team.bin": bytes(fl.T_REC)}.get(inner, b"" if "Player" in inner else None)

        def where(self, inner):
            return "test.cpk"
    db = fl.FLDatabase(Reader())
    assert not db.teams and db.describe() == "the game's files (test.cpk)"
    print("selftest ok")


if __name__ == "__main__":
    main()
