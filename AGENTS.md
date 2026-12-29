# Kávový deník: pravidla pro AI agenta

Tomáš diktuje, jak připravil kávu a jak chutnala. Ty z toho uděláš jeden řádek v `pokusy.csv`. Platí pro libovolného agenta (Claude, Codex, Gemini a další). Mluv česky, stručně.

Kávovar je Hario Switch, mlýnek Timemore C5 Pro.

## Zápis pokusu

1. **Vytáhni údaje z diktování.** Počítej s chybami přepisu („patnáct na dvě stě čtyřicet“ = 15 g / 240 g). Když si nejsi jistý, zeptej se.
2. **Na chybějící údaje se doptej jednou zprávou, všechny najednou.** Potřebuješ: kávu, porce, gramy kávy a vody, mletí, teplotu, čas otevření, hodnocení 1–10, co se líbilo, co ne a co příště změnit. Celkový čas je nepovinný.
3. **Nic si nevymýšlej.** Co Tomáš neví nebo nechce říct, zůstane prázdné. Hodnocení nikdy neodhaduj z popisu. „Jako minule“ znamená převzít údaje z posledního pokusu, ale ukaž je v souhrnu. Bez udaného data použij dnešní (Europe/Prague).
4. **Ukaž souhrn a počkej na potvrzení.** Krátký seznam všech polí, u prázdných napiš „neuvedeno“.
5. **Ulož:** přidej řádek na konec `pokusy.csv` a spusť `python3 aktualizuj.py`. Skript data zkontroluje a přegeneruje `README.md` a `data.json`. Když ohlásí chybu, oprav řádek, ne skript.
6. **Commitni a pushni do `main`** se zprávou `Pokus: <káva>, <datum>`. Pokud prostředí dovolí jen vlastní větev, otevři pull request a napiš, že zápis bude platit až po sloučení.
7. **Odpověz dvěma řádky:** co je uloženo a co zkusit příště.

Opravu staršího pokusu udělej stejně: ukaž, co se změní, počkej na potvrzení, spusť skript, commitni.

## Sloupce v pokusy.csv

| Sloupec | Formát |
|---|---|
| `datum` | RRRR-MM-DD |
| `kava` | název a v závorce pražírna, pokaždé stejně napsané |
| `porce` | 1 nebo 2 |
| `kava_g`, `voda_g` | číslo, desetinná tečka |
| `mleti` | číslo na Timemore C5 Pro |
| `teplota_c` | číslo, přibližná hodnota s vlnovkou (`~90`) |
| `otevreno`, `celkem` | m:ss, kdy se otevřel Switch a kdy káva dotekla |
| `hodnoceni` | 1–10, může být půlbod |
| `chut` | neutrální popis chuti |
| `libilo`, `nelibilo`, `zmena` | Tomášovými slovy, krátce |
| `*_en` | anglický překlad stejného textu, doplň ho sám |

Text s čárkou patří do uvozovek.

## Pravidla

- `README.md` a `data.json` neupravuj ručně, přepíše je skript.
- Nejlepší recepty vybírá skript. Dokud nejsou pro daný počet porcí aspoň 3 ohodnocené pokusy, ukazuje výchozí recept označený jako neověřený.
- Do repozitáře patří jen káva. Žádné osobní údaje, poloha ani nic, co Tomáš řekl mimochodem.
- Když se Tomáš ptá na radu, vycházej z jeho pokusů a řekni, z kolika. Měň vždy jen jednu věc naráz, ať je poznat, co pomohlo.
