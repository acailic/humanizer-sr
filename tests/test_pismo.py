import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import pismo  # noqa: E402

LATINICA = "Ovo je običan tekst na latinici i ima dovoljno slova. "
CIRILICA = "Ово је обичан текст на ћирилици и има довољно слова. "


def greske(tekst):
    return pismo.pregledaj(tekst)[1]


class Pismo(unittest.TestCase):
    def test_cist_tekst_nema_gresaka(self):
        self.assertEqual(greske(LATINICA), [])
        self.assertEqual(greske(CIRILICA), [])

    def test_glavno_pismo(self):
        self.assertEqual(pismo.pregledaj(LATINICA)[0], "latinica")
        self.assertEqual(pismo.pregledaj(CIRILICA)[0], "ćirilica")

    def test_cirilicno_slovo_u_latinicnoj_reci(self):
        # U „grаd“ je „а“ ćirilično.
        tekst = LATINICA + "gr\u0430d"
        self.assertEqual(len(greske(tekst)), 1)
        self.assertEqual(pismo.popravi(tekst), LATINICA + "grad")

    def test_latinicno_slovo_u_cirilicnoj_reci(self):
        tekst = CIRILICA + "гр\u0061д"
        self.assertEqual(pismo.popravi(tekst), CIRILICA + "град")

    def test_dvosmisleno_slovo_se_ne_popravlja(self):
        # Ćirilično „с“ + „vet“ može da bude i „svet“ i „cvet“.
        tekst = LATINICA + "\u0441vet"
        (_, _, _, predlozi, sigurno), = greske(tekst)
        self.assertEqual(predlozi, ["svet", "cvet"])
        self.assertFalse(sigurno)
        self.assertEqual(pismo.popravi(tekst), tekst)

    def test_promena_pisma_usred_reci(self):
        tekst = CIRILICA + "развоj" + " поље" + " коnj"
        self.assertEqual(pismo.popravi(tekst), CIRILICA + "развој поље коњ")

    def test_velika_slova_i_dvoznaci(self):
        for cir, lat in (("ЉУБАВ", "LJUBAV"), ("Љубав", "Ljubav"), ("Џеп", "Džep"), ("Њ", "Nj")):
            self.assertEqual(pismo.preslovi(cir, "latinica"), lat)
        self.assertEqual(pismo.preslovi("Njegoš NJEGOŠ džep", "ćirilica"), "Његош ЊЕГОШ џеп")

    def test_skracenica_sa_crticom_je_ispravna(self):
        self.assertEqual(greske(CIRILICA + "Захтев ка API-ју враћа PDF-ове."), [])

    def test_skracenica_bez_crtice(self):
        (_, _, _, predlozi, sigurno), = greske(CIRILICA + "JSONа")
        self.assertEqual(predlozi, ["JSON-а"])
        self.assertFalse(sigurno)

    def test_ligature_i_kombinovani_znaci(self):
        tekst = LATINICA + "\u01cciva i c\u030caj"
        self.assertEqual(pismo.popravi(tekst), LATINICA + "njiva i čaj")

    def test_ruska_slova_se_prijavljuju(self):
        (_, _, vrsta, predlozi, _), = greske(CIRILICA + "мой")
        self.assertIn("й", vrsta)
        self.assertEqual(predlozi, [])

    def test_preskace_kod_linkove_i_zaglavlje(self):
        los = "gr\u0430d"
        tekst = (
            f"---\nnaziv: {los}\n---\n{LATINICA}`{los}` ``{los}``\n"
            f"```\n{los}\n```\n~~~\n{los}\n~~~\n"
            f"https://primer.rs/{los} ime.{los}@primer.rs\n"
        )
        self.assertEqual(greske(tekst), [])
        self.assertEqual(pismo.popravi(tekst), tekst)
        self.assertEqual(len(greske(tekst + los)), 1)

    def test_cele_reci_na_drugom_pismu_nisu_greska(self):
        _, lista, drugo = pismo.pregledaj(LATINICA + "Политика")
        self.assertEqual(lista, [])
        self.assertEqual(list(drugo), ["Политика"])

    def test_strani_jezici_ne_smetaju(self):
        self.assertEqual(greske(LATINICA + "Müller i naïve café"), [])

    def test_komandna_linija(self):
        with tempfile.TemporaryDirectory() as folder:
            putanja = Path(folder) / "tekst.md"
            sadrzaj = LATINICA + "\r\ngr\u0430d\r\n"
            putanja.write_bytes(sadrzaj.encode())
            izlaz = io.StringIO()
            with contextlib.redirect_stdout(izlaz):
                self.assertEqual(pismo.main([str(putanja)]), 1)
            self.assertIn("2:1", izlaz.getvalue())
            self.assertIn("U+0430", izlaz.getvalue())
            izlaz = io.StringIO()
            with contextlib.redirect_stdout(izlaz):
                self.assertEqual(pismo.main(["--popravi", str(putanja)]), 0)
            self.assertEqual(izlaz.getvalue(), LATINICA + "\r\ngrad\r\n")
            self.assertEqual(putanja.read_bytes(), sadrzaj.encode())
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(pismo.main([str(putanja) + "x"]), 2)


if __name__ == "__main__":
    unittest.main()
