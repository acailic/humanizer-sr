#!/usr/bin/env python3
"""Nalazi pomešana pisma u srpskom tekstu.

    python3 scripts/pismo.py tekst.md             izveštaj; izlazni kod 1 ako ima grešaka
    python3 scripts/pismo.py --popravi tekst.md   ispravljen tekst na standardni izlaz
    cat tekst.md | python3 scripts/pismo.py -

Popravlja samo reči koje imaju jedno moguće čitanje, a ostale prijavljuje:
- ćirilično „р“ u latiničnoj reči može da bude p (po izgledu) ili r (po glasu);
- latinično „nj“ u ćiriličnoj reči može da bude њ ili нј;
- reč koja po slovima vuče na jedno, a po okolini na drugo pismo.

Glavno pismo se određuje za svaki pasus. Preskaču se YAML zaglavlje, kod između
navodnika i ograda, HTML oznake, URL-ovi, odredišta linkova i mejl adrese.
Kod koji je označen samo uvlačenjem ne preskače se.
"""

import argparse
import os
import re
import sys
import unicodedata
from collections import Counter

CIR, LAT = "ćirilica", "latinica"

CIR_U_LAT = dict(zip("абвгдђежзијклмнопрстћуфхцчш", "abvgdđežzijklmnoprstćufhcčš"))
CIR_U_LAT.update({"љ": "lj", "њ": "nj", "џ": "dž"})
LAT_U_CIR = {lat: cir for cir, lat in CIR_U_LAT.items() if len(lat) == 1}
for _mapa in (CIR_U_LAT, LAT_U_CIR):
    _mapa.update({k.upper(): v.capitalize() for k, v in list(_mapa.items())})
# Uz srpska, i slova sa oznakom akcenta koja imaju svoj znak.
SRPSKA_CIR = set(CIR_U_LAT) | set("ѐѝӣӯЀЍӢӮ")

# Slova kojih nema u drugom pismu, pa ostaje samo čitanje po izgledu.
CIR_U_LAT.update(zip("іѕІЅ", "isIS"))
LAT_U_CIR.update(zip("xyXY", "хуХУ"))

# Slova koja liče na slovo drugog pisma, a drugačije se čitaju.
DVOSMISLENA_CIR = dict(zip("рсухРСУХВН", "pcyxPCYXBH"))
DVOSMISLENA_LAT = dict(zip("pcPCBH", "рсРСВН"))

# Slova koja postoje u oba pisma ne govore kojem pismu reč pripada.
ISTOG_IZGLEDA = (
    set("аеојАЕОЈКМТіѕІЅ" "aeojAEOJKMT" "xyXY")
    | set(DVOSMISLENA_CIR) | set(DVOSMISLENA_CIR.values())
)

DVOZNACI = {"lj": "љ", "nj": "њ", "dž": "џ", "dj": "ђ"}

LIGATURE = str.maketrans({
    "ǆ": "dž", "ǅ": "Dž", "Ǆ": "DŽ",
    "ǉ": "lj", "ǈ": "Lj", "Ǉ": "LJ",
    "ǌ": "nj", "ǋ": "Nj", "Ǌ": "NJ",
})
NEVIDLJIVA = "\u00ad\u200b\u200c\u200d\u2060"
BEZ_NEVIDLJIVIH = str.maketrans("", "", NEVIDLJIVA)

REC = re.compile(rf"[^\W\d_](?:[\u0300-\u036f{NEVIDLJIVA}]*[^\W\d_])*[\u0300-\u036f]*")

# Strano ime ili skraćenica sa ćiriličnim nastavkom bez crtice: JSONа, Pythonом.
STRANO_IME = re.compile(
    r"([A-ZČĆŠŽĐ][A-Za-zČĆŠŽĐčćšžđ]+)"
    r"(а|у|е|и|о|ом|ем|ов|ова|ове|ови|ову|овом|ових|овима|ама|ски|ска|ско)",
)

