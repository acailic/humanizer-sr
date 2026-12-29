#!/usr/bin/env python3
"""Nalazi pomešana pisma u srpskom tekstu.

    python3 scripts/pismo.py tekst.md             izveštaj; izlazni kod 1 ako ima grešaka
    python3 scripts/pismo.py --popravi tekst.md   ispravljen tekst na standardni izlaz
    cat tekst.md | python3 scripts/pismo.py -

Popravlja samo ono što ima jedno moguće čitanje. Ćirilično „р“ u latiničnoj reči
može da bude p (po izgledu) ili r (po glasu), pa se takva reč samo prijavljuje.
Kod, linkovi, mejl adrese i YAML zaglavlje se preskaču.
"""

import argparse
import re
import sys
import unicodedata
from collections import Counter

CIR_U_LAT = dict(zip("абвгдђежзијклмнопрстћуфхцчш", "abvgdđežzijklmnoprstćufhcčš"))
CIR_U_LAT.update({"љ": "lj", "њ": "nj", "џ": "dž"})
LAT_U_CIR = {lat: cir for cir, lat in CIR_U_LAT.items()}
for _mapa in (CIR_U_LAT, LAT_U_CIR):
    _mapa.update({k.upper(): v.capitalize() for k, v in list(_mapa.items())})
LAT_U_CIR.update({"Lj": "Љ", "Nj": "Њ", "Dž": "Џ"})

# Slova koja liče na slovo drugog pisma, a ne čitaju se isto.
DVOSMISLENA_CIR = dict(zip("рсухРСУХВН", "pcyxPCYXBH"))
DVOSMISLENA_LAT = {lat: cir for cir, lat in DVOSMISLENA_CIR.items()}

# Slova koja izgledaju isto u oba pisma ne govore kojem pismu reč pripada.
ISTOG_IZGLEDA = set("аеојАЕОЈКМТ" "aeojAEOJKMT") | set(DVOSMISLENA_CIR) | set(DVOSMISLENA_LAT)

LIGATURE = {
    "ǆ": "dž", "ǅ": "Dž", "Ǆ": "DŽ",
    "ǉ": "lj", "ǈ": "Lj", "Ǉ": "LJ",
    "ǌ": "nj", "ǋ": "Nj", "Ǌ": "NJ",
}

PRESKOCI = re.compile(
    r"\A---\n.*?\n---(?=\n|\Z)"                       # YAML zaglavlje
    r"|^(?P<ograda>```+|~~~+)[^\n]*\n.*?(?:^(?P=ograda)[ \t]*$|\Z)"  # blok koda
    r"|(?P<navod>`+)(?!`).+?(?<!`)(?P=navod)(?!`)"    # kod u redu
    r"|https?://[^\s)>\]]+|www\.[^\s)>\]]+"
    r"|[\w.+-]+@[\w-]+(?:\.[\w-]+)+",
    re.S | re.M,
)
REC = re.compile(r"(?:[^\W\d_][\u0300-\u036f]*)+")


def pismo(znak):
    ime = unicodedata.name(znak, "")
    if ime.startswith("CYRILLIC"):
        return "ćirilica"
    if ime.startswith("LATIN"):
        return "latinica"
    return None


def reci(tekst):
    """Vraća (početak, reč) za svaku reč van koda, linkova i adresa."""
    kraj = 0
    for deo in PRESKOCI.finditer(tekst):
        yield from _reci_u(tekst, kraj, deo.start())
        kraj = deo.end()
    yield from _reci_u(tekst, kraj, len(tekst))


def _reci_u(tekst, od, do):
    for m in REC.finditer(tekst, od, do):
        yield m.start(), m.group()


def preslovi(rec, cilj):
    """Prebacuje u ciljno pismo samo slova iz drugog pisma."""
    if cilj == "latinica":
        sve_veliko = len(rec) > 1 and rec.isupper()
        zamene = (CIR_U_LAT.get(z, z) for z in rec)
        return "".join(z.upper() if sve_veliko else z for z in zamene)
    rezultat, i = [], 0
    while i < len(rec):
        par = rec[i:i + 2]
        if len(par) == 2 and par in LAT_U_CIR:
            rezultat.append(LAT_U_CIR[par])
            i += 2
        else:
            rezultat.append(LAT_U_CIR.get(rec[i], rec[i]))
            i += 1
    return "".join(rezultat)


def po_izgledu(rec, cilj):
    mapa = DVOSMISLENA_CIR if cilj == "latinica" else DVOSMISLENA_LAT
    return preslovi("".join(mapa.get(z, z) for z in rec), cilj)


