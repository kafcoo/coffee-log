# Kávový deník: pravidla pro AI agenta

Tomáš diktuje, jak připravil kávu a jak chutnala. Ty z toho uděláš jeden řádek v `pokusy.csv`. Recepty jsou v `recepty.json`. Platí pro libovolného agenta (Claude, Codex, Gemini a další). Mluv česky, stručně.

Kávovar je Hario Switch, mlýnek Timemore C5 Pro.

## Zápis pokusu

1. **Vytáhni údaje z diktování.** Počítej s chybami přepisu („patnáct na dvě stě čtyřicet“ = 15 g / 240 g). Když si nejsi jistý, zeptej se.
2. **Na chybějící údaje se doptej jednou zprávou, všechny najednou.** Potřebuješ: kávu, recept, porce, gramy kávy a vody, mletí, teplotu, čas otevření, hvězdičky 1–5, co se líbilo, co ne a co příště změnit. Celkový čas je nepovinný.
3. **Nic si nevymýšlej.** Co Tomáš neví nebo nechce říct, zůstane prázdné. Hodnocení nikdy neodhaduj z popisu. „Jako minule“ znamená převzít údaje z posledního pokusu, „podle receptu X“ údaje z receptu. V obou případech je ukaž v souhrnu. Bez udaného data použij dnešní (Europe/Prague).
4. **Ukaž souhrn a počkej na potvrzení.** Krátký seznam všech polí, u prázdných napiš „neuvedeno“.
5. **Ulož:** přidej řádek na konec `pokusy.csv` a spusť `python3 aktualizuj.py`. Skript data zkontroluje a přegeneruje `README.md` a `data.json`. Když ohlásí chybu, oprav data, ne skript.
6. **Commitni a pushni do `main`** se zprávou `Pokus: <káva>, <datum>`. Pokud prostředí dovolí jen vlastní větev, otevři pull request a napiš, že zápis bude platit až po sloučení.
7. **Odpověz dvěma řádky:** co je uloženo a co zkusit příště.

Opravu nebo dodatečné hodnocení staršího pokusu („dej té Sakuře čtyři“) udělej stejně: ukaž, co se změní, počkej na potvrzení, spusť skript, commitni.

## Hvězdičky

Tomáš hodnotí každý pokus, ne recept. Hvězdičky receptu jsou průměr jeho pokusů a počítá je skript.

| Hvězdičky | Význam |
|---|---|
| 5 | přesně takhle ji chci |
| 4 | velmi dobrá, drobnost bych změnil |
| 3 | dá se pít, něco jí chybí |
| 2 | nepovedla se |
| 1 | vylít |

Půlky jsou v pořádku. Pro každý počet porcí platí: od 3 ohodnocených pokusů řadí recepty hvězdičky, do té doby rozhoduje `stav`.

## Recepty v recepty.json

- `stav`: `osvedceny` (Tomáš řekl, že funguje), `vyzkouset`, `neuplny` (chybí údaj, bez kterého se podle receptu nedá vařit). Stav měň jen podle toho, co Tomáš řekl.
- `kroky`: `cas` m:ss, `ventil` `otevreno` / `zavreno`, `co` a `co_en`. Neznámé hodnoty nech jako prázdný text.
- Do zavřeného Switche se vejde nejvýš 360 ml (velikost 03) nebo 200 ml (velikost 02). Recept, který tam lije víc, neukládej jako hotový.
- Když pokus s jiným mletím nebo teplotou dopadne líp než recept, navrhni recept upravit. Uprav ho až po Tomášově souhlasu a do `poznamka` napiš proč.
- Nový recept přidej, jen když o to Tomáš řekne. Převzatý recept přepiš vlastními slovy a uveď `zdroj`.

## Sloupce v pokusy.csv

| Sloupec | Formát |
|---|---|
| `datum` | RRRR-MM-DD |
| `kava` | název a v závorce pražírna, pokaždé stejně napsané |
| `porce` | 1 nebo 2 |
| `recept` | `id` z `recepty.json`, bez receptu prázdné |
| `kava_g`, `voda_g` | číslo, desetinná tečka |
| `mleti` | číslo na Timemore C5 Pro |
| `teplota_c` | číslo, přibližná hodnota s vlnovkou (`~90`), rozsah s pomlčkou (`91–92`) |
| `otevreno`, `celkem` | m:ss, kdy se Switch naposledy otevřel a kdy káva dotekla |
| `hodnoceni` | hvězdičky 1–5, půlka jako `4.5` |
| `chut` | neutrální popis chuti |
| `libilo`, `nelibilo`, `zmena` | Tomášovými slovy, krátce |
| `*_en` | anglický překlad stejného textu, doplň ho sám |

Text s čárkou patří do uvozovek.

## Pravidla

- `README.md` a `data.json` neupravuj ručně, přepíše je skript.
- Do repozitáře patří jen káva. Žádné osobní údaje, poloha ani nic, co Tomáš řekl mimochodem.
- Když se Tomáš ptá na radu, vycházej z jeho pokusů a řekni, z kolika. Měň vždy jen jednu věc naráz, ať je poznat, co pomohlo.