ZAGLAVLJE = re.compile(r"---[ \t]*\r?\n(?:[^\n]*\n)*?(?:---|\.\.\.)[ \t]*(?=\r?\n|\Z)")
OGRADA = re.compile(r"[ \t]*(?:(?:>|[-*+]|\d+[.)])[ \t]*)*(`{3,}|~{3,})([^\r\n]*)")
PRAZNI_REDOVI = re.compile(r"\n[ \t]*\r?\n\s*")
ADRESE = re.compile(
    r"<(code|pre)\b[^<>]*>.*?</\1\s*>"
    r"|</?[a-z][^<>]*>"
    r"|(?:https?://|www\.)[^\s<>\"]+"
    r"|(?<=\]\()[^()\s]+(?:\([^()\s]*\)[^()\s]*)*"
    r"|(?m:^[ \t]*\[[^\]\n]+\]:[ \t]*\S+)"
    r"|(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+",
    re.S | re.I,
)


def pismo(znak):
    ime = unicodedata.name(znak, "")
    if ime.startswith("CYRILLIC"):
        return CIR
    if ime.startswith("LATIN"):
        return LAT
    return None


# --- Delovi koji se preskaču -------------------------------------------------

def _zakloni(tekst, delovi):
    """Zamenjuje delove razmacima, pa sve pozicije ostaju iste."""
    izlaz, kraj = [], 0
    for od, do in delovi:
        izlaz += [tekst[kraj:od], re.sub(r"[^\r\n]", " ", tekst[od:do])]
        kraj = do
    return "".join(izlaz) + tekst[kraj:]


def _blokovi(tekst):
    pozicija = 0
    m = ZAGLAVLJE.match(tekst)
    if m and re.search(r"^[\w-]+[ \t]*:", m.group(), re.M):
        yield m.span()
        pozicija = m.end()
    pocetak = znak = None
    for red in tekst[pozicija:].splitlines(keepends=True):
        m = OGRADA.match(red)
        if pocetak is None:
            if m and not (m[1][0] == "`" and "`" in m[2]):
                pocetak, znak = pozicija, m[1]
        elif m and m[1].startswith(znak) and not m[2].strip():
            yield pocetak, pozicija + len(red)
            pocetak = None
        pozicija += len(red)
    if pocetak is not None:
        yield pocetak, len(tekst)


def _pasusi(tekst):
    kraj = 0
    for m in PRAZNI_REDOVI.finditer(tekst):
        yield kraj, m.start()
        kraj = m.end()
    yield kraj, len(tekst)


def _kod_u_redu(tekst):
    for od, do in _pasusi(tekst):
        nizovi = [m.span() for m in re.compile(r"(?<!\\)`+").finditer(tekst, od, do)]
        poslednji = {}
        for i, (a, b) in enumerate(nizovi):
            poslednji[b - a] = i
        i = 0
        while i < len(nizovi):
            a, b = nizovi[i]
            if poslednji[b - a] > i:
                j = next(j for j in range(i + 1, len(nizovi))
                         if nizovi[j][1] - nizovi[j][0] == b - a)
                yield a, nizovi[j][1]
                i = j
            i += 1


def samo_proza(tekst):
    tekst = _zakloni(tekst, _blokovi(tekst))
    tekst = _zakloni(tekst, _kod_u_redu(tekst))
    return _zakloni(tekst, (m.span() for m in ADRESE.finditer(tekst)))


# --- Preslovljavanje jedne reči ----------------------------------------------

def preslovi(rec, cilj, spoji=True):
    """Prebacuje u ciljno pismo slova iz drugog pisma.

    Za ćirilicu, `spoji` određuje da li je nj jedno slovo (њ) ili dva (нј).
    """
    if cilj == LAT:
        sve_veliko = len(rec) > 1 and rec.isupper()
        zamene = (CIR_U_LAT.get(z, z) for z in rec)
        return "".join(z.upper() if sve_veliko else z for z in zamene)
    rezultat, i = [], 0
    while i < len(rec):
        par = rec[i:i + 2]
        if spoji and _dvoznak(par):
            slovo = DVOZNACI[preslovi(par.lower(), LAT)]
            rezultat.append(slovo.upper() if par[0].isupper() else slovo)
            i += 2
        else:
            rezultat.append(LAT_U_CIR.get(rec[i], rec[i]))
            i += 1
    return "".join(rezultat)


