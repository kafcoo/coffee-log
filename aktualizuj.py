#!/usr/bin/env python3
"""Zkontroluje pokusy.csv a recepty.json a vygeneruje z nich README.md a data.json."""
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

SLOZKA = Path(__file__).resolve().parent
MIN_HODNOCENI = 3  # od tolika ohodnocených pokusů (na počet porcí) řadí recepty hvězdičky
STAVY = {"osvedceny": "osvědčený", "vyzkouset": "neověřený", "neuplny": "chybí údaje"}  # i pořadí bez hvězdiček
PARAMETRY = ["kava_g", "voda_g", "mleti", "teplota_c"]
TEXTY = ["chut", "libilo", "nelibilo", "zmena"]
SLOUPCE = (["datum", "kava", "porce", "recept"] + PARAMETRY + ["otevreno", "celkem", "hodnoceni"]
           + TEXTY + [t + "_en" for t in TEXTY])
POLE_RECEPTU = (["id", "porce", "stav", "nazev", "nazev_en"] + PARAMETRY
                + ["celkem", "kroky", "poznamka", "poznamka_en", "zdroj", "zdroj_en"])
CISLO = r"\d+(\.\d+)?"
CAS = r"\d+:[0-5]\d"
FORMATY = {
    "porce": r"[12]", "kava_g": CISLO, "voda_g": CISLO, "mleti": CISLO,
    "teplota_c": f"~?{CISLO}(–{CISLO})?", "otevreno": CAS, "celkem": f"{CAS}(–{CAS})?",
    "hodnoceni": r"([1-4](\.5)?|5)",
}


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
        if r["porce"] not in (1, 2) or r["stav"] not in STAVY:
            chyby.append(f"{kde}: porce má být 1 nebo 2 a stav jeden z: {', '.join(STAVY)}")
        for pole in PARAMETRY + ["celkem"]:
            if r[pole] and not re.fullmatch(FORMATY[pole], r[pole]):
                chyby.append(f"{kde}: {pole} má špatný formát: „{r[pole]}“")
        if r["stav"] != "neuplny" and not all(r[k] for k in PARAMETRY):
            chyby.append(f"{kde}: chybí gramy, mletí nebo teplota, stav má být neuplny")
        for t in ("nazev", "poznamka", "zdroj"):
            if bool(r[t]) != bool(r[t + "_en"]):
                chyby.append(f"{kde}: {t} a {t}_en musí být vyplněné obě, nebo žádné")
        for k in r["kroky"]:
            if not (k.get("co") and k.get("co_en")) or k.get("ventil") not in ("otevreno", "zavreno", "") \
                    or not re.fullmatch(f"({CAS})?", k.get("cas", "?")):
                chyby.append(f"{kde}: špatný krok: {k}")
    if chyby:
        sys.exit("Nic se nezměnilo, oprav recepty.json:\n- " + "\n- ".join(chyby))
    return recepty


def nacti_pokusy(recepty):
    porce_receptu = {r["id"]: str(r["porce"]) for r in recepty}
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
            try:
                if date.fromisoformat(r["datum"]).isoformat() != r["datum"]:
                    raise ValueError
            except ValueError:
                chyby.append(f"{kde}: datum má být RRRR-MM-DD, je „{r['datum']}“")
            for povinne in ("kava", "porce"):
                if not r[povinne]:
                    chyby.append(f"{kde}: chybí {povinne}")
            for s, vzor in FORMATY.items():
                if r[s] and not re.fullmatch(vzor, r[s]):
                    chyby.append(f"{kde}: {s} má špatný formát: „{r[s]}“")
            if r["recept"] and porce_receptu.get(r["recept"]) != r["porce"]:
                chyby.append(f"{kde}: recept „{r['recept']}“ pro {r['porce']} porce v recepty.json není")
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


def cz(x):
    return f"{x:g}".replace(".", ",") if isinstance(x, float) else str(x).replace(".", ",").replace("|", "/")


