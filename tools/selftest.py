"""Checks that need no game files: imports, a synthetic option file round trip, the WESYS reader,
the Hungarian assignment and the name rules. Run: python tools/selftest.py"""
import os
import sys
import struct
import tempfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pes6stealer import fl, fledit, ftex, kitconv, pes6team, steal  # noqa: E402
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
    # Player.bin name preference: Latin names[3] over Japanese names[0] (PES 2021)
    p = fl.FLPlayer()
    p.names = ["マルク テア シュテーゲン", "TER STEGEN", "TER STEGEN", "M. TER STEGEN"]
    assert p.name() == "M. TER STEGEN"
    p.names = ["Fallback Name", "", "", ""]
    assert p.name() == "Fallback Name"
    # Emblem fallback suffixes (_r_w_ll for monochrome crests like Juventus in PES 2021)
    from pes6stealer import kits
    class EmbReader:
        def read(self, inner):
            return b"PNGDATA" if inner == "common/render/symbol/flag/e_000120_r_w_ll.png" else None
    assert kits.emblem(EmbReader(), 120) == b"PNGDATA"
    # WEPES .ted decrypt + parse (synthetic PES 2021 .ted + kit/emblem PNG)
    from pes6stealer import wepes
    ted = bytearray(wepes.TED_SIZE)
    struct.pack_into("<II", ted, 0, wepes.TED_VER_2021, 80)
    struct.pack_into("<I", ted, 80, 121)
    ted[80 + 104:80 + 109] = b"MILAN"
    ted[80 + 423:80 + 432] = b"milan.png"
    struct.pack_into("<IIH", ted, 756, 121, 5555, 0)
    struct.pack_into("<H", ted, 756 + 164, 16)
    struct.pack_into("<I", ted, 1668, 0x001E4000)
    ted[1668 + 98:1668 + 107] = b"kit_h.png"
    struct.pack_into("<I", ted, 1668 + 132, 0x001E4080)
    ted[1668 + 132 + 98:1668 + 132 + 108] = b"kit_gk.png"
    struct.pack_into("<IIHBB", ted, 2328, 5555, 0, 208, 191, 91)
    ted[2328 + 54:2328 + 66] = b"Mike Maignan"
    ted[2328 + 115:2328 + 122] = b"MAIGNAN"
    raw_key = bytes(range(1, 33))
    rot_key = raw_key[16 + 5:] + raw_key[:16 + 5]
    enc_ted = bytearray(ted[:48] + raw_key + bytes(ted[80 + i] ^ rot_key[i & 31] for i in range(len(ted) - 80)))
    with tempfile.TemporaryDirectory() as wd:
        os.makedirs(os.path.join(wd, "Serie A", "Milan"))
        os.makedirs(os.path.join(wd, "Teds"))
        with open(os.path.join(wd, "Teds", "Milan.ted"), "wb") as fh:
            fh.write(enc_ted)
        Image.new("RGB", (64, 64), (200, 0, 0)).save(os.path.join(wd, "Serie A", "Milan", "kit_h.png"))
        Image.new("RGB", (64, 64), (0, 200, 0)).save(os.path.join(wd, "Serie A", "Milan", "kit_gk.png"))
        Image.new("RGBA", (32, 32), (255, 255, 255, 255)).save(os.path.join(wd, "Serie A", "Milan", "milan.png"))
        wdb = wepes.WepesDatabase(wd)
        wfiles = wepes.WepesFiles(wdb)
        assert 121 in wdb.teams and wdb.teams[121].name == "MILAN" and wdb.teams[121].league == "Serie A"
        assert wdb.players[5555].name() == "Mike Maignan" and wdb.country(208) == "FRANCE"
        wks = kits.team_kits(wfiles, 121)
        assert len(wks) == 2 and wks[0].kind == "1st" and wks[1].kind == "GK1st"
        assert kits.emblem(wfiles, 121) is not None and kits.texture(wfiles, wks[0].texture).size == (64, 64)
    # Mersenne Twister: mt19937ar's reference output for init_by_array(0x123, 0x234, 0x345, 0x456)
    ref_mt = fledit._MT([0x123, 0x234, 0x345, 0x456]).words(1000)
    assert ref_mt[:3].tolist() == [1067595299, 955945823, 477289528] and int(ref_mt[-1]) == 3460025646
    # FL option file: the key stream matches pesXdecrypter's loop, and it is its own inverse
    key = bytes((i * 37 + 11) & 255 for i in range(64))
    blob = bytes(range(256)) * 9 + b"xyz"
    enc = fledit.crypt_stream(key, blob)
    assert fledit.crypt_stream(key, enc) == blob
    import numpy as np
    mt = fledit._MT(list(struct.unpack("<16I", key)))
    w = [int(x) for x in mt.words(4 + 3)]
    c0, c1, c2, c3 = w[:4]
    ref = []
    for c4 in w[4:]:
        ref.append(c4 ^ c3 ^ c2 ^ c1 ^ c0)
        c0, c1, c2, c3 = fledit._r32(c1, 15), fledit._l32(c2, 11), fledit._l32(c3, 7), fledit._r32(c4, 13)
    got = np.frombuffer(fledit.crypt_stream(key, bytes(12)), dtype=np.uint32).tolist()
    assert got == ref, "key stream"
    print("selftest ok")


if __name__ == "__main__":
    main()
