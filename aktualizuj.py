#!/usr/bin/env python3
"""Zkontroluje pokusy.csv, recepty.json a kavy.json a vygeneruje z nich README.md a data.json."""
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

SLOZKA = Path(__file__).resolve().parent
MIN_HODNOCENI = 3  # od tolika ohodnocených pokusů (na počet porcí) řadí recepty hvězdičky
STAVY = {"osvedceny": "osvědčený", "vyzkouset": "neověřený", "neuplny": "chybí údaje"}  # i pořadí bez hvězdiček
METODY = {"v60": "V60", "switch": "Hario Switch", "aeropress": "AeroPress"}
KONEC = {"v60": "louhováno do", "switch": "otevřeno", "aeropress": "stlačeno"}
FAZE = ("zavreno", "otevreno", "louhovani", "stlaceni", "bloom", "protekani", "")
PARAMETRY = ["kava_g", "voda_g", "mleti", "teplota_c"]
TEXTY = ["manipulace", "chut", "libilo", "nelibilo", "zmena"]
SLOUPCE = (["datum", "kava", "metoda", "porce", "recept"] + PARAMETRY + ["konec_louhovani", "celkem", "hodnoceni", "vytazeni", "prazeno"]
           + TEXTY + [t + "_en" for t in TEXTY])
POLE_RECEPTU = (["id", "metoda", "porce", "stav", "nazev", "nazev_en"] + PARAMETRY
                + ["louhovani", "celkem", "manipulace", "manipulace_en", "kroky",
                   "poznamka", "poznamka_en", "zdroj", "zdroj_en", "odkaz"])
POLE_KAVY = ["nazev", "kratce", "dopita", "prazeno", "odruda", "stupen", "stupen_en", "puvod", "puvod_en",
             "zpracovani", "zpracovani_en", "tony", "tony_en"]
CISLO = r"\d+(\.\d+)?"
CAS = r"\d+:[0-5]\d"
FORMATY = {
    "metoda": "|".join(METODY), "porce": r"[12]", "kava_g": CISLO, "voda_g": CISLO,
    "mleti": CISLO + r"(\+\d+)?",  # 7+2 = číslo 7 a 2 kliky navíc
    "teplota_c": f"~?{CISLO}(–{CISLO})?", "louhovani": CAS, "konec_louhovani": CAS,
    "celkem": f"~?{CAS}(–{CAS})?", "hodnoceni": r"([1-4](\.5)?|5)",
    "vytazeni": "malo|akorat|moc",
}


def je_datum(x):
    try:
        return date.fromisoformat(x).isoformat() == x
    except ValueError:
        return False


def nacti_kavy():
    kavy = json.loads((SLOZKA / "kavy.json").read_text(encoding="utf-8"))
    chyby = []
    for k in kavy:
        kde = f"káva {k.get('nazev') or '?'}"
        if sorted(k) != sorted(POLE_KAVY):
            chyby.append(f"{kde}: nesedí pole: {', '.join(sorted(set(k) ^ set(POLE_KAVY)))}")
            continue
        if not k["nazev"] or not k["kratce"]:
            chyby.append(f"{kde}: nazev a kratce musí být vyplněné")
        if not isinstance(k["dopita"], bool):
            chyby.append(f"{kde}: dopita má být true nebo false")
        if k["prazeno"] and not je_datum(k["prazeno"]):
            chyby.append(f"{kde}: prazeno má být RRRR-MM-DD, je „{k['prazeno']}“")
        for t in ("stupen", "puvod", "zpracovani", "tony"):
            if bool(k[t]) != bool(k[t + "_en"]):
                chyby.append(f"{kde}: {t} a {t}_en musí být vyplněné obě, nebo žádné")
    if len({k.get("nazev") for k in kavy}) != len(kavy):
        chyby.append("dvě kávy mají stejný nazev")
    if chyby:
        sys.exit("Nic se nezměnilo, oprav kavy.json:\n- " + "\n- ".join(chyby))
    return sorted(kavy, key=lambda k: k["dopita"])  # dopité až na konec