def hvezdy(x):
    return "★" * int(x) + ("½" if float(x) % 1 >= 0.5 else "") + f" ({cz(x)} z 5)"


def stav_receptu(r):
    if r["hodnocenych"]:
        return f"{hvezdy(r['prumer'])}, hodnocení: {r['hodnocenych']}"
    return STAVY[r["stav"]] + ", zatím bez hvězdiček"


def readme(data):
    r = ["# Kávový deník", "",
         "Hario Switch, mlýnek Timemore C5 Pro. Přehled se generuje z [pokusy.csv](pokusy.csv) a [recepty.json](recepty.json).", ""]
    for porce, nadpis in ((1, "1 porce"), (2, "2 porce")):
        r += [f"## {nadpis}", ""]
        serazene = data["recepty"][str(porce)]
        for x in serazene[:2]:
            r += [f"### {x['nazev']}", "", stav_receptu(x), ""]
            if all(x[k] for k in PARAMETRY):
                r += [f"**{cz(x['kava_g'])} g / {cz(x['voda_g'])} g, mletí {cz(x['mleti'])}, {cz(x['teplota_c'])} °C**", ""]
            for k in x["kroky"]:
                ventil = {"otevreno": " (otevřeno)", "zavreno": " (zavřeno)", "": ""}[k["ventil"]]
                r.append(f"- {k['cas'] + ventil + ': ' if k['cas'] else ''}{k['co']}")
            r += ["", x["poznamka"], ""] if x["poznamka"] else [""]
        if serazene[2:]:
            r += ["Další: " + "; ".join(f"{x['nazev']} ({stav_receptu(x)})" for x in serazene[2:]), ""]
    posledni = data["pokusy"][:5]
    for nadpis, pole in (("Co se povedlo", "libilo"), ("Co se nepovedlo", "nelibilo")):
        r += [f"## {nadpis}", ""]
        radky = [f"- {p[pole]} ({p['kava']}, {cz_datum(p['datum'])})" for p in posledni if p[pole]]
        r += (radky or ["Zatím nic."]) + [""]
    r += ["## Poslední pokusy", ""]
    for p in posledni:
        hodn = hvezdy(float(p["hodnoceni"])) if p["hodnoceni"] else "bez hodnocení"
        if p["recept"]:
            hodn = f"recept {data['nazvy'][p['recept']]}, {hodn}"
        r += [f"**{cz_datum(p['datum'])}, {p['kava']}**, {hodn}  "]
        casti = [f"{cz(p['kava_g'])} g / {cz(p['voda_g'])} g" if p["kava_g"] and p["voda_g"] else "",
                 f"mletí {cz(p['mleti'])}" if p["mleti"] else "",
                 f"{cz(p['teplota_c']).replace('~', 'cca ')} °C" if p["teplota_c"] else "",
                 f"otevřeno {p['otevreno']}" if p["otevreno"] else "",
                 f"celkem {p['celkem']}" if p["celkem"] else ""]
        r.append(", ".join(c for c in casti if c) + "  ")
        if p["chut"]:
            r.append(f"Chuť: {p['chut']}  ")
        if p["zmena"]:
            r.append(f"Příště: {p['zmena']}")
        r.append("")
    return "\n".join(r).rstrip() + "\n"


def main():
    recepty = nacti_recepty()
    pokusy = nacti_pokusy(recepty)
    data = {"nazvy": {r["id"]: r["nazev"] for r in recepty},
            "recepty": {str(n): serad(recepty, pokusy, n) for n in (1, 2)}, "pokusy": pokusy}
    (SLOZKA / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (SLOZKA / "README.md").write_text(readme(data), encoding="utf-8")
    print(f"Hotovo. Počet pokusů: {len(pokusy)}. README.md a data.json jsou aktuální.")


if __name__ == "__main__":
    main()