def _dvoznak(par):
    """lj, nj, dž ili dj u kojem je bar jedno slovo latinično."""
    return (
        len(par) == 2
        and any(pismo(z) == LAT for z in par)
        and "".join(CIR_U_LAT.get(z, z) for z in par.lower()) in DVOZNACI
    )


def _citanja(rec, cilj):
    dvosmislena = DVOSMISLENA_CIR if cilj == LAT else DVOSMISLENA_LAT
    po_izgledu = "".join(dvosmislena.get(z, z) for z in rec)
    citanja = [preslovi(rec, cilj)]
    if cilj == CIR:
        citanja.append(preslovi(rec, cilj, spoji=False))
    citanja.append(preslovi(po_izgledu, cilj))
    return [c for c in dict.fromkeys(citanja) if _cisto(c, cilj)]


def _cisto(rec, cilj):
    if cilj == CIR:
        return all(z in SRPSKA_CIR or pismo(z) is None for z in rec)
    return all(pismo(z) != CIR for z in rec)


def ispravi(rec, glavno):
    """Za reč sa oba pisma vraća (predlozi, sigurno)."""
    drugo = LAT if glavno == CIR else CIR
    strano = STRANO_IME.fullmatch(rec) if glavno == CIR else None
    if strano:
        return ["-".join(strano.groups()), *_citanja(rec, CIR)[:1]], False

    broj = Counter(pismo(z) for z in rec if z not in ISTOG_IZGLEDA)
    predlozi = _citanja(rec, glavno)
    if broj[drugo] > broj[glavno]:
        return list(dict.fromkeys(predlozi + _citanja(rec, drugo))), False
    return predlozi, len(predlozi) == 1


# --- Pregled teksta ----------------------------------------------------------

def _vise_slova(slova):
    if not slova[CIR] and not slova[LAT]:
        return None
    return CIR if slova[CIR] > slova[LAT] else LAT


def pregledaj(tekst):
    """Vraća (glavno pismo, greške, reči na drugom pismu).

    Greška je (početak, reč, vrsta, predlozi, sigurno).
    """
    proza = samo_proza(tekst)
    pasusi, ukupno = [], Counter()
    for od, do in _pasusi(proza):
        lista, slova = [], Counter()
        for m in REC.finditer(proza, od, do):
            rec = unicodedata.normalize("NFC", m.group().translate(BEZ_NEVIDLJIVIH))
            broj = Counter(pismo(z) for z in rec)
            lista.append((m.start(), m.group(), rec, broj))
            if not (broj[CIR] and broj[LAT]):
                slova.update(broj)
        ukupno.update(slova)
        pasusi.append((lista, slova))

    glavno_u_tekstu = _vise_slova(ukupno) or LAT
    greske, drugo = [], Counter()
    for lista, slova in pasusi:
        glavno = _vise_slova(slova) or glavno_u_tekstu
        for i, (pocetak, izvorno, rec, broj) in enumerate(lista):
            sredjena = rec.translate(LIGATURE)
            strana = [z for z in rec if pismo(z) == CIR and z not in SRPSKA_CIR]
            if broj[CIR] and broj[LAT]:
                predlozi, sigurno = ispravi(sredjena, glavno)
                greske.append((pocetak, izvorno, "oba pisma u jednoj reči", predlozi, sigurno))
            elif strana:
                vrsta = "slovo van srpske ćirilice: " + " ".join(strana)
                greske.append((pocetak, izvorno, vrsta, [], False))
            elif sredjena != rec or _razlozena(izvorno, rec):
                greske.append((pocetak, izvorno, "slovo zapisano neuobičajenim znakom", [sredjena], True))
            elif broj[CIR if glavno == LAT else LAT]:
                susedi = lista[max(i - 1, 0):i] + lista[i + 1:i + 2]
                if (
                    len(rec) > 1 and not rec.isupper() and susedi
                    and all(z in ISTOG_IZGLEDA for z in rec)
                    and all(set(s[3]) - {None} == {glavno} for s in susedi)
                ):
                    greske.append((pocetak, izvorno, "cela reč od slova drugog pisma",
                                   _citanja(rec, glavno), False))
                elif glavno == glavno_u_tekstu:
                    drugo[izvorno] += 1
        if glavno != glavno_u_tekstu:
            drugo.update(izvorno for _, izvorno, _, broj in lista if not broj[glavno_u_tekstu])
    return glavno_u_tekstu, greske, drugo


