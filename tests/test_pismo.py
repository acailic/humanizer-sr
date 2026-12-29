import contextlib
import io
import sys
import tempfile
import time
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
        self.assertEqual(pismo.popravi(CIRILICA + "развоj пољe"), CIRILICA + "развој поље")

    def test_dvoznak_ima_dva_citanja(self):
        for rec, citanja in (("коnj", ["коњ", "конј"]), ("иnjекција", ["ињекција", "инјекција"]),
                             ("лjубав", ["љубав", "лјубав"]), ("наdjен", ["нађен", "надјен"])):
            (_, _, _, predlozi, sigurno), = greske(CIRILICA + rec)
            self.assertEqual(predlozi, citanja)
            self.assertFalse(sigurno)

    def test_kratka_rec_ne_prelazi_na_drugo_pismo(self):
        # Latinično z + ćirilično а u ćiriličnom tekstu je „за“, a ne „za“.
        for osnova, rec, ocekivano in ((CIRILICA, "z\u0430", "за"), (LATINICA, "\u0434a", "da")):
            (_, _, _, predlozi, sigurno), = greske(osnova + rec)
            self.assertEqual(predlozi[0], ocekivano)
            self.assertFalse(sigurno)

    def test_popravka_nikad_ne_daje_pogresnu_rec(self):
        # U svakoj reči zameni po jedno slovo, po izgledu i po glasu.
        latinica = ("za da se u na je to kao jedan svet cvet voda ruka pas crv Beograd Novi Sad "
                    "ljubav konj injekcija nadživeti džep Vera Hrvatska brzina čaša žaba šuma đak").split()
        cirilica = ("за да се у на је то као један свет цвет вода рука пас црв Београд Нови Сад "
                    "љубав коњ инјекција надживети џеп Вера Хрватска брзина чаша жаба шума ђак").split()
        izgled = dict(zip("aeojpcyxAEOJKMTPCBH", "аеојрсухАЕОЈКМТРСВН"))
        obrnuto = {v: k for k, v in izgled.items()}
        ispravljeno = 0
        for osnova, spisak, mape in (
            (LATINICA, latinica, (izgled, pismo.LAT_U_CIR)),
            (CIRILICA, cirilica, (obrnuto, pismo.CIR_U_LAT)),
        ):
            for rec in spisak:
                for i, znak in enumerate(rec):
                    for mapa in mape:
                        kvar = rec[:i] + mapa.get(znak, znak) + rec[i + 1:]
                        if kvar == rec or len(rec) == 1:
                            continue
                        dobijeno = pismo.popravi(osnova + kvar)[len(osnova):]
                        self.assertIn(dobijeno, (rec, kvar))
                        self.assertEqual(len(greske(osnova + kvar)), 1, kvar)
                        ispravljeno += dobijeno == rec
        self.assertGreater(ispravljeno, 100)

    def test_glavno_pismo_je_po_pasusu(self):
        tekst = LATINICA * 5 + "\n\nОн ј\u0065 дошао кући.\n"
        self.assertEqual(pismo.popravi(tekst), LATINICA * 5 + "\n\nОн је дошао кући.\n")

    def test_cela_rec_od_slicnih_slova(self):
        (_, _, vrsta, predlozi, _), = greske("Ovo \u0458\u0435 običan tekst na latinici.")
        self.assertEqual((vrsta, predlozi), ("cela reč od slova drugog pisma", ["je"]))

    def test_strano_ime_sa_nastavkom(self):
        for rec, ocekivano in (("Pythonом", "Python-ом"), ("Javaом", "Java-ом"), ("GitHubа", "GitHub-а")):
            (_, _, _, predlozi, sigurno), = greske(CIRILICA + rec)
            self.assertEqual(predlozi[0], ocekivano)
            self.assertFalse(sigurno)

    def test_akcenti_i_merne_jedinice(self):
        self.assertEqual(greske(CIRILICA + "с\u0450 ж\u045dвот р\u04efка 5 km/h"), [])
        self.assertEqual(greske(LATINICA + "10 k\u2126 i 5 µm"), [])

    def test_meka_crtica(self):
        self.assertEqual(len(greske(LATINICA + "gra\u00ad\u0434")), 1)

    def test_velika_slova_i_dvoznaci(self):
        for cir, lat in (("ЉУБАВ", "LJUBAV"), ("Љубав", "Ljubav"), ("Џеп", "Džep"), ("Њ", "Nj")):
            self.assertEqual(pismo.preslovi(cir, "latinica"), lat)
        self.assertEqual(pismo.preslovi("Njegoš NJEGOŠ džep", "ćirilica"), "Његош ЊЕГОШ џеп")

    def test_skracenica_sa_crticom_je_ispravna(self):
        self.assertEqual(greske(CIRILICA + "Захтев ка API-ју враћа PDF-ове."), [])

    def test_skracenica_bez_crtice(self):
        (_, _, _, predlozi, sigurno), = greske(CIRILICA + "JSONа")
        self.assertEqual(predlozi[0], "JSON-а")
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

    def test_preskace_i_neobican_markdown(self):
        los = "gr\u0430d"
        for deo in (
            f"---\r\nslug: {los}\r\n---\r\n", f"- stavka\n\n  ~~~\n  {los}\n  ~~~\n",
            f"> ```\n> {los}\n> ```\n", f"```\n{los}\n````\n", f"[slika](slike/{los}.png)",
            f"\n[a]: ./{los}.md\n", f"HTTPS://a.rs/x_(y)_{los}", f'<img src="{los}.png">',
            f"<code>{los}</code>", f"```{los}``` je primer",
        ):
            self.assertEqual(greske(deo + LATINICA), [], deo)

    def test_ne_preskace_prozu_oko_koda(self):
        los = "gr\u0430d"
        for deo in (
            f"```\r\nx\r\n```\r\n{los}\r\n", f"```\nx\n  ````\n{los}\n",
            f"Znak ` ovde.\n\n{los}\n\nZnak ` tamo.", f"---\n\n{los}\n\n---\n",
            f"\\`nije kod {los}\\`",
        ):
            self.assertEqual(len(greske(deo)), 1, deo)

    def test_brzina(self):
        pocetak = time.monotonic()
        pismo.pregledaj("a" * 100_000 + "\n\n" + "` `` " * 5_000 + "\n\n" + ("gr\u0430d " * 10 + "\n") * 1_000)
        self.assertLess(time.monotonic() - pocetak, 10)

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
