# Groene Punt / Triman: gevonden% en vals% op de bevestigde toetsset, route k4aa (run 25-11).
import json, sys, pathlib
uit = json.load(open(sys.argv[1])); ant = pathlib.Path(sys.argv[2])
for code in ("GREEN_DOT", "TRIMAN"):
    for naam, filt in (("elk voorstel", lambda i: True),
                       ("zonder twijfel", lambda i: "twijfelachtig" not in i["bewijs"]["redenen"])):
        tp = fn = fp = tn = onz = geen_antw = 0
        for key, r in uit.items():
            if r.get("status") != "bevestigd": continue
            w = r.get("keurmerken", {}).get(code)
            f = ant / f"{key}.json"
            if not f.exists(): geen_antw += 1; continue
            d = json.load(open(f))
            if d.get("status") != "done": geen_antw += 1; continue
            gemeld = any(i["soort"] == code and filt(i) for i in d["logoResults"]["items"])
            if w == "aanwezig": tp += gemeld; fn += not gemeld
            elif w == "afwezig": fp += gemeld; tn += not gemeld
            else: onz += 1
        pos = tp + fn; neg = fp + tn
        print(f"{code:10} {naam:15} gevonden {tp}/{pos} = {100*tp/pos if pos else 0:.0f}%  "
              f"vals {fp}/{tp+fp} = {100*fp/(tp+fp) if tp+fp else 0:.0f}% van meldingen  "
              f"(onterecht op {fp}/{neg} etiketten zonder)  onzeker {onz}  geen antwoord {geen_antw}")
