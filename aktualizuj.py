#!/usr/bin/env python3
"""Zkontroluje pokusy.csv a vygeneruje z něj README.md a data.json."""
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

SLOZKA = Path(__file__).resolve().parent
MIN_HODNOCENI = 3  # tolik ohodnocených pokusů je potřeba, než recepty nahradí výchozí
VYCHOZI = {
    1: {"kava_g": "15", "voda_g": "240", "mleti": "16", "teplota_c": "90", "otevreno": "2:00"},
    2: {"kava_g": "30", "voda_g": "480", "mleti": "17", "teplota_c": "90", "otevreno": "2:00"},
}
PARAMETRY = list(VYCHOZI[1])
TEXTY = ["chut", "libilo", "nelibilo", "zmena"]
SLOUPCE = (["datum", "kava", "porce"] + PARAMETRY + ["celkem", "hodnoceni"]
           + TEXTY + [t + "_en" for t in TEXTY])
CISLO = r"\d+(\.\d+)?"
FORMATY = {
    "porce": r"[12]", "kava_g": CISLO, "voda_g": CISLO, "mleti": CISLO,
    "teplota_c": "~?" + CISLO, "otevreno": r"\d+:[0-5]\d", "celkem": r"\d+:[0-5]\d",
    "hodnoceni": r"([1-9](\.5)?|10)",
}


def nacti():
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
            for t in TEXTY:
                if bool(r[t]) != bool(r[t + "_en"]):
                    chyby.append(f"{kde}: {t} a {t}_en musí být vyplněné obě, nebo žádné")
            pokusy.append(r)
    if chyby:
        sys.exit("Nic se nezměnilo, oprav pokusy.csv:\n- " + "\n- ".join(chyby))
    # Nejnovější nahoře, ve stejný den rozhoduje pozdější řádek.
    return [r for _, r in sorted(enumerate(pokusy), key=lambda x: (x[1]["datum"], x[0]), reverse=True)]


def recepty(pokusy, porce):
    """Až dva nejlépe hodnocené recepty, nebo výchozí, když je málo dat."""
    hodnocene = [p for p in pokusy if p["porce"] == str(porce) and p["hodnoceni"]
                 and all(p[k] for k in PARAMETRY)]
    if len(hodnocene) < MIN_HODNOCENI:
        return [{**VYCHOZI[porce], "overeno": False, "hodnocenych": len(hodnocene)}]
    skupiny = {}
    for p in hodnocene:
        klic = tuple(p[k].lstrip("~") for k in PARAMETRY)
        skupiny.setdefault(klic, []).append(p)
    vysledek = []
    for klic, s in skupiny.items():
        vysledek.append({
            **dict(zip(PARAMETRY, klic)), "overeno": True, "pokusu": len(s),
            "prumer": round(sum(float(p["hodnoceni"]) for p in s) / len(s), 1),
            "kavy": sorted({p["kava"] for p in s}),
        })
    return sorted(vysledek, key=lambda v: (-v["prumer"], -v["pokusu"]))[:2]


def cz_datum(d):
    r, m, den = d.split("-")
    return f"{int(den)}. {int(m)}. {r}"


def cz(x):
    return str(x).replace(".", ",").replace("|", "/")


def readme(data):
    r = ["# Kávový deník", "",
         "Hario Switch, mlýnek Timemore C5 Pro. Souhrn se generuje z [pokusy.csv](pokusy.csv).", ""]
    for porce, nadpis in ((1, "1 porce"), (2, "2 porce")):
        r += [f"## {nadpis}", ""]
        for i, x in enumerate(data["recepty"][str(porce)], 1):
            if x["overeno"]:
                n = x["pokusu"]
                r.append(f"**{i}. místo: {cz(x['prumer'])}/10** ({n} {'pokus' if n == 1 else 'pokusy' if n < 5 else 'pokusů'}, "
                         f"{', '.join(x['kavy'])})")
            else:
                r.append(f"**Výchozí recept, neověřený** (ohodnocené pokusy: {x['hodnocenych']} z {MIN_HODNOCENI})")
            r += ["", f"- káva **{cz(x['kava_g'])} g**, voda **{cz(x['voda_g'])} g**",
                  f"- mletí **{cz(x['mleti'])}**, voda **{cz(x['teplota_c'])} °C**",
                  f"- otevřít ve **{x['otevreno']}**", ""]
    posledni = data["pokusy"][:5]
    for nadpis, pole in (("Co se povedlo", "libilo"), ("Co se nepovedlo", "nelibilo")):
        r += [f"## {nadpis}", ""]
        radky = [f"- {p[pole]} ({p['kava']}, {cz_datum(p['datum'])})" for p in posledni if p[pole]]
        r += (radky or ["Zatím nic."]) + [""]
    r += ["## Poslední pokusy", ""]
    for p in posledni:
        hodn = f"{cz(p['hodnoceni'])}/10" if p["hodnoceni"] else "bez hodnocení"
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
    pokusy = nacti()
    data = {"min_hodnoceni": MIN_HODNOCENI,
            "recepty": {str(n): recepty(pokusy, n) for n in VYCHOZI}, "pokusy": pokusy}
    (SLOZKA / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (SLOZKA / "README.md").write_text(readme(data), encoding="utf-8")
    print(f"Hotovo. Počet pokusů: {len(pokusy)}. README.md a data.json jsou aktuální.")


if __name__ == "__main__":
    main()
