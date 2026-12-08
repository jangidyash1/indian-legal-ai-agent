# Lawyer Verification Checklist

The tools are only as reliable as the law in `data/`. Every entry below is marked *pending lawyer review*. This checklist lets a qualified lawyer verify each one without touching code.

## How to verify

1. Open the official text on India Code: https://www.indiacode.nic.in (search for the Act by name).
2. For each row, read both provisions and confirm that the new provision corresponds to the old one and that the subject line is accurate.
3. Tick the box. If something is wrong, note the correction in the last column.
4. Send the ticked list to the maintainer, or open a GitHub issue, and the entry will be marked `verified` in the data file.

Points to watch: sub-section numbering in the new laws, provisions that were split or merged (one old section may map to several new ones), and any amendments after enactment.

## A. Criminal-law transition mappings (`data/statute_transitions.json`)

| ✓ | Old provision | New provision | Subject | Correction (if any) |
|:-:|:--|:--|:--|:--|
| ☐ | IPC s. 34 | BNS s. 3(5) | Acts done by several persons in furtherance of common intention | |
| ☐ | IPC s. 120B | BNS s. 61(2) | Punishment of criminal conspiracy | |
| ☐ | IPC s. 302 | BNS s. 103(1) | Punishment for murder | |
| ☐ | IPC s. 304A | BNS s. 106(1) | Causing death by negligence | |
| ☐ | IPC s. 304B | BNS s. 80 | Dowry death | |
| ☐ | IPC s. 307 | BNS s. 109 | Attempt to murder | |
| ☐ | IPC s. 354 | BNS s. 74 | Assault or criminal force to woman with intent to outrage her modesty | |
| ☐ | IPC s. 376 | BNS s. 64 | Punishment for rape | |
| ☐ | IPC s. 379 | BNS s. 303(2) | Punishment for theft | |
| ☐ | IPC s. 406 | BNS s. 316(2) | Punishment for criminal breach of trust | |
| ☐ | IPC s. 420 | BNS s. 318(4) | Cheating and dishonestly inducing delivery of property | |
| ☐ | IPC s. 498A | BNS s. 85 | Cruelty by husband or relatives of husband | |
| ☐ | IPC s. 500 | BNS s. 356(2) | Punishment for defamation | |
| ☐ | IPC s. 506 | BNS s. 351(2) | Punishment for criminal intimidation | |
| ☐ | CrPC s. 41A | BNSS s. 35(3) | Notice of appearance before police officer | |
| ☐ | CrPC s. 125 | BNSS s. 144 | Maintenance of wives, children and parents | |
| ☐ | CrPC s. 154 | BNSS s. 173 | Information in cognizable cases (FIR) | |
| ☐ | CrPC s. 156(3) | BNSS s. 175(3) | Magistrate's power to order investigation | |
| ☐ | CrPC s. 161 | BNSS s. 180 | Examination of witnesses by police | |
| ☐ | CrPC s. 164 | BNSS s. 183 | Recording of confessions and statements | |
| ☐ | CrPC s. 167 | BNSS s. 187 | Procedure when investigation cannot be completed in 24 hours (remand) | |
| ☐ | CrPC s. 173 | BNSS s. 193 | Report of police officer on completion of investigation | |
| ☐ | CrPC s. 438 | BNSS s. 482 | Anticipatory bail | |
| ☐ | CrPC s. 439 | BNSS s. 483 | Special powers of High Court or Court of Session regarding bail | |
| ☐ | CrPC s. 482 | BNSS s. 528 | Saving of inherent powers of High Court | |
| ☐ | IEA s. 65B | BSA s. 63 | Admissibility of electronic records | |

## B. Limitation periods (`data/limitation_periods.json`)

Also check the starting point and any extension against current case law.

| ✓ | Proceeding | Period | Source | Runs from | Correction (if any) |
|:-:|:--|:--|:--|:--|:--|
| ☐ | Suit for which no period of limitation is provided elsewhere in the Schedule | 3 years | Limitation Act, 1963, Schedule, Article 113 | When the right to sue accrues | |
| ☐ | Any other application for which no period of limitation is provided elsewhere | 3 years | Limitation Act, 1963, Schedule, Article 137 | When the right to apply accrues | |
| ☐ | Appeal under the Code of Civil Procedure, 1908 to a High Court | 90 days | Limitation Act, 1963, Schedule, Article 116(a) | Date of the decree or order | |
| ☐ | Appeal under the Code of Civil Procedure, 1908 to any other court | 30 days | Limitation Act, 1963, Schedule, Article 116(b) | Date of the decree or order | |
| ☐ | Application to set aside an arbitral award | 3 months | Arbitration and Conciliation Act, 1996, s. 34(3) and proviso | Date on which the party received the arbitral award (or disposal of a s. 33 request) | |
| ☐ | Appeal against a judgment or order of a Commercial Court / Commercial Division | 60 days | Commercial Courts Act, 2015, s. 13(1A) | Date of the judgment or order | |
| ☐ | Demand notice after dishonour of a cheque | 30 days | Negotiable Instruments Act, 1881, s. 138, proviso (b) | Receipt of information from the bank regarding the return of the cheque as unpaid | |
| ☐ | Complaint for dishonour of a cheque | 1 months | Negotiable Instruments Act, 1881, s. 142(1)(b) | Date the cause of action arises under proviso (c) to s. 138 (expiry of 15 days from receipt of the demand notice without payment) | |
| ☐ | Petition for special leave to appeal to the Supreme Court against a High Court judgment | 90 days | Supreme Court Rules, 2013, Order XXII, Rule 2(1) | Date of the judgment or order sought to be appealed | |

## Sign-off

Verified by: ____________________ (name, enrolment no.)   Date: ____________

_Verification confirms that each entry matches the official text as on the date above. It is not legal advice on any particular matter._