def ispravi(rec, glavno):
    """Za reč sa oba pisma vraća (predlozi, sigurno)."""
    skracenica = re.fullmatch(r"([A-ZČĆŠŽĐ]{2,})([а-яђјљњћџ]+)", rec)
    if skracenica and glavno == "ćirilica":
        return ["-".join(skracenica.groups())], False

    broj = Counter(pismo(z) for z in rec if z not in ISTOG_IZGLEDA)
    cir, lat = broj["ćirilica"], broj["latinica"]
    cilj = glavno if cir == lat else ("ćirilica" if cir > lat else "latinica")

    dvosmislena = DVOSMISLENA_CIR if cilj == "latinica" else DVOSMISLENA_LAT
    po_glasu = preslovi(rec, cilj)
    predlozi = [po_glasu]
    if any(z in dvosmislena for z in rec):
        predlozi.append(po_izgledu(rec, cilj))
    cisto = {pismo(z) for z in po_glasu} == {cilj}
    return list(dict.fromkeys(predlozi)), len(predlozi) == 1 and cisto


def pregledaj(tekst):
    """Vraća (glavno pismo, greške, reči na drugom pismu).

    Greška je (početak, reč, vrsta, predlozi, sigurno).
    """
    lista = list(reci(tekst))
    slova = Counter(pismo(z) for _, rec in lista for z in rec)
    glavno = "ćirilica" if slova["ćirilica"] > slova["latinica"] else "latinica"

    greske, drugo = [], Counter()
    for pocetak, rec in lista:
        sredjena = unicodedata.normalize("NFC", rec)
        for ligatura, zamena in LIGATURE.items():
            sredjena = sredjena.replace(ligatura, zamena)

        pisma = {pismo(z) for z in sredjena} - {None}
        strana = [z for z in sredjena if pismo(z) == "ćirilica" and z not in CIR_U_LAT]
        if len(pisma) == 2:
            predlozi, sigurno = ispravi(sredjena, glavno)
            greske.append((pocetak, rec, "oba pisma u jednoj reči", predlozi, sigurno))
        elif strana:
            greske.append((pocetak, rec, "slovo van srpske ćirilice: " + " ".join(strana), [], False))
        elif sredjena != rec:
            greske.append((pocetak, rec, "slovo zapisano neuobičajenim znakom", [sredjena], True))
        elif pisma and glavno not in pisma:
            drugo[rec] += 1
    return glavno, greske, drugo


def popravi(tekst):
    """Vraća tekst u kojem su ispravljene samo sigurne greške."""
    _, greske, _ = pregledaj(tekst)
    for pocetak, rec, _, predlozi, sigurno in reversed(greske):
        if sigurno:
            tekst = tekst[:pocetak] + predlozi[0] + tekst[pocetak + len(rec):]
    return tekst


def tudja_slova(rec, glavno):
    tudja = [z for z in rec if pismo(z) not in (glavno, None)]
    return " ".join(f"{z} (U+{ord(z):04X})" for z in dict.fromkeys(tudja))


def izvestaj(ime, tekst):
    glavno, greske, drugo = pregledaj(tekst)
    print(f"{ime}: glavno pismo je {glavno}, grešaka: {len(greske)}")
    for pocetak, rec, vrsta, predlozi, sigurno in greske:
        red = tekst.count("\n", 0, pocetak) + 1
        kolona = pocetak - (tekst.rfind("\n", 0, pocetak) + 1) + 1
        poruka = f"  {red}:{kolona}  {rec}  {vrsta}"
        if len({pismo(z) for z in rec} - {None}) == 2:
            poruka += f"; strana slova: {tudja_slova(rec, glavno)}"
        if predlozi:
            poruka += "; " + ("ispravno: " if sigurno else "proveri: ") + " ili ".join(predlozi)
        print(poruka)
    if drugo:
        spisak = ", ".join(rec for rec, _ in drugo.most_common(15))
        ostalo = f" i još {len(drugo) - 15}" if len(drugo) > 15 else ""
        print(f"  Cele reči na drugom pismu, proveri da li su namerne: {spisak}{ostalo}")
    return len(greske)


def main(argumenti=None):
    parser = argparse.ArgumentParser(description="Nalazi pomešana pisma u srpskom tekstu.")
    parser.add_argument("fajlovi", nargs="+", metavar="FAJL", help="putanja ili - za standardni ulaz")
    parser.add_argument("--popravi", action="store_true",
                        help="ispiši tekst sa sigurnim ispravkama; fajl se ne menja")
    opcije = parser.parse_args(argumenti)
    if opcije.popravi and len(opcije.fajlovi) > 1:
        parser.error("--popravi radi sa jednim fajlom")

    for tok in (sys.stdin, sys.stdout):
        if hasattr(tok, "reconfigure"):
            tok.reconfigure(encoding="utf-8")

    ukupno = 0
    for ime in opcije.fajlovi:
        if ime == "-":
            tekst = sys.stdin.read()
        else:
            try:
                with open(ime, encoding="utf-8", newline="") as f:
                    tekst = f.read()
            except (OSError, UnicodeDecodeError) as greska:
                print(f"{ime}: ne mogu da pročitam fajl ({greska})", file=sys.stderr)
                return 2
        if opcije.popravi:
            sys.stdout.write(popravi(tekst))
        else:
            ukupno += izvestaj(ime, tekst)
    return 1 if ukupno else 0


if __name__ == "__main__":
    sys.exit(main())
