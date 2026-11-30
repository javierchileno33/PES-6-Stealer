"""PES 6 Stealer window (PySide6)."""

import json
import os
import shutil
import sys
import time

from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtGui import QDesktopServices, QFont, QIcon, QPixmap
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFileDialog, QGridLayout, QGroupBox,
                               QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QMainWindow, QMessageBox, QPushButton, QTableView, QPlainTextEdit, QDialog,
                               QDialogButtonBox, QVBoxLayout, QWidget)

from . import __version__
from . import fl, kits, steal
from . import optionfile as O
from .gdb import Gdb, auto_gdb

APP = "PES 6 Stealer"


# ---------------------------------------------------------------- settings

def settings_file():
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    d = os.path.join(base, "PES6Stealer")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "settings.json")


def load_settings():
    try:
        with open(settings_file(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_settings(s):
    try:
        with open(settings_file(), "w", encoding="utf-8") as f:
            json.dump(s, f, indent=1, ensure_ascii=False)
    except OSError:
        pass


def guess_gdb(of_path):
    """kitserver/GDB of the patch: PES Editor's settings, else a kitserver/GDB above the save folder."""
    for folder in (os.getcwd(), os.path.dirname(os.path.abspath(sys.argv[0]))):
        pf = os.path.join(folder, "PES6_patches.properties")
        if not os.path.isfile(pf):
            continue
        props = {}
        with open(pf, encoding="latin-1") as fh:
            for line in fh:
                if "=" in line and not line.startswith("#"):
                    k, v = line.rstrip("\n").split("=", 1)
                    props[k.replace("\\:", ":").replace("\\\\", "\\")] = v.replace("\\:", ":").replace("\\\\", "\\")
        key = os.path.abspath(of_path)
        if os.sep == "\\":
            key = key.lower()
        d = props.get(key + "|gdb")
        if d and os.path.isdir(d):
            return d
        g = props.get(key + "|game")
        if g and auto_gdb(g):
            return auto_gdb(g)
    d = os.path.dirname(os.path.abspath(of_path))
    while True:
        a = auto_gdb(d)
        if a:
            return a
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


# ---------------------------------------------------------------- squad table

class PlanModel(QAbstractTableModel):
    COLS = ("", "No.", "Name (FL)", "Pos", "Age", "cm", "Nationality (PES 6)", "Ovr", "In the option file")

    def __init__(self):
        super().__init__()
        self.plan = None
        self.db = None

    def set_plan(self, plan, db):
        self.beginResetModel()
        self.plan, self.db = plan, db
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if self.plan is None else len(self.plan.entries) + len(self.plan.left)

    def columnCount(self, parent=QModelIndex()):
        return len(self.COLS)

    def headerData(self, s, orient, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orient == Qt.Horizontal:
            return self.COLS[s]
        return None

    def data(self, idx, role=Qt.DisplayRole):
        if self.plan is None:
            return None
        r, c = idx.row(), idx.column()
        out = r >= len(self.plan.entries)
        e = None if out else self.plan.entries[r]
        p = self.plan.left[r - len(self.plan.entries)] if out else e.p
        if role == Qt.ForegroundRole:
            if out:
                return Qt.gray
            if c == 8 and e.match_id < 0:
                return Qt.darkBlue
            return None
        if role == Qt.FontRole and r < 11 and not out:
            f = QFont()
            f.setBold(c in (0, 2))
            return f
        if role != Qt.DisplayRole:
            return None
        if c == 0:
            return "out" if out else "XI" if r < 11 else str(r + 1)
        if c == 1:
            return "" if out else str(e.number)
        if c == 2:
            return p.name()
        if c == 3:
            return p.pos()
        if c == 4:
            return str(p.age)
        if c == 5:
            return str(p.height)
        if c == 6:
            n = steal.pes_nation(self.db, p.nation)
            if n == O.NATION_FREE:
                return self.db.country(p.nation).title() + " (free)"
            return O.NATION[n] if n < len(O.NATION) else "?"
        if c == 7:
            return str(p.overall())
        if out:
            return "does not fit"
        if e.match_id >= 0:
            return "%s (id %d)%s" % (e.match_name, e.match_id, ", renamed" if e.rename else "")
        return "new"


# ---------------------------------------------------------------- window

class Stealer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("%s %s" % (APP, __version__))
        self.settings = load_settings()
        self.of = None
        self.dirty = False
        self.backed_up = False
        self.db = None
        self.plan = None
        self.gdb = None

        w = QWidget()
        self.setCentralWidget(w)
        root = QVBoxLayout(w)

        # files
        grid = QGridLayout()
        self.of_field = QLineEdit()
        self.of_field.setReadOnly(True)
        self.fl_field = QLineEdit()
        self.fl_field.setToolTip("FL Mod Studio > Settings > Unpack the game's tables "
                                 "(%APPDATA%\\FL26ModStudio\\tables27)")
        self.gdb_field = QLineEdit()
        self.gdb_field.setToolTip("Optional. With it, new players do not inherit the face of the player who "
                                  "had their id.")
        self.game_field = QLineEdit()
        self.game_field.setToolTip("Football Life's game folder (its .cpk files have the kits). "
                                   "Taken from FL Mod Studio's settings when it is there.")
        b_of, b_fl, b_gdb = QPushButton("Open..."), QPushButton("Browse..."), QPushButton("Browse...")
        b_game = QPushButton("Browse...")
        self.save_btn = QPushButton("Save option file")
        for r, (lab, field, btn) in enumerate((("PES 6 option file:", self.of_field, b_of),
                                               ("Football Life tables:", self.fl_field, b_fl),
                                               ("Football Life game:", self.game_field, b_game),
                                               ("PES 6 kitserver GDB:", self.gdb_field, b_gdb))):
            grid.addWidget(QLabel(lab), r, 0)
            grid.addWidget(field, r, 1)
            grid.addWidget(btn, r, 2)
        grid.addWidget(self.save_btn, 0, 3)
        root.addLayout(grid)
        self.status = QLabel(" ")
        root.addWidget(self.status)

        # middle
        mid = QHBoxLayout()
        gl = QGroupBox("From: Football Life")
        vl = QVBoxLayout(gl)
        self.league = QComboBox()
        self.fl_search = QLineEdit()
        self.fl_search.setPlaceholderText("Search a team")
        self.fl_list = QListWidget()
        vl.addWidget(self.league)
        vl.addWidget(self.fl_search)
        vl.addWidget(self.fl_list)
        gl.setFixedWidth(230)
        self.squad_box = QGroupBox("Squad")
        vs = QVBoxLayout(self.squad_box)
        self.model = PlanModel()
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableView.SelectRows)
        self.table.verticalHeader().setDefaultSectionSize(20)
        hh = self.table.horizontalHeader()
        for i, wd in enumerate((28, 32, 150, 40, 34, 34, 110, 34, 180)):
            self.table.setColumnWidth(i, wd)
        hh.setStretchLastSection(True)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        vs.addWidget(self.table)
        gr = QGroupBox("To: PES 6 team")
        vr = QVBoxLayout(gr)
        self.pes_search = QLineEdit()
        self.pes_search.setPlaceholderText("Search a team")
        self.pes_list = QListWidget()
        vr.addWidget(self.pes_search)
        vr.addWidget(self.pes_list)
        gr.setFixedWidth(230)
        mid.addWidget(gl)
        mid.addWidget(self.squad_box, 1)
        mid.addWidget(gr)
        root.addLayout(mid, 1)

        # options and buttons
        bottom = QHBoxLayout()
        opts = QVBoxLayout()
        self.keep = QCheckBox("Keep players already in the option file (matched by name)")
        self.keep.setChecked(True)
        self.stats = QCheckBox("Update their abilities too")
        self.stats.setChecked(True)
        self.rename = QCheckBox("Rename the PES 6 club to the FL name")
        for c in (self.keep, self.stats, self.rename):
            opts.addWidget(c)
        bottom.addLayout(opts)
        bottom.addStretch(1)
        self.kits_btn = QPushButton("Steal kits")
        self.kits_btn.setMinimumHeight(32)
        self.steal_btn = QPushButton("Steal squad")
        f = self.steal_btn.font()
        f.setBold(True)
        self.steal_btn.setFont(f)
        self.steal_btn.setMinimumHeight(32)
        bottom.addWidget(self.kits_btn)
        bottom.addWidget(self.steal_btn)
        root.addLayout(bottom)
        self.resize(1200, 700)

        # signals
        b_of.clicked.connect(self.choose_option_file)
        b_fl.clicked.connect(self.choose_fl)
        b_gdb.clicked.connect(self.choose_gdb)
        b_game.clicked.connect(self.choose_game)
        self.kits_btn.clicked.connect(self.do_kits)
        self.save_btn.clicked.connect(self.save_option_file)
        self.league.currentIndexChanged.connect(self.fill_fl)
        self.fl_search.textChanged.connect(self.fill_fl)
        self.pes_search.textChanged.connect(self.fill_pes)
        self.fl_list.currentItemChanged.connect(self.fl_changed)
        self.pes_list.currentItemChanged.connect(lambda *a: self.replan())
        self.keep.toggled.connect(self.keep_toggled)
        self.steal_btn.clicked.connect(self.do_steal)

        # last session
        d = self.settings.get("tables")
        folder = fl.pesdb_in(d) if d else None
        if folder is None:
            g = fl.guesses()
            folder = g[0] if g else None
        if folder:
            self.load_fl(folder)
        self.files = None
        g = self.settings.get("game") or kits.mod_studio_game()
        if g and os.path.isdir(g):
            self.game_field.setText(g)
        o = self.settings.get("optionFile")
        if o and os.path.isfile(o):
            self.open_option_file(o)
        if self.of is None:
            self.status.setText("Open your PES 6 option file (KONAMI-WIN32PES6OPT) and the Football Life tables.")
        self.update_buttons()

    # ------------------------------------------------------------ option file

    def choose_option_file(self):
        if not self.confirm_discard():
            return
        start = os.path.dirname(self.of.path) if self.of else os.path.join(os.path.expanduser("~"), "Documents",
                                                                            "KONAMI")
        f, _ = QFileDialog.getOpenFileName(self, "PES 6 option file (KONAMI-WIN32PES6OPT)", start)
        if f:
            self.open_option_file(f)

    def open_option_file(self, path):
        try:
            of = O.OptionFile(path)
        except (OSError, ValueError) as e:
            QMessageBox.critical(self, APP, "Could not read %s:\n%s" % (path, e))
            return
        self.of = of
        self.dirty = False
        self.backed_up = False
        self.of_field.setText(path)
        self.settings["optionFile"] = os.path.abspath(path)
        gk = "gdb|" + os.path.abspath(path).lower()
        g = self.settings.get(gk)
        if not g or not os.path.isdir(g):
            g = guess_gdb(path)
        self.set_gdb(g)
        save_settings(self.settings)
        self.fill_pes()
        self.status.setText("Option file: %d clubs and 64 national teams." % O.CLUBS)
        self.replan()

    def choose_gdb(self):
        d = QFileDialog.getExistingDirectory(self, "Kitserver GDB folder of the PES 6 patch", self.gdb_field.text())
        if d:
            self.set_gdb(d)

    def set_gdb(self, d):
        if d and os.path.isdir(d):
            self.gdb = Gdb(d)
            self.gdb_field.setText(d)
            if self.of:
                self.settings["gdb|" + os.path.abspath(self.of.path).lower()] = d
                save_settings(self.settings)
        else:
            self.gdb = None
            self.gdb_field.setText("")

    def fill_pes(self):
        self.pes_list.blockSignals(True)
        cur = self.pes_list.currentItem().data(Qt.UserRole) if self.pes_list.currentItem() else None
        self.pes_list.clear()
        if self.of is not None:
            q = steal.norm(self.pes_search.text())
            for li in range(O.CLUBS + 64):
                n = O.team_name(self.of, li, self.gdb)
                if not q or q in steal.norm(n):
                    it = QListWidgetItem(n + ("   (national team)" if li >= O.CLUBS else ""))
                    it.setData(Qt.UserRole, li)
                    self.pes_list.addItem(it)
                    if li == cur:
                        self.pes_list.setCurrentItem(it)
        self.pes_list.blockSignals(False)

    def pes_li(self):
        it = self.pes_list.currentItem()
        return None if it is None else it.data(Qt.UserRole)

    def confirm_discard(self):
        if not self.dirty:
            return True
        r = QMessageBox.question(self, APP, "The option file has changes that are not saved. Save them now?",
                                 QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
        if r == QMessageBox.Yes:
            return self.save_option_file()
        return r == QMessageBox.No

    def save_option_file(self):
        if self.of is None:
            return False
        try:
            if not self.backed_up and os.path.isfile(self.of.path):
                bak = self.of.path + ".bak-" + time.strftime("%Y%m%d-%H%M%S")
                shutil.copy2(self.of.path, bak)
                self.backed_up = True
            self.of.save()
        except OSError as e:
            QMessageBox.critical(self, APP, "Error: %s" % e)
            return False
        self.dirty = False
        self.update_buttons()
        name = os.path.basename(self.of.path)
        self.status.setText("Saved %s (the original is kept as %s.bak-<date>)." % (name, name))
        return True

    def closeEvent(self, ev):
        if self.confirm_discard():
            ev.accept()
        else:
            ev.ignore()

    # ------------------------------------------------------------ Football Life

    def choose_fl(self):
        d = QFileDialog.getExistingDirectory(self, "Folder with the FL tables (Player.bin, Team.bin...)",
                                             self.fl_field.text())
        if d:
            self.load_fl(d)

    def load_fl(self, folder):
        p = fl.pesdb_in(folder)
        if p is None:
            self.status.setText("No Player.bin, Team.bin and PlayerAssignment.bin in %s" % folder)
            return
        try:
            self.db = fl.FLDatabase(p)
        except (OSError, ValueError) as e:
            self.status.setText("Could not read the FL tables: %s" % e)
            return
        self.settings["tables"] = os.path.abspath(p)
        save_settings(self.settings)
        self.fl_field.setText(p)
        self.league.blockSignals(True)
        self.league.clear()
        self.league.addItem("All teams")
        self.league.addItems(self.db.leagues)
        self.league.blockSignals(False)
        self.fill_fl()
        self.status.setText("Football Life: %d players, %d teams." % (len(self.db.players), len(self.db.teams)))

    def fill_fl(self):
        self.fl_list.clear()
        if self.db is None:
            return
        lg = None if self.league.currentIndex() <= 0 else self.league.currentText()
        q = steal.norm(self.fl_search.text())
        for t in self.db.teams_of(lg):
            if t.squad and (not q or q in steal.norm(t.name)):
                it = QListWidgetItem(t.name)
                it.setData(Qt.UserRole, t.id)
                self.fl_list.addItem(it)

    def fl_team(self):
        it = self.fl_list.currentItem()
        return None if it is None or self.db is None else self.db.teams.get(it.data(Qt.UserRole))

    def fl_changed(self, *a):
        self.guess_pes_team()
        self.replan()
        self.update_buttons()

    # ------------------------------------------------------------ kits

    def choose_game(self):
        d = QFileDialog.getExistingDirectory(self, "Football Life game folder (with Data and download)",
                                             self.game_field.text())
        if d:
            self.game_field.setText(d)
            self.settings["game"] = d
            save_settings(self.settings)
            self.files = None
            self.update_buttons()

    def fl_files(self):
        """The game's files (the .cpk tables of contents are read once and cached)."""
        g = self.game_field.text()
        if self.files is not None and self.files.game == g:
            return self.files
        if not g or not os.path.isdir(g):
            QMessageBox.warning(self, APP, "Choose Football Life's game folder first.")
            return None
        self.status.setText("Reading the table of contents of Football Life's .cpk files (only the first time)...")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        QApplication.processEvents()
        try:
            cache = os.path.join(os.path.dirname(settings_file()), "cpk-index")
            self.files = kits.FLFiles(g, cache)
        finally:
            QApplication.restoreOverrideCursor()
        self.settings["game"] = g
        save_settings(self.settings)
        n = len(self.files.cpks)
        self.status.setText("Football Life game: %d .cpk files%s." % (n, "" if not self.files.errors else
                                                                     " (%d could not be read)" % len(self.files.errors)))
        return self.files

    def do_kits(self):
        t = self.fl_team()
        if t is None:
            return
        files = self.fl_files()
        if files is None:
            return
        ks = kits.team_kits(files, t.id)
        if not ks:
            QMessageBox.information(self, "Steal kits", "No kits of %s in the game files." % t.name)
            return
        d = KitsDialog(self, files, t, ks)
        d.setAttribute(Qt.WA_DeleteOnClose)
        d.exec()

    def guess_pes_team(self):
        """Selects the PES 6 team whose name looks like the FL team's."""
        import re
        t = self.fl_team()
        if t is None or self.of is None:
            return
        name = re.sub(r"(?i)\b(CD|CSD|CA|FC|CF|SC|AC|Club|Deportes|SAD)\b", "", t.name)
        f = steal.norm(name)
        best, best_len = -1, 0
        for li in range(O.CLUBS + 64):
            n = steal.norm(O.team_name(self.of, li, self.gdb))
            if len(n) >= 4 and (n in f or f in n) and len(n) > best_len:
                best, best_len = li, len(n)
        if best < 0:
            return
        if self.pes_search.text():
            self.pes_search.setText("")
        for i in range(self.pes_list.count()):
            if self.pes_list.item(i).data(Qt.UserRole) == best:
                self.pes_list.blockSignals(True)
                self.pes_list.setCurrentRow(i)
                self.pes_list.blockSignals(False)
                self.pes_list.scrollToItem(self.pes_list.item(i))
                return

    # ------------------------------------------------------------ plan and steal

    def keep_toggled(self, on):
        self.stats.setEnabled(on)
        self.replan()

    def replan(self):
        t, li = self.fl_team(), self.pes_li()
        if self.of is None or self.db is None or t is None or li is None:
            self.plan = None
            self.model.set_plan(None, self.db)
            self.squad_box.setTitle("Squad")
            self.update_buttons()
            return
        self.plan = steal.plan(self.of, li, self.db, t, self.keep.isChecked())
        self.model.set_plan(self.plan, self.db)
        k = sum(1 for e in self.plan.entries if e.match_id >= 0)
        target = O.team_name(self.of, li, self.gdb)
        self.squad_box.setTitle("%s  ->  %s   (first 11 = starters, placed for %s's formation)"
                                % (t.name, target, target))
        miss = "; NOT ENOUGH free ids for %d" % self.plan.alloc.missing if self.plan.alloc.missing else ""
        self.status.setText("%s [%s]: %d players; %d already in the option file%s."
                            % (t.name, t.league, len(t.squad), k, miss))
        self.update_buttons()

    def update_buttons(self):
        li = self.pes_li()
        self.kits_btn.setEnabled(self.fl_team() is not None and bool(self.game_field.text()))
        self.steal_btn.setEnabled(self.plan is not None and bool(self.plan.entries))
        self.save_btn.setEnabled(self.of is not None and self.dirty)
        self.rename.setEnabled(li is not None and li < O.CLUBS)
        self.steal_btn.setText("Steal squad" if li is None or self.of is None
                               else "Steal squad into " + O.team_name(self.of, li, self.gdb))

    def do_steal(self):
        if self.plan is None:
            return
        self.plan.stats = self.stats.isChecked()
        self.plan.rename = self.rename.isChecked() and self.plan.li < O.CLUBS
        target = O.team_name(self.of, self.plan.li, self.gdb)
        if QMessageBox.question(self, "Steal squad", "Replace the squad of %s with %s (%d players)?"
                                % (target, self.plan.team.name, len(self.plan.entries))) != QMessageBox.Yes:
            return
        try:
            rep = steal.apply(self.of, self.db, self.plan, self.gdb)
        except OSError as e:
            QMessageBox.critical(self, "Steal squad", "Error: %s" % e)
            return
        self.dirty = True
        self.fill_pes()
        dlg = QDialog(self)
        dlg.setWindowTitle("Squad stolen")
        v = QVBoxLayout(dlg)
        te = QPlainTextEdit(rep + '\n\nPress "Save option file" to write it (the original is kept as a .bak).')
        te.setReadOnly(True)
        te.setMinimumSize(620, 220)
        v.addWidget(te)
        bb = QDialogButtonBox(QDialogButtonBox.Ok)
        bb.accepted.connect(dlg.accept)
        v.addWidget(bb)
        dlg.exec()
        self.replan()


def pil_pixmap(im):
    """QPixmap of a PIL image (through PNG bytes: Qt keeps no pointer to Python memory)."""
    import io
    b = io.BytesIO()
    im.save(b, "PNG")
    pm = QPixmap()
    pm.loadFromData(b.getvalue(), "PNG")
    return pm


class KitsDialog(QDialog):
    """Shows the FL kits of a team and saves their textures as PNG (for PES Master's kit converter)."""

    CONVERTER = "https://www.pesmaster.com/kit-creator/converter/"

    def __init__(self, parent, files, team, ks):
        super().__init__(parent)
        self.files, self.team, self.ks = files, team, ks
        self.setWindowTitle("Kits of %s (Football Life)" % team.name)
        v = QVBoxLayout(self)
        row = QHBoxLayout()
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            for k in ks:
                box = QVBoxLayout()
                pic = QLabel()
                pic.setFixedSize(220, 220)
                pic.setAlignment(Qt.AlignCenter)
                pic.setStyleSheet("background:#2b2b2b; color:#ddd")
                where = ""
                if k.texture:
                    try:
                        im = kits.texture(files, k.texture)
                    except (OSError, ValueError) as e:
                        im = None
                        pic.setText("Could not read\n%s" % e)
                    if im is not None:
                        pic.setPixmap(pil_pixmap(im.resize((220, 220))))
                        where = files.where(kits.TEX_DIR + k.texture + ".ftex") or ""
                    elif not pic.text():
                        pic.setText("%s.ftex\nis not in the game files" % k.texture)
                else:
                    pic.setText("Plain-colour kit\n(no texture)")
                box.addWidget(pic)
                lab = QLabel("<b>%s</b><br>%s<br><small>%s</small>" % (k.label, k.texture or "-", where))
                lab.setAlignment(Qt.AlignCenter)
                box.addWidget(lab)
                row.addLayout(box)
        finally:
            QApplication.restoreOverrideCursor()
        v.addLayout(row)
        self.parts = QCheckBox("Also the extra textures (back, chest, shorts and name numbers)")
        v.addWidget(self.parts)
        out = QHBoxLayout()
        out.addWidget(QLabel("Save to:"))
        default = parent.settings.get("kitsFolder") or os.path.join(os.path.expanduser("~"), "Documents",
                                                                     "PES 6 Stealer", "kits")
        self.folder = QLineEdit(default)
        out.addWidget(self.folder, 1)
        b = QPushButton("Browse...")
        b.clicked.connect(self.browse)
        out.addWidget(b)
        v.addLayout(out)
        info = QLabel("The textures are in PES 2021 format (2048x2048). To turn them into PES 6 kits, upload the "
                      "PNG to PES Master's kit converter and choose PES 6.")
        info.setWordWrap(True)
        v.addWidget(info)
        bb = QHBoxLayout()
        self.save = QPushButton("Save PNGs")
        f = self.save.font()
        f.setBold(True)
        self.save.setFont(f)
        self.open_dir = QPushButton("Open folder")
        self.open_dir.setEnabled(False)
        conv = QPushButton("Open PES Master kit converter")
        close = QPushButton("Close")
        for w in (self.save, self.open_dir, conv):
            bb.addWidget(w)
        bb.addStretch(1)
        bb.addWidget(close)
        v.addLayout(bb)
        self.save.clicked.connect(self.do_save)
        self.open_dir.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(self.team_dir())))
        conv.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(self.CONVERTER)))
        close.clicked.connect(self.accept)

    def team_dir(self):
        return os.path.join(self.folder.text(), kits.safe(self.team.name))

    def browse(self):
        d = QFileDialog.getExistingDirectory(self, "Folder for the kit textures", self.folder.text())
        if d:
            self.folder.setText(d)

    def do_save(self):
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            saved, problems = kits.export(self.files, self.team.name, self.ks, self.folder.text(),
                                          self.parts.isChecked())
        except OSError as e:
            saved, problems = [], [str(e)]
        finally:
            QApplication.restoreOverrideCursor()
        p = self.parent()
        p.settings["kitsFolder"] = self.folder.text()
        save_settings(p.settings)
        self.open_dir.setEnabled(bool(saved))
        msg = "%d PNG saved in %s" % (len(saved), self.team_dir())
        if problems:
            msg += "\n\n" + "\n".join(problems)
        QMessageBox.information(self, "Steal kits", msg)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    icon = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
    if os.path.isfile(icon):
        app.setWindowIcon(QIcon(icon))
    w = Stealer()
    w.show()
    return app.exec()