def _razlozena(izvorno, rec):
    """Da li je š, č, ć ili ž zapisano kao slovo i zaseban znak."""
    return any(rec.count(z) > izvorno.count(z) for z in "ščćžŠČĆŽ")


def popravi(tekst):
    """Vraća tekst u kojem su ispravljene samo sigurne greške."""
    izlaz, kraj = [], 0
    for pocetak, rec, _, predlozi, sigurno in pregledaj(tekst)[1]:
        if sigurno:
            izlaz += [tekst[kraj:pocetak], predlozi[0]]
            kraj = pocetak + len(rec)
    return "".join(izlaz) + tekst[kraj:]


# --- Komandna linija ---------------------------------------------------------

def tudja_slova(rec):
    """Slova pisma kojeg u reči ima manje."""
    slova = Counter(pismo(z) for z in rec)
    manje = CIR if slova[CIR] <= slova[LAT] else LAT
    return " ".join(f"{z} (U+{ord(z):04X})" for z in dict.fromkeys(rec) if pismo(z) == manje)


def izvestaj(ime, tekst):
    glavno, greske, drugo = pregledaj(tekst)
    print(f"{ime}: glavno pismo je {glavno}, grešaka: {len(greske)}")
    red, pocetak_reda, dokle = 1, 0, 0
    for pocetak, rec, vrsta, predlozi, sigurno in greske:
        red += tekst.count("\n", dokle, pocetak)
        pocetak_reda = max(pocetak_reda, tekst.rfind("\n", dokle, pocetak) + 1)
        dokle = pocetak
        poruka = f"  {red}:{pocetak - pocetak_reda + 1}  {rec}  {vrsta}"
        if vrsta.startswith("oba pisma"):
            poruka += f"; strana slova: {tudja_slova(rec)}"
        if predlozi:
            poruka += "; " + ("ispravno: " if sigurno else "proveri: ") + " ili ".join(predlozi)
        print(poruka)
    if drugo:
        spisak = ", ".join(rec for rec, _ in drugo.most_common(15))
        ostalo = f" i još {len(drugo) - 15}" if len(drugo) > 15 else ""
        print(f"  Cele reči na drugom pismu, proveri da li su namerne: {spisak}{ostalo}")
    return len(greske)


def procitaj(ime):
    if ime == "-":
        return sys.stdin.buffer.read().decode("utf-8")
    with open(ime, "rb") as f:
        return f.read().decode("utf-8")


def main(argumenti=None):
    for tok in (sys.stdout, sys.stderr):
        if hasattr(tok, "reconfigure"):
            tok.reconfigure(encoding="utf-8", errors="backslashreplace", newline="")

    parser = argparse.ArgumentParser(description="Nalazi pomešana pisma u srpskom tekstu.")
    parser.add_argument("fajlovi", nargs="+", metavar="FAJL", help="putanja ili - za standardni ulaz")
    parser.add_argument("--popravi", action="store_true",
                        help="ispiši tekst sa sigurnim ispravkama; fajl se ne menja")
    opcije = parser.parse_args(argumenti)
    if opcije.popravi and len(opcije.fajlovi) > 1:
        parser.error("--popravi radi sa jednim fajlom")

    ukupno = 0
    for ime in opcije.fajlovi:
        try:
            tekst = procitaj(ime)
        except (OSError, UnicodeDecodeError) as greska:
            print(f"{ime}: ne mogu da pročitam fajl ({greska})", file=sys.stderr)
            return 2
        bom = "\ufeff" if tekst.startswith("\ufeff") else ""
        tekst = tekst[len(bom):]
        if opcije.popravi:
            sys.stdout.write(bom + popravi(tekst))
        else:
            ukupno += izvestaj(ime, tekst)
    return 1 if ukupno else 0


if __name__ == "__main__":
    try:
        kod = main()
        sys.stdout.flush()
    except BrokenPipeError:  # npr. kad izlaz ide u head
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        kod = 1
    sys.exit(kod)