def nacti_recepty():
    recepty = json.loads((SLOZKA / "recepty.json").read_text(encoding="utf-8"))
    chyby, videne = [], set()
    for r in recepty:
        kde = f"recept {r.get('id', '?')}"
        if sorted(r) != sorted(POLE_RECEPTU):
            chyby.append(f"{kde}: nesedí pole: {', '.join(sorted(set(r) ^ set(POLE_RECEPTU)))}")
            continue
        if r["id"] in videne:
            chyby.append(f"{kde}: id je tam dvakrát")
        videne.add(r["id"])
        if r["porce"] not in (1, 2) or r["stav"] not in STAVY or r["metoda"] not in METODY:
            chyby.append(f"{kde}: porce 1 nebo 2, stav {' / '.join(STAVY)}, metoda {' / '.join(METODY)}")
        for pole in PARAMETRY + ["louhovani", "celkem"]:
            if r[pole] and not re.fullmatch(FORMATY[pole], r[pole]):
                chyby.append(f"{kde}: {pole} má špatný formát: „{r[pole]}“")
        if r["stav"] != "neuplny" and not (r["kava_g"] and r["voda_g"] and r["kroky"]):
            chyby.append(f"{kde}: chybí gramy nebo postup, stav má být neuplny")
        for t in ("nazev", "manipulace", "poznamka", "zdroj"):
            if bool(r[t]) != bool(r[t + "_en"]):
                chyby.append(f"{kde}: {t} a {t}_en musí být vyplněné obě, nebo žádné")
        for k in r["kroky"]:
            if not (k.get("co") and k.get("co_en")) or k.get("faze") not in FAZE \
                    or not re.fullmatch(f"({CAS})?", k.get("cas", "?")):
                chyby.append(f"{kde}: špatný krok: {k}")
    if chyby:
        sys.exit("Nic se nezměnilo, oprav recepty.json:\n- " + "\n- ".join(chyby))
    return recepty


def nacti_pokusy(recepty, kavy):
    podle_id = {r["id"]: (r["metoda"], str(r["porce"])) for r in recepty}
    nazvy_kav = {k["nazev"] for k in kavy}
    chyby, pokusy = [], []
    with open(SLOZKA / "pokusy.csv", encoding="utf-8", newline="") as f:
        ctecka = csv.DictReader(f)
        if ctecka.fieldnames != SLOUPCE:
            sys.exit("Chyba: hlavička pokusy.csv má být:\n" + ",".join(SLOUPCE))
        for r in ctecka:
            kde = f"řádek {ctecka.line_num}"
            if None in r or None in r.values():
                chyby.append(f"{kde}: nesedí počet sloupců (text s čárkou patří do uvozovek)")
                continue
            r = {k: v.strip() for k, v in r.items()}
            if not je_datum(r["datum"]):
                chyby.append(f"{kde}: datum má být RRRR-MM-DD, je „{r['datum']}“")
            elif r["prazeno"] and (not je_datum(r["prazeno"]) or r["prazeno"] > r["datum"]):
                chyby.append(f"{kde}: prazeno má být RRRR-MM-DD a ne později než pokus, je „{r['prazeno']}“")
            for povinne in ("kava", "metoda", "porce"):
                if not r[povinne]:
                    chyby.append(f"{kde}: chybí {povinne}")
            for s, vzor in FORMATY.items():
                if r.get(s) and not re.fullmatch(vzor, r[s]):
                    chyby.append(f"{kde}: {s} má špatný formát: „{r[s]}“")
            if r["kava"] and r["kava"] not in nazvy_kav:
                chyby.append(f"{kde}: káva „{r['kava']}“ není v kavy.json")
            if r["recept"] and podle_id.get(r["recept"]) != (r["metoda"], r["porce"]):
                chyby.append(f"{kde}: recept „{r['recept']}“ pro {r['metoda']} a porce {r['porce']} v recepty.json není")
            for t in TEXTY:
                if bool(r[t]) != bool(r[t + "_en"]):
                    chyby.append(f"{kde}: {t} a {t}_en musí být vyplněné obě, nebo žádné")
            pokusy.append(r)
    if chyby:
        sys.exit("Nic se nezměnilo, oprav pokusy.csv:\n- " + "\n- ".join(chyby))
    # Nejnovější nahoře, ve stejný den rozhoduje pozdější řádek.
    return [r for _, r in sorted(enumerate(pokusy), key=lambda x: (x[1]["datum"], x[0]), reverse=True)]


def serad(recepty, pokusy, porce):
    """Recepty pro daný počet porcí i s průměrem hvězdiček, nejlepší první."""
    vybrane = []
    for r in recepty:
        if r["porce"] == porce:
            znamky = [float(p["hodnoceni"]) for p in pokusy if p["recept"] == r["id"] and p["hodnoceni"]]
            prumer = round(sum(znamky) / len(znamky), 1) if znamky else None
            vybrane.append({**r, "hodnocenych": len(znamky), "prumer": prumer})
    podle_stavu = lambda r: list(STAVY).index(r["stav"])
    if sum(r["hodnocenych"] for r in vybrane) < MIN_HODNOCENI:
        return sorted(vybrane, key=podle_stavu)
    return sorted(vybrane, key=lambda r: (-(r["prumer"] or 0), -r["hodnocenych"], podle_stavu(r)))


def cz_datum(d):
    r, m, den = d.split("-")
    return f"{int(den)}. {int(m)}. {r}"


