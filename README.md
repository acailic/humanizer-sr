# humanizer-sr

[![Provera](https://github.com/acailic/humanizer-sr/actions/workflows/provera.yml/badge.svg)](https://github.com/acailic/humanizer-sr/actions/workflows/provera.yml)

Skill za AI agente koji čisti „AI srpski“: kalkove s engleskog, ukočeno „Vi“, pomešana pisma i fraze koje niko ne izgovara. Radi na ćirilici i latinici, ekavici i ijekavici.

*An agent skill that removes AI-sounding phrasing from Serbian text: English calques, stiff formal address, mixed Cyrillic and Latin, Croatian leakage. Serbian adaptation of [blader/humanizer](https://github.com/blader/humanizer).*

```bash
npx skills add acailic/humanizer-sr
```

## Šta menja

| Nacrt | Prerada |
|---|---|
| Na kraju dana, naš cilj je da adresiramo izazove sa kojima se timovi suočavaju i napravimo razliku u njihovom svakodnevnom radu. | Cilj nam je da timovima olakšamo svakodnevni posao. |
| Ljubazno Vas molimo da izvršite unos Vaših podataka kako bismo Vam omogućili pristup Vašem nalogu. | Unesite podatke da biste pristupili nalogu. |
| Zahtev je odobren od strane komisije, a korisnici su obavešteni od strane podrške. | Zahtev je odobrila komisija, a korisnike je obavestila podrška. |
| Zdravo Nemanja, da li biste bili u mogućnosti da mi pozajmite Vašu bušilicu tokom vikenda? | Ćao, Nemanja, možeš li da mi pozajmiš bušilicu za vikend? |
| Naravno! Evo sažetka: rok je pomeren na četvrtak. Slobodno pitajte ako vam treba još nešto! | Rok je pomeren na četvrtak. |

Dobar tekst ostaje kakav jeste. Skill ne dira citate, brojeve, rokove i zaključak autora i ne dodaje sleng ni greške da bi tekst „delovao ljudski“. Cilj je čitljiv srpski, ne varanje AI detektora.

## Kako se koristi

| Šta hoćeš | Šta napišeš |
|---|---|
| Samo preradu | `Humanizuj ovo:` i tekst |
| Preradu i objašnjenje | `Humanizuj ovo i pokaži izmene.` |
| Samo primedbe | `Pregledaj ovo i nađi AI srpski. Ne prepravljaj.` |
| Izmenu fajla | `Humanizuj prozu u docs/objava.md.` |
| Svoj stil | `Humanizuj ovo mojim stilom.`, pa uzorak od dva-tri pasusa i nacrt |

U alatima sa komandama radi i `/humanizer-sr`, a posle instalacije kao Claude Code plugin `/humanizer-sr:humanizer-sr`.

## Instalacija

**Claude Code**

```text
/plugin marketplace add acailic/humanizer-sr
/plugin install humanizer-sr@humanizer-sr
```

**Codex, Cursor i drugi agenti**

```bash
npx skills add acailic/humanizer-sr --global --agent codex
npx skills add acailic/humanizer-sr --global --agent cursor
```

**Claude aplikacija:** preuzmi `humanizer-sr.zip` iz poslednjeg [izdanja](https://github.com/acailic/humanizer-sr/releases) i dodaj ga kao skill u podešavanjima. Može i [ZIP celog repoa](https://github.com/acailic/humanizer-sr/archive/refs/heads/main.zip), ali prvo raspakuj folder, preimenuj ga u `humanizer-sr` i ponovo ga zapakuj.

**Bez instalacije:** otvori [SKILL.md](SKILL.md), nalepi ga u razgovor i ispod dodaj tekst.

## 29 obrazaca

| Odeljak | Obrasci |
|---|---|
| **A. Srpski preveden s engleskog** | 1. kalkovi · 2. „od strane“ · 3. višak zamenica i „vaš“ · 4. imenice umesto glagola · 5. engleski red reči · 6. ukočeno „Vi“ · 7. obraćanje bez vokativa · 8. pomešana pisma · 9. hrvatski u ekavskom tekstu · 10. engleski pravopis |
| **B. Namešten ton** | 11. nije X, već Y · 12. poenta u jednoj rečenici · 13. izreke koje zvuče duboko · 14. najava umesto sadržaja · 15. rasprava ni sa kim |
| **C. Ritam po šablonu** | 16. trojke na silu · 17. isti početak · 18. crta umesto svega · 19. ograda na ogradu |
| **D. Naduvano** | 20. omiljene reči modela · 21. naduvan značaj · 22. zaključak zakačen na kraj rečenice · 23. reklamni jezik · 24. pozajmljen autoritet · 25. „predstavlja“ i „poseduje“ |
| **E. Formatiranje i ostaci** | 26. ukrasi · 27. ostaci četbota · 28. tekst o tekstu · 29. objašnjavanje onoga što čitalac zna |

Svaki obrazac ima primer u [SKILL.md](SKILL.md), a gde je lako preterati i primer onoga što treba ostaviti.

## Provera pisma

Reč `grаd` izgleda ispravno, ali je u njoj ćirilično `а`. Pretraga je ne nalazi, a ni model je ne vidi pouzdano. Zato uz skill ide mala skripta, u folderu `scripts` instaliranog skilla. Treba joj samo Python 3.9 ili noviji.

```console
$ python3 scripts/pismo.py tekst.md
tekst.md: glavno pismo je latinica, grešaka: 2
  1:14  grаd  oba pisma u jednoj reči; strana slova: а (U+0430); ispravno: grad
  3:1  сvet  oba pisma u jednoj reči; strana slova: с (U+0441); proveri: svet ili cvet
```

`--popravi` ispisuje ispravljen tekst, a fajl ne menja. Popravlja samo reči koje imaju jedno moguće čitanje. Drugu reč iz primera ostavlja tebi, jer ćirilično `с` može da bude s po glasu i c po izgledu. Isto važi za `nj` u ćiriličnoj reči, koje može da bude њ ili нј. Kod, URL-ove, odredišta linkova i mejl adrese preskače.

## Odnos prema originalu

Način rada i obrasci od 11. do 29. prerađeni su iz [blader/humanizer](https://github.com/blader/humanizer) 5.0.2, sa novim, srpskim primerima. Odeljak A i skripta su napisani za ovaj repo. Ideja za lokalnu verziju došla je od kineske, [op7418/Humanizer-zh](https://github.com/op7418/Humanizer-zh).

Spisak kalkova i fraza je urednički izbor, a ne rezultat merenja na korpusu. Kad se raziđe sa Pravopisom Matice srpske, važi Pravopis.

## Doprinos

Nedostaje ti neki kalk ili skill kvari dobru rečenicu? [Otvori issue](https://github.com/acailic/humanizer-sr/issues) sa originalom, preradom i onim što bi ti napisao. Pravila za izmene su u [AGENTS.md](AGENTS.md).

## Izvori

- [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing), Vikipedija na engleskom
- T. Stanković, [Uticaj engleskog jezika na pravopisnu pseudonormu u srpskom](https://metodickividici.ff.uns.ac.rs/index.php/MV/article/download/2092/2114/3728), Metodički vidici 16/1, 2025 (veliko slovo)
- [O deklinaciji prezimena ženskih osoba](https://www.ossj.rs/odluke-i-saopstenja/o-deklinaciji-prezimena-zenskih-osoba/), Odbor za standardizaciju srpskog jezika
- [O glagolu „trebati“](https://n1info.rs/magazin/lifestyle/glagol-trebati-upotreba-greske-srpski-jezik/), N1, sa objašnjenjem Rade Stijović iz Instituta za srpski jezik SANU
- [Kako da prepoznate ChatGPT tekst](https://vreme.com/mozaik/test-modernog-doba-kako-da-prepoznate-chatgpt-tekst/), Vreme (crta i „nije ovo, već ono“)
- [ChatGPT i Claude bez hrvatizama](https://www.itnetwork.rs/kako-da-naterate-chatgpt-i-claude-da-pisu-savrsen-srpski-jezik-bez-hrvatizama-i-cudnih-prevoda/), ITNetwork

## Licenca

[MIT](LICENSE)
