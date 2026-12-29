# Pravila za izmene

Skill je običan Markdown i nema build. `SKILL.md` je ono što agent čita pri svakoj upotrebi, pa neka ostane ispod 4.500 reči.

## Fajlovi

- `SKILL.md`: uputstvo i 29 obrazaca. Kad se drugi fajl ne slaže s njim, važi `SKILL.md`.
- `scripts/pismo.py`: provera pisma, samo standardna biblioteka.
- `tests/test_pismo.py`: testovi skripte.
- `tests/izmene.md`: ručne provere prerade. Prođi ih kad menjaš `SKILL.md`.
- `.claude-plugin/`: manifesti za Claude Code.

## Kad menjaš obrasce

- Novi obrazac dodaj samo ako ga postojeći ne pokrivaju. Novi kalk obično ide u tabelu u §1.
- Za svaki kalk navedi engleski izvor. Ako izraz ima i doslovno značenje, dodaj primer šta ostaje.
- Ne proglašavaj greškom ono što je u srpskom ispravno. Kad nisi siguran, proveri u Pravopisu ili rečniku.
- „Posle“ ne sme da sadrži podatak kojeg nema u „Pre“.
- Uskladi brojeve i nazive obrazaca u `SKILL.md` i `README.md`.
- Verzija je ista u `SKILL.md`, `CHANGELOG.md` i `.claude-plugin/plugin.json`.
- Primere sa pomešanim pismom stavi u kod (`` ` ``), da ih provera preskoči.

## Kad menjaš `pismo.py`

`--popravi` sme da promeni samo reč koja ima jedno moguće čitanje. Kad nisi siguran, reč prijavi i ponudi oba čitanja.

## Pre slanja

```bash
python3 -m unittest discover -s tests
python3 scripts/pismo.py SKILL.md README.md AGENTS.md CHANGELOG.md tests/izmene.md
claude plugin validate .
```

Novo izdanje: podigni verziju, dopuni `CHANGELOG.md` i pošalji tag `v1.2.3` ili objavi izdanje sa tim tagom na GitHubu. GitHub Actions dodaje `humanizer-sr.zip`.