def cz_mleti(m):
    cislo, _, kliky = m.partition("+")
    if not kliky:
        return cz(cislo)
    return f"{cz(cislo)} + {kliky} {'klik' if kliky == '1' else 'kliky' if kliky in '234' else 'kliků'}"


def cz(x):
    return f"{x:g}".replace(".", ",") if isinstance(x, float) else str(x).replace(".", ",").replace("|", "/")


def hvezdy(x):
    return "★" * int(x) + ("½" if float(x) % 1 >= 0.5 else "") + f" ({cz(x)} z 5)"


def stav_receptu(r):
    if r["hodnocenych"]:
        return f"{hvezdy(r['prumer'])}, hodnocení: {r['hodnocenych']}"
    return STAVY[r["stav"]] + ", zatím bez hvězdiček"


def nazev(r):
    metoda = METODY[r["metoda"]]
    return r["nazev"] if r["nazev"] == metoda else f"{r['nazev']} ({metoda})"


def parametry(x):
    """Gramy, mletí a teplota receptu nebo pokusu; co není známé, se vynechá."""
    casti = [f"{cz(x['kava_g'])} g / {cz(x['voda_g'])} g" if x["kava_g"] and x["voda_g"] else "",
             f"mletí {cz_mleti(x['mleti'])}" if x["mleti"] else "",
             f"{cz(x['teplota_c']).replace('~', 'cca ')} °C" if x["teplota_c"] else "",
             f"{KONEC[x['metoda']]} {x['konec_louhovani']}" if x.get("konec_louhovani") else "",
             f"celkem {x['celkem'].replace('~', 'cca ')}" if x["celkem"] else ""]
    return ", ".join(c for c in casti if c)


def readme(data):
    r = ["# Coffee Log", "",
         "Můj kávový deník, stránka: https://kafcoo.github.io/coffee-log/", "",
         "Mlýnek Timemore C5 Pro. Přehled se generuje z [pokusy.csv](pokusy.csv) a [recepty.json](recepty.json).", ""]
    for porce, nadpis in ((1, "1 porce"), (2, "2 porce")):
        r += [f"## {nadpis}", ""]
        serazene = data["recepty"][str(porce)]
        for x in serazene[:2]:
            r += [f"### {nazev(x)}", "", stav_receptu(x), "", f"**{parametry(x)}**", ""]
            for k in x["kroky"]:
                ventil = {"otevreno": " (otevřeno)", "zavreno": " (zavřeno)"}.get(k["faze"], "")
                r.append(f"- {k['cas'] + ventil + ': ' if k['cas'] else ''}{k['co']}")
            r += ["", x["poznamka"], ""] if x["poznamka"] else [""]
        if serazene[2:]:
            r += ["### Další", ""]
            r += [f"- **{nazev(x)}**, {stav_receptu(x)}: {parametry(x)}" for x in serazene[2:]] + [""]
    posledni = data["pokusy"][:5]
    for nadpis, pole in (("Co se povedlo", "libilo"), ("Co se nepovedlo", "nelibilo")):
        r += [f"## {nadpis}", ""]
        radky = [f"- {p[pole]} ({p['kava']}, {cz_datum(p['datum'])})" for p in posledni if p[pole]]
        r += (radky or ["Zatím nic."]) + [""]
    r += ["## Poslední pokusy", ""]
    for p in posledni:
        hodn = hvezdy(float(p["hodnoceni"])) if p["hodnoceni"] else "bez hodnocení"
        if p["recept"]:
            hodn = f"{data['nazvy'][p['recept']]}, {hodn}"
        else:
            hodn = f"{METODY[p['metoda']]}, {hodn}"
        r += [f"**{cz_datum(p['datum'])}, {p['kava']}**, {hodn}  "]
        r.append(parametry(p) + "  ")
        if p["manipulace"]:
            r.append(f"Postup: {p['manipulace']}  ")
        if p["chut"]:
            r.append(f"Chuť: {p['chut']}  ")
        if p["zmena"]:
            r.append(f"Příště: {p['zmena']}")
        r.append("")
    return "\n".join(r).rstrip() + "\n"


def main():
    kavy = nacti_kavy()
    recepty = nacti_recepty()
    pokusy = nacti_pokusy(recepty, kavy)
    data = {"kavy": kavy, "nazvy": {r["id"]: nazev(r) for r in recepty},
            "recepty": {str(n): serad(recepty, pokusy, n) for n in (1, 2)}, "pokusy": pokusy}
    (SLOZKA / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (SLOZKA / "README.md").write_text(readme(data), encoding="utf-8")
    print(f"Hotovo. Počet pokusů: {len(pokusy)}. README.md a data.json jsou aktuální.")


if __name__ == "__main__":
    main()
