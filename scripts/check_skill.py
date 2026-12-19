#!/usr/bin/env python3
"""Static regression check for the skill text. Run before every release:

    python3 scripts/check_skill.py

Fails if an error that was found and fixed comes back, or if a required
correction goes missing. It checks the text only; the behavioural tests are
the prompts in evals/evals.json, run by hand against the built skill; this
script checks only that evals.json is well formed (ids, length, adversarial
set) and that every workflow action is pinned to a commit SHA.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
# Repo layout: skills/za-labour-law-advisor/SKILL.md. Flat layout (an unpacked
# .skill with scripts/ copied beside it): SKILL.md at ROOT. Only SKILL.md and
# references/ are scanned, never release-notes/, which quotes old defects.
_NESTED = ROOT / "skills" / "za-labour-law-advisor"
SKILL = _NESTED if (_NESTED / "SKILL.md").is_file() else ROOT
if not (SKILL / "SKILL.md").is_file():
    sys.exit(f"check_skill: no SKILL.md at {_NESTED} or {ROOT}")

# (file, regex that must NOT match, why)
FORBIDDEN = [
    ("*", r"reported as held back", "s 1(g) held back is verified from Proc 306/2026, not reported"),
    ("*", r"(?i)\bheld back\b", "say 'not commenced (Proc 306 of 2026)', not 'held back'"),
    ("*", r"Notice 7349", "Item 1 wording is cited from the amended Schedule 4 in GG 55497, read from the gazette"),
    ("*", r"open both and confirm the holding before citing either", "NEHAWU and Ubogu both opened"),
    ("*", r"3 hours a day|three hours' overtime a day", "s 10(1) daily overtime cap removed by Act 11 of 2002; 12-hour day is s 10(1A)"),
    ("references/bcea-nmwa.md", r"run with it, except sick leave", "s 37(5) ambiguity: exception qualifies (b) only"),
    ("*", r"Rule 7\(2\)[^.\n]{0,40}proof of service|proof of service[^.\n]{0,40}Rule 7\(2\)", "Rule 7(2) says when a document is filed; proof of service is Rule 10(2)(a)"),
    ("*", r"Notice 1530 of 2022[^.\n]{0,120}(amended|extended) by Notice 3446", "Notice 3446/2025 amends GN R.4302 of 2024"),
    ("*", r"WITHOUT PREJUDICE OF RIGHTS", "privilege risk: a demand must not be headed without prejudice"),
    ("*", r"designated address for\s+electronic service under CCMA Rule 5A", "Rule 5A is the Commission's SMS/WhatsApp notice channel"),
    ("*", r"rules 1A, 3, 5, 5A", "Rule 5 has not been read from the page images"),
    ("*", r"[Cc]ompound interest[^.\n]{0,80}13A\(7\)|13A\(7\)[^.\n]{0,80}compound", "s 13A(7) interest wording not verified as compound"),
    ("*", r"s 39\(1\)[^.\n]{0,80}\bwithin (30|thirty) days", "COIDA s 39(1) is seven days"),
    ("*", r"one-quarter caps? in BCEA s 34\(2\)\(d\) and NMWA", "s 34(2)(d) cap applied to a recovery"),
    ("*", r"lodged[^.\n]{0,60}within \*{0,2}three years", "lodging period is 12 months (s 43); three years is s 44"),
    ("*", r"s 43 as substituted", "Act 10 of 2022 substituted only the s 43 heading"),
    ("*", r"deducting expenses from wages", "loose description of COIDA s 64"),
    ("*", r"Notice 3941[^.\n]{0,80}(levy|rate|Main Agreement)", "Notice 3941 renews RAECA only and carries no rates"),
    ("*", r"(Rules period, not the Act|come from the CCMA Rules, not the Act|set by the CCMA Rules, not the Act)", "the 90-day arbitration request period is LRA s 136(1)(b)"),
    ("*", r"s 91[^.\n]{0,40}applies to (RMA|a licensee|the licensee)", "s 91(1) names decisions of the Commissioner only"),
    ("*", r"(OCR text of the gazette|read from OCR text|check the page image before quoting)", "CCMA Rules now checked against the page images"),
    ("*", r"no joinder of a party not cited", "CCMA Rule 26 allows joinder at any stage before the arbitration ends"),
    ("*", r"exclude Saturdays, Sundays and public holidays from that count", "CCMA Rule 3 counts calendar days"),
    ("*", r"unless the parties consent or the commissioner allows", "Rule 25(1)(c)(i) needs the commissioner and all other parties to consent"),
    ("*", r"(commentary reports|reported as requiring)[^.\n]{0,80}all available rehabilitation", "the 'all available processes' duty is in neither the Act nor the Regulations"),
    ("*", r"As reported, the 2026 Regulations require", "rehabilitation regulations now read from the gazette"),
    ("*", r"whether a CCMA or council referral is \"process\"", "Pieman's Pantry settled that a referral interrupts prescription"),
    ("*", r"Whether a labour referral interrupts it is a case-law question", "Pieman's Pantry settled it"),
    ("*", r"dismissed for want of jurisdiction", "LRA s 147(2)-(3): transfer or keep, not dismiss"),
    ("*", r"capped at 12 months unless extended", "s 47(5)(a) is 24 months"),
    ("*", r"a COIDA s 32\(1\) breach\.", "PAYE on compensation is a tax issue, not on its face s 32(1)"),
    ("*", r"cannot force an employee onto unpaid leave while a COIDA", "unsourced Sick Pay Fund rule"),
    ("*", r"late or unrelated LRA referral", "no authority that a late referral fails to interrupt prescription"),
    ("*", r"may go to the Labour Court instead \(s 191\(13\)\)", "s 191(13)(b): conciliation first"),
    ("*", r"is answered with s 198A\(4\)", "s 198A(4) needs the avoidance or exercise-of-right purpose"),
    ("*", r"a facilitator on request \(s 189A\(3\)\)", "s 189A(3)(b): majority request within 15 days"),
    ("*", r"(fetch the current regulations before pleading comparability|GN R\.?595[^.\n]{0,60}(current|in force))", "EE Regulations 2025 replaced the 2014 regulations"),
    ("*", r"(?<!not \")Kroukamp", "SAFLII spells it Kroukam"),
    ("*", r"record in writing why internal escalation is futile", "Maleka v Boyce paras 88-93: use the grievance, ask for an independent chair"),
    ("*", r"(as a last resort|had no (other )?choice but to resign\b(?! but))", "Strategic Liquor para 4: no 'no choice' requirement"),
    ("*", r"calculated and likely to destroy", "Murray para 12 reads 'calculated or likely'"),
    ("*", r"without the Labour Court's costs risk", "s 138(10): CCMA may order costs"),
    ("*", r"\bR ?\d{1,3}(?:[ ,]\d{3})+(?:\.\d{2})?\b", "hardcoded monetary figure"),
    ("*", r"D:\\Documents|Verified_Gazettes", "the verified cache ships in the skill; no machine-specific path"),
    ("*", r"personally, jointly and severally liable", "PFA s 13A(8) does not say jointly and severally"),
    ("*", r"overall financial affairs, and anyone who controls it", "PFA s 13A(8)(a): control is not a ground for a company"),
    ("*", r"Serving a CCMA or council referral interrupts", "Pieman's Pantry decides CCMA referrals; a council referral is by analogy"),
    ("*", r"name the directors, members and financial officers", "PFA s 13A(8) covers only directors regularly involved in the overall financial affairs"),
    ("*", r"commentary gives 8 and 13 January", "s 34A withdrawal is GN 6994, GG 53951, read from the gazette"),
    ("*", r"\bat v\d+\.\d+", "leftover release-version stamp in the skill text"),
    ("*", r"ultra vires\. and", "spliced sentence in the COIDA s 43/s 44 tension bullet"),
    ("*", r"read the order (itself )?for the interim position", "Van Wyk [2025] ZACC 20 opened; interim reading-in summarised"),
    ("*", r"Parental leave of ten consecutive days", "Van Wyk order para 5 deletes s 25A in the interim"),
    ("*", r"\(cA\), \(d\), \(e\) or \(eA\)", "UIC Act s 1 remuneration para (b) includes (eD) since Act 44 of 2024"),
    ("*", r"each contribute one per cent", "UIF rate may be varied under UIC Act s 6(1)(b): fetch it"),
    ("*", r"plead it as the worker's contention", "Fourth Schedule 'income' excludes s 10 exempt amounts: plead the chain"),
    ("*", r"3602/3696", "3696 is a total code, not a source code"),
    ("*", r"7-day rule \(s 13A\(1\)\)", "PFA deadline is s 13A(3)(a); s 13A(1) is the duty to pay"),
    ("*", r"PFA s 13A\(1\) from the end of the month", "PFA deadline is s 13A(3)(a)"),
    ("*", r"ss 198.198D \(TES\)", "TES bullet covers ss 198-198A only; ss 198B-198C have their own bullet"),
    ("*", r"from inspector enforcement of s 34A|inspectors enforce this for retirement funds too|enforceable by labour inspectors for retirement funds", "GN 6994: the 2003 notice excluded the application of s 34A, not only inspector enforcement"),
    ("*", r"GN R\.?\s?1827|\(GN R\.1827\)", "GN 6994 names the 2003 notice only by GG 25846; the R.1827 number is unverified"),
]
# (file, regex that MUST match, why)
REQUIRED = [
    ("SKILL.md", r"Compute with `scripts/za_calc\.py`", "deadlines and amounts go through the tested calculator"),
    ("SKILL.md", r"regularly involved in managing the employer's overall financial affairs", "s 13A(8) limited to financially involved directors"),
    ("references/meibc-mibfa.md", r"s 13A\(9\)\(b\)", "s 13A(9)(b): all directors liable if the employer fails to identify"),
    ("SKILL.md", r"references/verified-cache\.md", "step 0 points to the shipped cache"),
    ("SKILL.md", r"Control counts only for a close corporation", "s 13A(8): control limited to CCs and other employers"),
    ("SKILL.md", r"apply it to a bargaining council referral, or another LRA money dispute, by analogy", "Pieman's Pantry scope in the carried rule"),
    ("references/gazette-verification.md", r"names the primary text read", "cache rule 1: Verified rows name their primary source"),
    ("references/watch-list.md", r"`verified-cache.md` — row lapse dates", "cache lapse dates on the watch list"),
    ("references/gazette-verification.md", r"at most one month after `Last Verified`", "one-month re-verify cap"),
    ("SKILL.md", r"never apply it to an s 34\(5\) overpayment recovery", "s 34(2)(d) cap rule"),
    ("SKILL.md", r"GN 6994, GG 53951", "s 34A withdrawal notice"),
    ("SKILL.md", r"applies only to dismissals", "s 187(1)(h) rule"),
    ("SKILL.md", r"Not legal advice", "rule 7.8"),
    ("SKILL.md", r"pin a paragraph only after reading it", "case-law pin rule"),
    ("SKILL.md", r"s 44 as substituted", "s 44 prescription"),
    ("references/coida.md", r"GG 53990", "commencement proclamation"),
    ("references/coida.md", r"GN R\.7205", "2026 regulations"),
    ("references/coida.md", r"recouping from the employee", "s 64 description"),
    ("references/coida.md", r"a temporary employment services who against payment provides a person", "TES is the COIDA employer"),
    ("references/lra-ccma.md", r"\*\*s 198A\(4\)\*\*", "TES termination is a dismissal"),
    ("references/lra-ccma.md", r"\*\*s 198A\(5\)\*\*", "equal treatment of deemed employees"),
    ("references/eea.md", r"s 57\(2\)", "TES and client jointly liable for discrimination"),
    ("SKILL.md", r"TES that pays the worker is the COIDA employer", "COIDA/LRA employer split"),
    ("references/lra-ccma.md", r"within 15 days of the notice", "s 189A(3)(b) window"),
    ("references/lra-ccma.md", r"s 189A\(10\)\(a\)", "strike or Labour Court, not both"),
    ("references/lra-ccma.md", r"s 189A\(8\)\(a\)", "30-day bar without facilitator"),
    ("references/lra-ccma.md", r"s 189A\(13\)\(a\)", "s 189A(13) remedies"),
    ("references/lra-ccma.md", r"s 189A\(19\) was deleted", "deleted subsection warning"),
    ("references/eea.md", r"GN 6125, GG 52515", "EE Regulations 2025"),
    ("references/eea.md", r"\*\*Reg 7\(2\)\*\*", "reg 7(2) proportionality"),
    ("references/eea.md", r"s 48\(2\)", "CCMA damages cap"),
    ("references/lra-ccma.md", r"credible possibility", "Kroukam evidential burden"),
    ("references/lra-ccma.md", r"s 187\(1\)\(d\)", "victimisation for LRA rights"),
    ("references/leaving-employment.md", r"\[2026\] ZACC 7", "Maleka v Boyce"),
    ("references/leaving-employment.md", r"\[2009\] ZACC 17, para 4", "Strategic Liquor"),
    ("references/leaving-employment.md", r"s 141\(1\)", "consent arbitration"),
    ("references/leaving-employment.md", r"issue estoppel", "ULP overlap risk"),
    ("references/leaving-employment.md", r"s 141\(3\)", "consent arbitration lock-in"),
    ("references/leaving-employment.md", r"COIDA s 33", "no relinquishing COIDA benefits"),
    ("references/prescription.md", r"\[2018\] ZACC 7", "Pieman's Pantry holding"),
    ("references/meibc-mibfa.md", r"s 147\(3\)\(a\)", "s 147 transfer"),
    ("references/leaving-employment.md", r"s 48\(1\)\(a\)", "TTD expiry on equal or greater earnings"),
    ("references/leaving-employment.md", r"not for a period exceeding 24 months", "s 47(5)(a) verbatim"),
    ("references/lra-ccma.md", r"s 4\(1B\)", "PDA damages route"),
    ("references/lra-ccma.md", r"s 64\(4\)", "status-quo demand"),
    ("references/coida.md", r"Where to claim compensation the employer received", "withheld-compensation forum"),
    ("references/bcea-nmwa.md", r"Hours cut to recover money", "hours cut as s 34(5) recovery"),
    ("references/sars-paye-uif.md", r"not, on its face, a COIDA s 32\(1\) breach", "PAYE vs s 32"),
    ("references/coida.md", r"reg 10\(1\)\(m\)", "rehabilitation reg on pay cuts and dismissals"),
    ("references/coida.md", r"s 70A", "Chapter VIIA duty-bearers"),
    ("references/coida.md", r"\*\*s 32\(2\)\*\*", "s 32(2) payment to the employer"),
    ("SKILL.md", r"s 136\(1\)\(b\)", "arbitration request period"),
    ("SKILL.md", r"GN 4208, GG 55620", "CCMA Rules 2026"),
    ("references/lra-ccma.md", r"Stellenbosch Farmers' Winery", "credibility test"),
    ("references/lra-ccma.md", r"checked against the gazette page images", "CCMA Rules verified against the scan"),
    ("references/lra-ccma.md", r"Rule 26\(1\)", "joinder rule"),
    ("SKILL.md", r"a \"day\" is a calendar day", "CCMA Rule 3 counting"),
    ("references/lra-ccma.md", r"Rule 25\(1\)\(c\)", "legal representation rule"),
    ("references/coida.md", r"reg 2\(3\)", "regulation 2(3) read in full"),
    ("references/coida.md", r"no express route against a licensee", "licensee objection gap"),
    ("references/case-law.md", r"only after you have read that paragraph", "case-law routine"),
    ("references/bcea-nmwa.md", r"GN 6994, GG 53951", "s 34A withdrawal notice, in sync with SKILL.md"),
    ("references/bcea-nmwa.md", r"\[2025\] ZACC 20", "Van Wyk citation"),
    ("references/bcea-nmwa.md", r"Pay was not read in", "Van Wyk: no interim UIF reading-in"),
    ("references/case-law.md", r"\[2025\] ZACC 20", "Van Wyk opened and pinned"),
    ("references/watch-list.md", r"3 October 2028", "Van Wyk suspension end date"),
    ("references/meibc-mibfa.md", r"Any other sector — no module", "generic route for other councils and sectoral determinations"),
    ("SKILL.md", r"no module for any other council", "Section 4 points to the generic sector route"),
    ("references/sars-paye-uif.md", r"\(eA\) \*\*or \(eD\)\*\*", "UIC Act remuneration exclusion as amended"),
    ("references/sars-paye-uif.md", r"s 6\(1\)\(b\)", "UIF rate variation power"),
    ("references/sars-paye-uif.md", r"after deducting therefrom any amounts exempt", "ITA s 1 income definition chain"),
    ("references/gazette-verification.md", r"UIF contribution rate", "fetch-table row for the UIF rate"),
    ("references/meibc-mibfa.md", r"s 13A\(3\)\(a\)", "PFA payment deadline"),
    ("references/meibc-mibfa.md", r"s 37D\(1\)\(b\)", "exit-benefit deduction rule"),
    ("references/lra-ccma.md", r"s 198B\(5\)", "fixed-term deemed indefinite"),
    ("references/lra-ccma.md", r"s 198B\(10\)\(a\)", "project-contract severance"),
    ("references/lra-ccma.md", r"s 198C\(3\)", "part-time equal treatment"),
    ("references/lra-ccma.md", r"\[2019\] ZACC 7", "Long v SAB precautionary suspension"),
    ("references/case-law.md", r"\[2019\] ZACC 7", "Long v SAB opened and pinned"),
    ("references/lra-ccma.md", r"Rule 5A is the Commission's channel", "Rule 5A scope in the service checklist"),
    ("references/lra-ccma.md", r"Rule 10\(2\)\(a\)", "proof of service for non-platform referrals"),
    ("references/lra-ccma.md", r"Rule 7\(2\) only fixes \*when\*", "Rule 7(2) is about when filing happens"),
    ("references/watch-list.md", r"\[2008\] ZASCA 164", "Highveld citation verified"),
    ("references/pleading-hygiene.md", r"Keep third-party money out of the worker's total", "arrears schedule separates fund/levy debts"),
    ("references/pleading-hygiene.md", r"Gate — run Section 3 first", "resignation blueprint gate"),
    ("references/meibc-mibfa.md", r"GN R\.4302 of 2 February 2024", "NBCPSS amending agreement amends R.4302, not Notice 1530/2022"),
    ("references/meibc-mibfa.md", r"GN R\.7319, GG 54424", "NBCRFLI extension verified"),
    ("references/meibc-mibfa.md", r"GN R\.7083, GG 54075", "SD 9 tables in the NMWA s 6(5) notice"),
    ("references/case-law.md", r"\[2008\] ZASCA 164", "Highveld opened and pinned"),
    ("references/watch-list.md", r"GN 7384, GG 54544, 17 April 2026", "threshold gazette read, no figure carried"),
    ("references/bcea-nmwa.md", r"annual figure only", "threshold gazette states annual figure only"),
    ("references/bcea-nmwa.md", r"s 70 limits only the \*\*compliance order\*\*", "s 70 does not limit s 68 undertakings"),
    ("references/bcea-nmwa.md", r"\(s 74\(2A\)\)", "dismissal arbitrator decides BCEA money; no second bite"),
    ("references/case-law.md", r"\[2017\] ZACC 45", "Ubogu opened, order para 80"),
    ("references/bcea-nmwa.md", r"lapses after one year \(s 10\(5\)\)", "first-three-months overtime agreement lapses"),
    ("references/bcea-nmwa.md", r"\(s 6\(2\)\)", "emergency-work exemption"),
    ("references/bcea-nmwa.md", r"GG 42059", "s 9A read in the gazette"),
    ("references/bcea-nmwa.md", r"qualifies \(b\) only", "s 37(5) sick-leave exception attaches to (b) only"),
    ("references/bcea-nmwa.md", r"s 37\(1\)\(c\)\(i\) only", "s 37(2)(b) reduction excludes farm/domestic"),
    ("references/bcea-nmwa.md", r"s 20\(2\)\(a\)–\(c\)", "hourly annual-leave accrual for part-timers"),
    ("references/bcea-nmwa.md", r"\(s 38\(2\)\)", "employer waiving employee's notice must pay"),
    ("references/bcea-nmwa.md", r"Transactions Act 25 of 2002, s 12", "ECTA s 12 writing by data message"),
    ("references/meibc-mibfa.md", r"\(para 20\)", "Highveld para 20 discretion with care"),
    ("references/eea.md", r"Only \*sexual\* harassment opens \(aA\)\(i\)", "EEA s 10(6)(aA)(i) limited to sexual harassment"),
    ("references/eea.md", r"GG 37871", "Act 47 of 2013 commencement"),
    ("references/lra-ccma.md", r"s 135\(2A\)–\(2B\)", "director's five-day conciliation extension (Act 8 of 2018)"),
    ("references/lra-ccma.md", r"\(s 193\(1\)\(a\)–\(b\)\)", "retrospective reinstatement"),
    ("references/lra-ccma.md", r"\(s 190\(2\)\(a\)–\(c\)\)", "date of dismissal for non-renewal and refusals"),
    ("SKILL.md", r"s 34A applies only from 13 January 2026", "s 34A reaches PFA funds only from GN 6994"),
    ("references/bcea-nmwa.md", r"excluded the application of section 34A", "GN 6994 operative words quoted"),
    ("references/bcea-nmwa.md", r"fell due before 13 January 2026", "no s 34A claim for earlier retirement-fund arrears"),
    ("references/coida.md", r"\*\*s 39\(12\)", "employee may ask for a copy of the employer's accident report"),
    ("references/coida.md", r"\*\*s 22\(3\)\(a\)", "misconduct no bar to compensation since Act 10 s 12"),
    ("references/coida.md", r"GG 55497", "1 April 2026 Schedule 4 source"),
    ("SKILL.md", r"COIDA s 39\(12\)", "s 39(12) in the records rule"),
    ("SKILL.md", r"\*\*Figure Status\*\* is also `Verified`", "step 0: figures need their own Verified status"),
    ("references/gazette-verification.md", r"`Figure Status` is also `Verified`", "cache rule 1: figure status"),
    ("references/verified-cache.md", r"Figure Status", "figures table carries a Figure Status"),
]


def files(pattern):
    if pattern == "*":
        return [SKILL / "SKILL.md"] + sorted((SKILL / "references").glob("*.md"))
    return [SKILL / pattern]


def main() -> int:
    errors = []
    for pattern, rx, why in FORBIDDEN:
        for f in files(pattern):
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if why == "hardcoded monetary figure" and f.name == "verified-cache.md":
                    continue  # the cache's dated figures are the one exception
                if re.search(rx, line):
                    errors.append(f"FORBIDDEN {f.relative_to(ROOT)}:{n}: {why}")
    for pattern, rx, why in REQUIRED:
        for f in files(pattern):
            if not f.is_file() or not re.search(rx, f.read_text(encoding="utf-8")):
                errors.append(f"MISSING  {f.relative_to(ROOT)}: {why}")
    # Every verified-cache row: Re-verify After at most 31 days after Last Verified, and a Status.
    import datetime
    cache = SKILL / "references" / "verified-cache.md"
    if not cache.is_file():
        errors.append("MISSING  references/verified-cache.md")
    else:
        rows = 0
        src_col = None
        fig_col = None
        primary = re.compile(r"(?i)gazette|\bGG \d|consolidation|SAFLII|lawlibrary|judgment|page image|\.pdf")
        for n, line in enumerate(cache.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("| ") and not re.search(r"\| \d{4}-\d{2}-\d{2} \|", line) and "Last Verified" in line:
                heads = [c.strip() for c in line.strip().strip("|").split("|")]
                src_col = next((i for i, h in enumerate(heads) if h.startswith(("Source", "How Obtained"))), None)
                fig_col = next((i for i, h in enumerate(heads) if h == "Figure Status"), None)
                if heads and heads[0] == "Figure" and fig_col is None:
                    errors.append(f"CACHE    verified-cache.md:{n}: the figures table needs a Figure Status column")
                if src_col is None:
                    errors.append(f"CACHE    verified-cache.md:{n}: table needs a Source or How Obtained column")
                continue
            dates = re.findall(r"\| (\d{4}-\d{2}-\d{2}) \| (\d{4}-\d{2}-\d{2}) \| ([^|]+) \|\s*$", line)
            if line.startswith("| ") and not line.startswith("| :") and re.search(r"\| \d{4}-\d{2}-\d{2} \|", line):
                rows += 1
                if not dates:
                    errors.append(f"CACHE    verified-cache.md:{n}: row needs Last Verified | Re-verify After | Status at the end")
                    continue
                lv, rv, st = dates[0]
                d = (datetime.date.fromisoformat(rv) - datetime.date.fromisoformat(lv)).days
                if not 0 <= d <= 31:
                    errors.append(f"CACHE    verified-cache.md:{n}: Re-verify After is {d} days after Last Verified (max 31)")
                if not re.fullmatch(r"Verified|Lead|Partial — Verified: [^|]+ Lead: [^|]+", st.strip()):
                    errors.append(f"CACHE    verified-cache.md:{n}: Status must be exactly Verified, Lead, or 'Partial — Verified: … Lead: …'")
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if fig_col is not None:
                    fs = cells[fig_col] if fig_col < len(cells) else ""
                    if fs not in ("Verified", "Lead"):
                        errors.append(f"CACHE    verified-cache.md:{n}: Figure Status must be exactly Verified or Lead")
                    elif fs == "Verified" and st.strip() != "Verified":
                        errors.append(f"CACHE    verified-cache.md:{n}: a Verified figure needs Status Verified")
                if st.strip().startswith(("Verified", "Partial")) and src_col is not None:
                    src = cells[src_col] if src_col < len(cells) else ""
                    if not primary.search(src):
                        errors.append(f"CACHE    verified-cache.md:{n}: Verified row must name the primary text read in its Source/How Obtained cell")
                    elif re.search(r"(?i)secondary", src) and not re.search(r"(?i)gazette|consolidation|SAFLII|lawlibrary|judgment|page image", re.sub(r"(?i)[^.;]*secondary[^.;]*", "", src)):
                        errors.append(f"CACHE    verified-cache.md:{n}: Verified row rests on secondary sources only")
        if rows == 0:
            errors.append("CACHE    verified-cache.md has no dated rows")
    # The SKILL.md "Last verified" header must name the version in plugin.json.
    import json
    pj = ROOT / ".claude-plugin" / "plugin.json"
    if pj.is_file():
        ver = json.loads(pj.read_text(encoding="utf-8")).get("version", "")
        head = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        m = re.search(r"\*\*Last verified: [^*]*\*\*", head)
        if not m or f"v{ver}" not in m.group(0):
            errors.append(f"HEADER   SKILL.md 'Last verified' line does not name v{ver} from plugin.json")
        wl = (SKILL / "references" / "watch-list.md").read_text(encoding="utf-8")
        m2 = re.search(r"\*\*Last verified: [^*]*\*\*", wl)
        if not m2 or f"v{ver}" not in m2.group(0):
            errors.append(f"HEADER   watch-list.md 'Last verified' line does not name v{ver} from plugin.json")
    # Citations: every neutral citation in the skill must be on case-law.md's
    # "Opened and pinned" or "Named, not yet opened" list, and an unopened case
    # is never pinned to a paragraph.
    cite = re.compile(r"\[(\d{4})\]\s+(ZA[A-Z]+)\s+(\d+)")
    cl = (SKILL / "references" / "case-law.md").read_text(encoding="utf-8")
    if "## Opened and pinned" not in cl or "## Named, not yet opened" not in cl:
        errors.append("CITES    case-law.md needs 'Opened and pinned' and 'Named, not yet opened' sections")
    else:
        opened_txt, _, rest = cl.partition("## Opened and pinned")[2].partition("## Named, not yet opened")
        opened = {m.groups() for m in cite.finditer(opened_txt)}
        unopened = {m.groups() for m in cite.finditer(rest)}
        for f in [SKILL / "SKILL.md"] + sorted((SKILL / "references").glob("*.md")):
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                for m in cite.finditer(line):
                    k = m.groups()
                    if k not in opened and k not in unopened:
                        errors.append(f"CITES    {f.relative_to(ROOT)}:{n}: [{k[0]}] {k[1]} {k[2]} is not on case-law.md's opened or named lists")
                    elif k in unopened and k not in opened and re.search(r"\bparas?\.?\s*\[?\d", line[m.end():m.end() + 120]):
                        errors.append(f"CITES    {f.relative_to(ROOT)}:{n}: [{k[0]}] {k[1]} {k[2]} is unopened but pinned to a paragraph")
    # The calculators must ship with the skill.
    if not (SKILL / "scripts" / "za_calc.py").is_file():
        errors.append("MISSING  scripts/za_calc.py (deadline, TTD and overpayment calculators)")
    # evals/evals.json: well-formed, ids unique and consecutive, every
    # expected_output non-trivial and asking for the not-legal-advice line.
    ev = ROOT / "evals" / "evals.json"
    if ev.is_file():
        try:
            evs = json.loads(ev.read_text(encoding="utf-8")).get("evals", [])
        except ValueError as exc:
            evs = []
            errors.append(f"EVALS    evals.json does not parse: {exc}")
        ids = [e.get("id") for e in evs]
        if ids != list(range(1, len(ids) + 1)):
            errors.append("EVALS    eval ids must run 1..N with no gaps or repeats")
        for e in evs:
            if not str(e.get("prompt", "")).strip() or len(str(e.get("expected_output", ""))) < 80:
                errors.append(f"EVALS    eval {e.get('id')}: needs a prompt and an expected_output of 80+ characters")
            if e.get("adversarial") and "not-legal-advice" not in str(e.get("expected_output", "")):
                errors.append(f"EVALS    eval {e.get('id')}: adversarial eval must require the not-legal-advice line")
        if sum(1 for e in evs if e.get("adversarial")) < 7:
            errors.append("EVALS    evals.json needs at least 7 adversarial evals")
    # Workflows: every third-party action pinned to a full commit SHA.
    wf = ROOT / ".github" / "workflows"
    if wf.is_dir():
        for f in sorted(wf.glob("*.y*ml")):
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                m = re.search(r"uses:\s*([^\s#]+)", line)
                if m and not m.group(1).startswith("./") and not re.search(r"@[0-9a-f]{40}$", m.group(1)):
                    errors.append(f"WORKFLOW {f.relative_to(ROOT)}:{n}: pin {m.group(1)} to a commit SHA")
    for e in errors:
        print(e)
    print("OK" if not errors else f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
