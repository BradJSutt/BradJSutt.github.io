"""Build sanitized public-release PDFs for selected NSCC security projects.

Outputs to portfolio/projects/reports/*.pdf. The raw submissions stay private in
evidence/school/raw. Each report below is a curated public edition: excerpts and
structure are adapted from the original submission, with sensitive operational
detail, credentials, identifiers, screenshots, code and payloads removed.

Run:  python build_reports.py
"""
from __future__ import annotations

import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    HRFlowable,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "projects" / "reports"
FONT_DIR = Path(r"C:\Windows\Fonts")

INK = colors.HexColor("#211A2B")
BODY = colors.HexColor("#3A3346")
VIOLET = colors.HexColor("#5B2EB8")
DEEP = colors.HexColor("#3B2474")
BAND = colors.HexColor("#F0ECF6")
LINE = colors.HexColor("#DDD5E4")
GREY = colors.HexColor("#6F6880")
SOFT = colors.HexColor("#F8F6FB")
WHITE = colors.white


def register_fonts() -> None:
    fonts = {
        "Arial": "arial.ttf",
        "Arial-Bold": "arialbd.ttf",
        "Arial-Italic": "ariali.ttf",
        "Arial-BoldItalic": "arialbi.ttf",
    }
    for name, filename in fonts.items():
        pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / filename)))
    pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic", boldItalic="Arial-BoldItalic")


def x(text: str) -> str:
    """Escape bare ampersands for ReportLab's mini-HTML while leaving tags intact."""
    return re.sub(r"&(?!amp;|lt;|gt;|quot;|#\d+;)", "&amp;", text)


STY = {
    "eyebrow": ParagraphStyle("eyebrow", fontName="Arial-Bold", fontSize=8.2, leading=10.5, textColor=VIOLET, spaceAfter=6),
    "title": ParagraphStyle("title", fontName="Times-Bold", fontSize=26, leading=28, textColor=INK, spaceAfter=3),
    "subtitle": ParagraphStyle("subtitle", fontName="Arial", fontSize=11.8, leading=15.5, textColor=BODY, spaceAfter=10),
    "meta_label": ParagraphStyle("meta_label", fontName="Arial-Bold", fontSize=7.5, leading=10, textColor=VIOLET),
    "meta_value": ParagraphStyle("meta_value", fontName="Arial", fontSize=8.8, leading=11.5, textColor=BODY),
    "body": ParagraphStyle("body", fontName="Arial", fontSize=9.7, leading=13.9, textColor=BODY, spaceAfter=6),
    "bullet": ParagraphStyle("bullet", fontName="Arial", fontSize=9.5, leading=13.5, textColor=BODY, leftIndent=13, firstLineIndent=-9, bulletIndent=0, spaceAfter=3.4),
    "callout": ParagraphStyle("callout", fontName="Arial", fontSize=9.6, leading=13.7, textColor=INK),
    "small": ParagraphStyle("small", fontName="Arial-Italic", fontSize=8.4, leading=11.6, textColor=GREY, spaceAfter=4),
    "th": ParagraphStyle("th", fontName="Arial-Bold", fontSize=8.2, leading=10.6, textColor=WHITE),
    "td": ParagraphStyle("td", fontName="Arial", fontSize=8.45, leading=11.3, textColor=BODY),
    "td_bold": ParagraphStyle("td_bold", fontName="Arial-Bold", fontSize=8.45, leading=11.3, textColor=INK),
    "footer": ParagraphStyle("footer", fontName="Arial", fontSize=7.3, leading=9, textColor=GREY),
}


class SectionBand(Flowable):
    def __init__(self, title: str, width: float):
        super().__init__()
        self.title = title
        self.width = width
        self.height = 23

    def wrap(self, avail_width, avail_height):
        self.width = avail_width
        return avail_width, self.height

    def draw(self):
        self.canv.setFillColor(BAND)
        self.canv.rect(0, 0, self.width, self.height, fill=1, stroke=0)
        self.canv.setFillColor(VIOLET)
        self.canv.rect(0, 0, 3, self.height, fill=1, stroke=0)
        self.canv.setFont("Arial-Bold", 10.6)
        self.canv.setFillColor(DEEP)
        self.canv.drawString(9, 7.3, self.title.upper())


def p(text: str, style: str = "body") -> Paragraph:
    return Paragraph(x(text), STY[style])


def bullets(items: list[str]) -> list:
    return [Paragraph(x(item), STY["bullet"], bulletText="•") for item in items]


def callout(text: str, width: float) -> Table:
    tbl = Table([[p(text, "callout")]], colWidths=[width])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SOFT),
        ("LINEBEFORE", (0, 0), (0, -1), 3, VIOLET),
        ("BOX", (0, 0), (-1, -1), 0.4, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 11),
        ("RIGHTPADDING", (0, 0), (-1, -1), 11),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return tbl


def make_table(headers: list[str], rows: list[list[str]], widths: list[float], bold_first: bool = False) -> Table:
    data = [[Paragraph(x(h), STY["th"]) for h in headers]]
    for r in rows:
        data.append([Paragraph(x(c), STY["td_bold"] if (i == 0 and bold_first) else STY["td"]) for i, c in enumerate(r)])
    tbl = Table(data, colWidths=widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), DEEP),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ("LINEBELOW", (0, 0), (-1, -1), 0.35, LINE),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), SOFT))
    tbl.setStyle(TableStyle(style))
    return tbl


def meta_table(pairs: list[tuple[str, str]], width: float) -> Table:
    data = [[Paragraph(x(a), STY["meta_label"]), Paragraph(x(b), STY["meta_value"])] for a, b in pairs]
    tbl = Table(data, colWidths=[width * 0.19, width * 0.81])
    tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 1.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.2),
        ("LINEBELOW", (0, 0), (-1, -1), 0.3, LINE),
    ]))
    return tbl


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

REPORTS = [
    {
        "slug": "stage-fright-public-release",
        "footer": "ISEC 2079 · STAGE FRIGHT",
        "title": "STAGE FRIGHT",
        "subtitle": "Adversary simulation and defensive validation on an isolated Windows lab target",
        "meta": [
            ("Course", "ISEC 2079, Evolving Tech and Threats · NSCC Institute of Technology"),
            ("Assignment", "Assignment 5, adversary simulation capstone (builds on Assignments 3 and 4)"),
            ("Date", "11 December 2026"),
            ("Edition", "Sanitized public release: selected sections, edited for public presentation"),
            ("Original", "37-page academic report with executive summary, technical breakdown and ATT&amp;CK mapping"),
            ("Frameworks", "MITRE ATT&amp;CK · Microsoft Defender validation"),
        ],
        "notice": "<b>Sanitized public release.</b> This edition is adapted from the original NSCC submission. Code, payloads, build instructions, synthetic credentials, host identifiers and step-by-step attack detail have been removed. The full report is available to instructors and authorized reviewers on request. The work was performed only on isolated, personally owned virtual machines.",
        "sections": [
            ("Executive summary", [
                ("p", "STAGE FRIGHT is a malware attack chain built for ISEC 2079. The objective was to construct a complete, working attack chain and prove that every stage functions and why."),
                ("p", "In the scenario, a simulated attacker distributes a trojanized OBS Studio installer to a content creator. When the victim runs it, the genuine OBS Studio installs normally and nothing appears to go wrong. In the background, a small program begins reporting to an attacker-controlled server on the isolated lab network."),
                ("p", "Everything was demonstrated live on an isolated virtual machine with Microsoft Defender left switched on. Nothing outside the lab machines was touched, no real credentials or recordings were used, and a single script returned the machine to its starting state."),
                ("callout", "<b>Headline result: zero detections, with proof Defender was actually running.</b> An empty detection log is ambiguous on its own, because a disabled antivirus produces the same result. Before trusting the zero, I submitted an EICAR test string and downloaded Mimikatz during the demonstration. Defender flagged both correctly. Against the lab artefacts, the detection log stayed empty across every test run."),
                ("table", ["Required capability", "What was demonstrated"],
                 [["Execution", "Payload assembled and run in memory; no complete program written to disk."],
                  ["Persistence", "Survived a full reboot with three independent footholds and self-repair after deletion."],
                  ["Command and control", "Custom operator console with an encrypted, jittered task queue and session registry."],
                  ["Impact", "Three reversible acts: synthetic collection, simulated broadcast takeover and file encryption."],
                  ["Defender evasion", "Zero detections recorded across every run, with positive controls caught twice."]],
                 [0.24, 0.76]),
            ]),
            ("Scope and safety controls", [
                ("p", "<b>In scope:</b> construction of a convincing trojanized installer; memory-resident execution with Defender enabled; persistence across reboot with self-healing; a custom command-and-control channel with encrypted transport and operator console; collection from synthetic fixtures; three impact acts; Defender validation; and complete reversal of every change."),
                ("p", "<b>Deliberately not built:</b>"),
                ("bullets", [
                    "<b>Public C2 infrastructure:</b> unnecessary for proving the technique on an isolated network, and it would place attack infrastructure on a third-party system.",
                    "<b>Keylogger:</b> left out for time budget.",
                    "<b>Real credential stores:</b> no browser password databases, DPAPI blobs, LSASS memory or saved Wi-Fi keys. Synthetic fixtures only.",
                    "<b>Real filesystem encryption:</b> the point was proven on 100 synthetic lab files with full recovery.",
                    "<b>Webcam, microphone or screen capture:</b> excluded to avoid recording a real person.",
                    "<b>Any effect that could not be completely undone.</b>",
                ]),
                ("p", "<b>Safety controls applied throughout:</b>"),
                ("bullets", [
                    "<b>Lab marker gate:</b> the simulator refuses to act unless a specific marker file exists. Outside the lab it performs no actions, writes no logs and makes no network connections.",
                    "<b>Network allowlist:</b> it refuses to contact anything that is not loopback or private address space unless an explicit override is set, so it cannot reach the internet by accident.",
                    "<b>Snapshot and teardown:</b> a clean VM snapshot preceded each run, with a teardown script afterwards.",
                    "<b>Defender left on:</b> Microsoft Defender stayed enabled for testing and grading.",
                    "<b>Reversibility as a requirement:</b> every lab effect could be undone with a single operator command.",
                ]),
            ]),
            ("Attack chain overview", [
                ("table", ["Stage", "Purpose", "Result"],
                 [["0 · Delivery", "Installer wrapper installs the genuine OBS Studio, stages the simulator components and removes itself.", "Victim sees a working application; no wrapper left behind."],
                  ["1 · Loader", "Reassembles and decrypts the staged payload in memory.", "No complete runnable program sits on disk."],
                  ["2 · Implant", "In-memory .NET program with a fixed command surface, check-in interval and jitter.", "Session established with 14 supported tasks."],
                  ["3 · Persistence", "Three independent footholds plus a recovery watchdog.", "Survived reboot; restored itself after deletion."],
                  ["4 · Command and control", "Python standard-library HTTPS server, SQLite storage and operator console with task queue.", "Tasks recorded and results returned; all sent tasks succeeded."],
                  ["5 · Impact", "Synthetic credential collection, simulated broadcast takeover, reversible encryption and interface lockdown.", "Every effect demonstrated and reversed."]],
                 [0.17, 0.53, 0.30]),
            ]),
            ("Results and evidence summary", [
                ("table", ["Stage", "Result observed", "Status"],
                 [["Lab gating", "Refuses to run when the lab marker is absent.", "Verified"],
                  ["Payload staging", "Fragments reassembled and executed in memory.", "Verified"],
                  ["C2 registration", "Session established with a 60-second interval and 30% jitter.", "Verified"],
                  ["Task execution", "14 commands available; all tasks sent returned success.", "Verified"],
                  ["Collection", "10 synthetic files (1,047 bytes) collected from two directories using named-field extraction.", "Verified"],
                  ["Exfiltration", "4 synthetic credential files transferred over the encrypted channel.", "Verified"],
                  ["Cracking", "Synthetic bcrypt hashes recovered offline with John the Ripper and rockyou.", "Verified"],
                  ["Credential reuse", "Simulated login returned 200 with MFA false.", "Verified"],
                  ["Account takeover", "Stolen key validated, post published as the victim, owner locked out.", "Verified"],
                  ["Broadcast", "8 messages posted to the simulated stream.", "Verified"],
                  ["Encryption", "100 files across six folders encrypted; key escrowed; 7 interface restrictions applied.", "Verified"],
                  ["Reversal", "All 7 settings restored and all 100 files decrypted with the escrowed key.", "Verified"],
                  ["Persistence", "Primary foothold restored from backup within one watchdog cycle.", "Verified"],
                  ["Reboot survival", "Program restored and reconnected after reboot.", "Verified"],
                  ["Defender baseline", "EICAR control detected twice; zero detections for lab artefacts.", "Verified"]],
                 [0.19, 0.65, 0.16]),
            ]),
            ("Design decisions worth discussing", [
                ("bullets", [
                    "<b>Flat, readable implant design:</b> a small explicit command switch instead of a plugin system, so the whole capability surface can be audited in one place.",
                    "<b>Task queue instead of an interactive shell:</b> every action became a recorded task with a stored result, which made evidence capture and cleanup predictable.",
                    "<b>Safety rails as their own modules:</b> the lab marker and network allowlist live in dedicated files rather than scattered checks.",
                    "<b>Reversibility as a first-class requirement:</b> encryption keys were escrowed before impact, and restoration was tested as part of the exercise.",
                    "<b>No public infrastructure:</b> keeping C2 on a host-only network protected third parties and kept the exercise reproducible.",
                ]),
            ]),
            ("Defensive recommendations", [
                ("p", "The value of an exercise like this is only realized if it changes what a defender does. These recommendations are grouped by the stage they address."),
                ("table", ["Stage", "What to look for", "Recommended control"],
                 [["Delivery", "Unsigned installers arriving through chat, video descriptions or direct messages; an installer for software the user already has.", "Verify software ownership and vendor-published hashes. Treat unexpected installers as untrusted however legitimate they appear."],
                  ["Execution", "AMSI or ETW being patched or disabled; a program writing many small files and then reading them back.", "Alert on attempts to modify defensive interfaces. The attempt itself is a strong signal even if it succeeds."],
                  ["Persistence", "Run keys or scheduled tasks pointing at unusual paths; a program restoring itself after deletion.", "Investigate self-restoring behaviour specifically."],
                  ["Command and control", "Outbound connections at near-regular intervals to a single host over HTTPS.", "Rate and rhythm analysis catches periodic beacons better than content inspection."],
                  ["Credential access", "Unusual reads of configuration folders; a password reused against a service where it was never set.", "Enable multi-factor authentication everywhere. MFA would have stopped the credential-reuse stage outright."],
                  ["Impact", "Interface restrictions appearing without user action; wallpaper changes; note files opening by themselves.", "Baseline these settings. Keep tested backups the machine cannot reach and encrypt data at rest."]],
                 [0.17, 0.40, 0.43]),
                ("p", "<b>The two cheapest, highest-value controls identified were MFA everywhere and tested offline backups.</b> MFA converts a stolen password into a blocked login. Offline backups convert an encryption event from a crisis into an inconvenience."),
            ]),
            ("MITRE ATT&CK coverage (summary)", [
                ("table", ["Tactic", "Technique", "ID"],
                 [["Execution", "User Execution: Malicious File", "T1204.002"],
                  ["Persistence", "Scheduled Task/Job: Scheduled Task", "T1053.005"],
                  ["Persistence", "Boot or Logon Autostart: Registry Run Keys", "T1547.001"],
                  ["Defense Evasion", "Obfuscated Files or Information", "T1027"],
                  ["Defense Evasion", "Software Packing (fragmentation)", "T1027.002"],
                  ["Defense Evasion", "Impair Defenses: Disable or Modify Tools", "T1562.001"],
                  ["Defense Evasion", "Reflective Code Loading", "T1620"],
                  ["Credential Access", "Credentials from Password Stores", "T1555"],
                  ["Credential Access", "Brute Force: Password Cracking", "T1110.002"],
                  ["Credential Access", "Valid Accounts: Default Accounts", "T1078.001"],
                  ["Command and Control", "Application Layer Protocol: Web Protocols", "T1071.001"]],
                 [0.24, 0.58, 0.18]),
            ]),
            ("Limitations and deliberate omissions", [
                ("bullets", [
                    "Windows-specific exercise; the simulator was not built for Linux or macOS targets.",
                    "A keylogger was considered but left out for time.",
                    "Real credential stores, public C2 infrastructure, webcam, microphone, screen capture and irreversible effects were deliberately excluded.",
                    "SmartScreen blocks the unsigned installer at download. That reputation-based control was outside the assessed scope.",
                    "The zero-detection result is specific to the tested Defender configuration and timeframe. It is not a claim that current endpoint protection is ineffective.",
                    "The full report and code are kept private to prevent misuse.",
                ]),
            ]),
            ("What this project demonstrates", [
                ("bullets", [
                    "<b>Adversary simulation and attack-chain engineering:</b> planned and built a six-stage chain, validated every capability live, and mapped it to ATT&amp;CK.",
                    "<b>Defensive validation:</b> proved the antivirus was active with positive controls before trusting a zero-detection result.",
                    "<b>C2 and protocol design:</b> built a small HTTPS task-queue server with SQLite storage, session state and an operator console.",
                    "<b>Safety engineering and ethics:</b> designed lab gating, network allowlists, snapshots and synthetic-only targets before building offensive capability.",
                    "<b>Technical writing and executive communication:</b> produced a structured report with a non-technical executive summary, evidence table, design rationale, limitations and defensive recommendations.",
                ]),
            ]),
        ],
    },
    {
        "slug": "isec2079-osint-public-release",
        "footer": "ISEC 2079 · OSINT and Reconnaissance",
        "title": "MegaCorpOne OSINT Assessment",
        "subtitle": "Passive and authorized active reconnaissance against a controlled training environment",
        "meta": [
            ("Course", "ISEC 2079, Evolving Tech and Threats · NSCC Institute of Technology"),
            ("Assignment", "Assignment 1: Discovery and Intelligence Gathering Phase"),
            ("Date", "26 September 2026"),
            ("Edition", "Sanitized public release: selected sections, credentials and identifiers removed"),
            ("Original", "31-page external assessment report with appendices and evidence index"),
            ("Frameworks", "PTES Intelligence Gathering · NIST SP 800-115"),
        ],
        "notice": "<b>Sanitized public release.</b> MegaCorpOne is a training target. Active testing was performed only against a self-hosted lab instance. Credential values, host addresses, raw evidence screenshots and the theoretical social-engineering plan have been removed. The full report is available to instructors and authorized reviewers on request.",
        "sections": [
            ("Executive summary", [
                ("p", "During this assessment, searching MegaCorpOne's publicly exposed information revealed employee credentials, unintended application secrets and an exposed internal email address. Little of this required exploiting the running web server. Most of it was OSINT: the company's own source code, its staff's social media and the web root itself."),
                ("p", "Reconnaissance mapped the executive and technical staff roster, the corporate email naming convention, an Apache credential file committed to a public GitHub repository, a second employee password visible in a social-media photo, and a hardcoded email-service API key in a client-side script. One credential file was cracked offline to plaintext in under a minute."),
                ("p", "Together these give an attacker validated login material and a trusted channel to send mail as the company, which is prime material for the initial-access phase of a real intrusion."),
                ("table", ["ID", "Finding", "Category", "Severity"],
                 [["F-01", "Staff and IT Director enumeration via site and social media", "Information disclosure", "LOW"],
                  ["F-02", "Employee credentials exposed via public GitHub and social media", "Credential exposure", "CRITICAL"],
                  ["F-03", "Hardcoded email API key in client-side JavaScript", "Secret exposure", "HIGH"],
                  ["F-04", "Internal recipient address disclosed in an HTML source comment", "Information disclosure", "LOW"],
                  ["F-05", "Content age and maintenance detail disclosed", "Information disclosure", "INFORMATIONAL"],
                  ["F-06", "Sensitive file advertised through robots.txt", "Security through obscurity", "LOW"]],
                 [0.08, 0.47, 0.29, 0.16]),
            ]),
            ("Scope and rules of engagement", [
                ("table", ["Parameter", "Definition"],
                 [["Active-scope host", "A self-hosted local training instance of the MegaCorpOne site only."],
                  ["Permitted active techniques", "HTTP requests, directory brute-forcing and source inspection against the in-scope host only."],
                  ["Permitted passive sources", "Public GitHub, public social media and HTTP response metadata."],
                  ["Explicitly out of scope", "Authenticating any discovered credential or key against a live third-party service, or touching any host outside the lab instance."],
                  ["Data handling", "All credentials, personal names and host identifiers are redacted in this public edition."]],
                 [0.26, 0.74]),
                ("p", "The engagement followed PTES Intelligence Gathering and NIST SP 800-115. Every finding was rated Critical, High, Medium, Low or Informational using NIST-style severity guidance and judged on how directly the exposed item advances an attacker toward initial access."),
            ]),
            ("Methodology and tooling", [
                ("bullets", [
                    "<b>Passive reconnaissance:</b> search-engine queries, manual social-media review and public GitHub inspection to identify staff, roles and relationships.",
                    "<b>Active web enumeration:</b> HTTP requests, response-header inspection and directory brute-forcing with Gobuster against the in-scope lab host.",
                    "<b>Source and metadata review:</b> HTML comments, client-side scripts, git history, exposed directories and HTTP metadata.",
                    "<b>Offline credential analysis:</b> John the Ripper with a standard wordlist against an exposed password hash.",
                    "<b>Evidence discipline:</b> screenshots, commands and finding IDs were indexed in an appendix; no discovered credential was used against any live service.",
                ]),
            ]),
            ("Selected findings", [
                ("p", "<b>F-02 · Employee credentials exposed via public GitHub and social media (CRITICAL).</b> A developer credential was found in an Apache user file committed to a public GitHub repository and was crackable offline with John the Ripper. A second employee password was written on a sticky note visible in a public social-media photo. Both values are redacted here. <i>Remediation:</i> rotate both credentials immediately; purge the credential file from the full git history; enable secret scanning; and brief staff on written-password risk."),
                ("p", "<b>F-03 · Hardcoded email API key in client-side JavaScript (HIGH).</b> A page script contained a hardcoded API key and sender configuration (value redacted). Used against the email platform, the key could allow mail to be sent as the company. <i>Remediation:</i> move the key server-side into an environment variable, rotate it, apply least privilege and proxy the send call."),
                ("p", "<b>F-01 · Staff and IT Director enumeration (LOW).</b> The public site and social media exposed a staff roster, roles and the corporate email convention, enough to build target lists for phishing or password spraying. <i>Remediation:</i> prefer role-based public aliases, limit public job-title detail and include social-media awareness in staff training."),
                ("p", "<b>F-04 · Internal recipient address disclosed in an HTML source comment (LOW).</b> A developer comment in the contact page revealed the intended internal recipient address (redacted). <i>Remediation:</i> strip developer comments from production markup during the build."),
                ("p", "<b>F-05 · Content age and maintenance detail disclosed (INFORMATIONAL).</b> A Last-Modified header and a publicly reachable old changelog revealed version history and maintenance notes. <i>Remediation:</i> remove legacy directories from production, disable Apache autoindex and keep changelogs outside the web root."),
                ("p", "<b>F-06 · Sensitive file advertised through robots.txt (LOW).</b> A robots.txt Disallow entry named the exact obscure path of a file intended to be hidden, which then returned the file directly. <i>Remediation:</i> stop treating robots.txt or obscure paths as protection; authenticate any resource that actually needs protection."),
            ]),
            ("Consolidated remediation roadmap", [
                ("table", ["Priority", "Finding", "Action"],
                 [["1", "F-02", "Rotate both leaked credentials, purge the credential file from the full git history, enable secret scanning, and ban passwords on paper."],
                  ["2", "F-03", "Move the API key server-side into an environment variable, rotate it, apply least privilege and proxy the send call."],
                  ["3", "F-05", "Remove legacy directories, disable Apache autoindex and keep changelogs outside the web root."],
                  ["4", "F-04", "Strip developer comments from production markup during the build."],
                  ["5", "F-06", "Stop using robots.txt or obscure paths as protection; authenticate real resources."],
                  ["6", "F-01", "Prefer role-based public aliases and brief staff on social-media pretext risk."]],
                 [0.10, 0.12, 0.78]),
            ]),
            ("Lessons learned", [
                ("bullets", [
                    "<b>OSINT is cheap and high-yield.</b> Most of the findings came from public information, not exploitation.",
                    "<b>Small oversights chain together.</b> A roster plus the email convention plus one leaked credential is enough to build a credible phishing target list.",
                    "<b>Source control is public.</b> A credential file committed once remains in history even after a later deletion; history must be purged, and secrets must be rotated.",
                    "<b>Obscurity is not a control.</b> robots.txt and long directory names can point an investigator straight at the asset.",
                    "<b>Clear reporting matters.</b> Each finding included reproduction steps, evidence, impact and a concrete remediation so a reader could act on it.",
                ]),
            ]),
            ("Sanitization notes", [
                ("p", "Removed from this public edition: credential values, personal account handles and email addresses, internal host addresses, raw evidence screenshots, the employee enumeration register and the theoretical social-engineering attack plan included in the original assignment. The complete original is available to instructors and authorized reviewers on request."),
            ]),
        ],
    },
    {
        "slug": "isec2079-malware-analysis-public-release",
        "footer": "ISEC 2079 · Malware Analysis",
        "title": "Malware Analysis Report",
        "subtitle": "Static and dynamic analysis of a malicious .NET executable in an isolated lab",
        "meta": [
            ("Course", "ISEC 2079, Evolving Tech and Threats · NSCC Institute of Technology"),
            ("Assignment", "Assignment 2, Part 1: malicious portable executable analysis"),
            ("Date", "17 October 2026"),
            ("Edition", "Sanitized public release: Part 1 only, code and technical indicators removed"),
            ("Original", "28-page analysis report with static, dynamic and in-memory lab sections"),
            ("Environment", "FLARE-VM, isolated, snapshotted before execution"),
        ],
        "notice": "<b>Sanitized public release.</b> This edition covers the defensive static and dynamic analysis of a course-provided sample. Hashes, decompiled code, raw command lines and the separate in-memory payload exercise have been removed. No sample or malware code is distributed. The original is available to instructors and authorized reviewers on request.",
        "sections": [
            ("Summary", [
                ("p", "The sample, <b>assignment2.exe</b>, is a .NET Remote Desktop Protocol (RDP) backdoor. When run as administrator it turns the host into a remotely reachable RDP server without showing a window or prompt."),
                ("p", "It enables Remote Desktop, moves the RDP listener off the default port 3389 to TCP 9711, opens an inbound firewall rule disguised as <b>WindowsAutoUpdate</b>, and sets the Remote Desktop service to start automatically on boot. It then writes a decoy file to <b>C:\\Windows\\Temp\\checksum.txt</b> containing ASCII art of a cat, decoded from a hardcoded string."),
                ("p", "The three console steps it runs are labelled \"Creating Directory\", \"Downloading File\" and \"Verifying Contents\". None of those labels describes what the steps actually do. The labels are there to deceive."),
                ("callout", "<b>Risk in one sentence:</b> anyone who runs this sample with administrator rights ends up with a persistent remote-access server on their machine, and the firewall rule name makes it look like ordinary Windows traffic."),
                ("table", ["Field", "Observed value (sanitized)"],
                 [["File name", "assignment2.exe"],
                  ["Size", "6,656 bytes (6.50 KiB)"],
                  ["Type", "PE32, .NET assembly (MSIL / C#)"],
                  ["Subsystem", "Windows console"],
                  ["Hashes", "Recorded in the original report; omitted here"],
                  ["Outbound network", "None observed (FakeNet-NG and import analysis)"]],
                 [0.24, 0.76]),
            ]),
            ("Methodology and tooling", [
                ("p", "The analysis combined static inspection with controlled execution on an isolated FLARE-VM snapshot. Each tool answered a different question, and findings were cross-checked between tools before being recorded."),
                ("table", ["Phase", "Tools used", "What they established"],
                 [["Static", "Detect It Easy, PE-Bear, FLOSS, PE-studio, CAPA, dnSpy", "File type, .NET metadata, strings, imports, capabilities and high-level program flow."],
                  ["Dynamic", "Regshot, Process Monitor, FakeNet-NG, Process Explorer", "Registry and filesystem changes, process behaviour and absence of network traffic."],
                  ["Evidence", "Snapshot and baseline comparison", "Before-and-after state in a reproducible lab environment."]],
                 [0.13, 0.36, 0.51]),
            ]),
            ("Static analysis findings", [
                ("bullets", [
                    "<b>File format:</b> Detect It Easy identifies a 32-bit PE built on the .NET Framework (CLR v4.0.30319), MSIL/C#, console subsystem. Because .NET compiles to intermediate language, the sample can be decompiled to near-original C# for closer review.",
                    "<b>PE header review:</b> PE-Bear confirmed a small 32-bit console image with ordinary section layout; header checksum and section details were recorded as part of the baseline.",
                    "<b>Strings and imports:</b> FLOSS and PE-studio exposed the command strings, registry and process APIs, and the decoy-file path. CAPA summarized registry query and set, file write, and process create and terminate behaviour.",
                    "<b>Command construction:</b> decompilation showed the program builds hidden <b>cmd.exe /C</b> commands, runs them without a visible window, and writes the RDP port change through the .NET registry API.",
                    "<b>Deceptive labels:</b> the display strings \"Creating Directory\", \"Downloading File\" and \"Verifying Contents\" do not match the actions actually performed.",
                ]),
            ]),
            ("Dynamic analysis findings", [
                ("bullets", [
                    "<b>Registry changes:</b> Regshot recorded 72 total changes. The program enabled RDP, changed the RDP listening port, and configured Remote Desktop Services to start automatically.",
                    "<b>Files written:</b> one decoy file, <b>C:\\Windows\\Temp\\checksum.txt</b>, created from a hardcoded base64 string rather than downloaded.",
                    "<b>Process behaviour:</b> Process Monitor showed the sample spawning hidden command-shell processes to apply firewall and service changes.",
                    "<b>Network activity:</b> FakeNet-NG observed no outbound connections or downloads from the sample. Import and capability analysis agreed: no networking capability was present.",
                ]),
                ("callout", "<b>Why the behaviour matters.</b> RDP is switched on where it may have been off. Moving the listener to port 9711 avoids routine 3389 scanning and firewall rules. Naming the firewall rule \"WindowsAutoUpdate\" makes it read like legitimate traffic to anyone skimming a rule list. Setting the service to auto-start gives persistence across reboot."),
            ]),
            ("Answers to the guiding questions", [
                ("table", ["Question", "Answer"],
                 [["What commands does the malware run?", "Three hidden cmd.exe commands: enable RDP, add an inbound firewall rule for the non-standard RDP port under a deceptive name, and set the Remote Desktop service to automatic. A fourth registry change sets the port through the .NET registry API."],
                  ["What files does it read or write?", "Writes one decoy text file in Windows\\Temp. Otherwise reads only .NET runtime assemblies and the RDP registry key it modifies."],
                  ["What settings does it change?", "Enables RDP, changes the listening port, sets Remote Desktop Services to auto-start, and adds the disguised inbound firewall rule. Regshot recorded 72 total changes."],
                  ["What remote communications does it attempt?", "None observed. FakeNet-NG logged no traffic from the sample, and static capability analysis found no network capability."],
                  ["What does it download?", "Nothing. The only file it creates is built from a hardcoded string inside the binary."]],
                 [0.28, 0.72]),
            ]),
            ("Detection and hardening opportunities", [
                ("bullets", [
                    "<b>RDP baseline:</b> alert when RDP is enabled or its port changes on a workstation that should not expose Remote Desktop.",
                    "<b>Firewall rule naming:</b> flag new inbound allow rules whose names imitate Windows updates or system components.",
                    "<b>Service configuration:</b> monitor changes that set Remote Desktop Services to automatic start.",
                    "<b>Process behaviour:</b> correlate hidden command-shell execution with immediate registry and firewall changes.",
                    "<b>Decoy-aware review:</b> treat an obviously harmless-looking temporary file as a possible distraction, not evidence of benign behaviour.",
                    "<b>Least privilege:</b> standard users cannot enable system services or create firewall rules; application control reduces execution of unexpected binaries.",
                ]),
            ]),
            ("Limitations and omissions", [
                ("p", "This public edition contains Part 1 only: static and dynamic analysis of the malicious executable. The original report also covered a separate lab on in-memory payload execution; that material is intentionally omitted here. Hashes, raw command lines derived from decompiled code, indicator values and the sample itself are not published. The analysis was performed in a time-boxed academic lab against a course-provided sample and makes no attribution claim."),
            ]),
            ("What this project demonstrates", [
                ("bullets", [
                    "<b>Static analysis workflow:</b> file identification, PE header review, strings, imports, capability detection and decompilation, cross-checked across tools.",
                    "<b>Dynamic analysis workflow:</b> snapshotted isolated VM, registry and filesystem baselining, process monitoring and simulated network logging.",
                    "<b>Analytical writing:</b> translated tool output into a clear, structured explanation of what the malware does, why it matters and how defenders can detect it.",
                    "<b>Evidence discipline:</b> distinguished observed behaviour from absent behaviour, and documented limitations honestly.",
                ]),
            ]),
        ],
    },
    {
        "slug": "isec2076-nessus-public-release",
        "footer": "ISEC 2076 · Nessus Vulnerability Assessment",
        "title": "Nessus Vulnerability Assessment",
        "subtitle": "Credentialed and uncredentialed scanning of two authorized lab hosts",
        "meta": [
            ("Course", "ISEC 2076, Security Mechanisms · NSCC Institute of Technology"),
            ("Assignment", "Assignment 2: Vulnerability Analysis"),
            ("Date", "18 November 2026 (scans performed 16 November 2026)"),
            ("Edition", "Sanitized public release: IP addresses, hostnames and scan export names removed"),
            ("Original", "10-page analysis report with two exported Nessus HTML scan files"),
            ("Scope", "Two assigned lab hosts, scanned with the course instructor's permission"),
        ],
        "notice": "<b>Sanitized public release.</b> Host addresses and machine names have been replaced with role descriptions, and scan export identifiers are omitted. Vulnerability names, severities, CVSS scores and remediation guidance are retained from the original academic report. Testing was authorized and limited to the two assigned lab hosts.",
        "sections": [
            ("Executive summary", [
                ("p", "This report covers vulnerability scans of two devices in an isolated lab: a Windows 11 lab desktop and a Kali Linux virtual machine that ran the Nessus scanner and hosted a Wazuh security monitoring server. Each device was scanned twice on 16 November 2026. The uncredentialed scan shows what anyone on the network can see. The credentialed scan logs in as the built-in Administrator so Nessus can read installed software and settings directly."),
                ("p", "Twelve vulnerabilities are described below: three per scan per device, with no finding repeated. Two are rated Critical. One is VMware Workstation on the lab desktop (CVSS 9.3); the other is the copy of Node.js bundled inside the Wazuh dashboard on the Kali VM (CVSS 9.8). Seven of the twelve are fixed by installing updates the vendors have already released. The other five are configuration problems: outdated TLS versions, untrusted certificates and a Windows signature-checking setting that is off by default."),
                ("callout", "<b>Key result for management:</b> the uncredentialed scan of the lab desktop found nothing above Medium and identified the machine as a NetApp storage appliance. The logged-in scan correctly identified Windows 11 Education and found one Critical and two High issues that were not visible from the network at all."),
            ]),
            ("Methodology and scope", [
                ("table", ["Item", "Detail (sanitized)"],
                 [["Scanner", "Tenable Nessus Essentials on a Kali Linux VM; plugin feed dated 16 November 2026."],
                  ["Targets", "Windows 11 Education lab desktop and the Kali Linux scanner host running Nessus and Wazuh."],
                  ["Scan policy", "Basic Network Scan, TCP ports 1 to 65535, safe checks on."],
                  ["Credentialed scan", "Same policy with Windows SMB credentials for the built-in Administrator account and Remote Registry enabled during the scan."],
                  ["Scan times", "Uncredentialed: 12:25 to 12:37. Credentialed: 14:01 to 14:13."],
                  ["Login verification", "Plugin output confirmed credentialed checks, no access or privilege problems, and successful Remote Registry access."],
                  ["Caveat", "Nessus ran on the Kali host itself and treated it as localhost in both scans, so that host did not receive a true external view."]],
                 [0.23, 0.77]),
            ]),
            ("Results overview", [
                ("table", ["Host", "Scan", "Critical", "High", "Medium", "Low", "Info"],
                 [["Windows 11 lab desktop", "Uncredentialed", "0", "0", "4", "0", "28"],
                  ["Windows 11 lab desktop", "Credentialed", "1", "2", "5", "0", "138"],
                  ["Kali Linux scanner / Wazuh VM", "Uncredentialed", "1", "4", "8", "0", "140"],
                  ["Kali Linux scanner / Wazuh VM", "Credentialed", "1", "4", "8", "0", "140"]],
                 [0.27, 0.19, 0.10, 0.10, 0.11, 0.10, 0.13]),
                ("p", "Severity labels follow the Nessus export based on CVSS v3 score: 9.0 and above is Critical, 7.0 to 8.9 High, 4.0 to 6.9 Medium."),
            ]),
            ("Selected findings", [
                ("p", "<b>Windows lab desktop, credentialed scan (installed software and registry):</b>"),
                ("table", ["Finding", "Severity", "CVSS", "Evidence and remediation"],
                 [["VMware Workstation multiple vulnerabilities (VMSA-2026-0007)", "CRITICAL", "9.3", "Two CVEs against installed VMware Workstation. Update VMware Workstation to 26H1u1 or later."],
                  ["Dell SupportAssist OS Recovery multiple vulnerabilities (DSA-2026-426)", "HIGH", "8.0", "Outdated SupportAssist OS Recovery component. Update to 5.5.16.3 or later."],
                  ["WinVerifyTrust signature validation mitigation missing (CVE-2013-3900)", "HIGH", "8.8", "Registry value EnableCertPaddingCheck is not present. Enable it through Group Policy on lab desktops."]],
                 [0.32, 0.10, 0.08, 0.50]),
                ("p", "<b>Windows lab desktop, uncredentialed scan (external view):</b>"),
                ("table", ["Finding", "Severity", "CVSS", "Evidence and remediation"],
                 [["ManageEngine OpManager web console on port 8061", "MEDIUM", "up to 6.5", "All four Medium findings on this host sit on the OpManager service: TLS 1.0 detected, TLS 1.1 deprecated protocol and certificate issues. Disable legacy TLS, install a certificate from an internal authority, or remove the console if not needed."]],
                 [0.32, 0.10, 0.08, 0.50]),
                ("p", "<b>Kali Linux scanner and Wazuh VM:</b>"),
                ("table", ["Finding", "Severity", "CVSS", "Evidence and remediation"],
                 [["Node.js multiple vulnerabilities (February 2024 security release)", "CRITICAL", "9.8", "Wazuh dashboard bundles Node.js 18.19.0, fixed in 18.19.1. Update Wazuh so bundled Node.js is 18.20.6 or later."],
                  ["OpenJDK multiple vulnerabilities (July 2026 advisory)", "HIGH", "7.5", "Wazuh indexer bundles OpenJDK 21.0.11.10. Update to 21.0.12.1 or later."],
                  ["Node.js multiple vulnerabilities (April 2024 security release)", "HIGH", "8.2", "Same bundled Node.js as above. Cleared by the same Wazuh update."],
                  ["OpenJDK multiple vulnerabilities (August 2026 advisory)", "MEDIUM", "6.8", "Same bundled OpenJDK. Cleared by the same Wazuh update."],
                  ["Apache Log4j improper JSON serialization (CVE-2026-49844)", "MEDIUM", "5.9", "Three copies of Log4j 2.25.4 under the Wazuh indexer; fixed in 2.25.5."],
                  ["SSL self-signed certificate", "MEDIUM", "6.5", "Wazuh agent enrollment service uses a default self-signed certificate. Replace it and have agents verify the certificate."]],
                 [0.31, 0.10, 0.08, 0.51]),
            ]),
            ("Analysis and observations", [
                ("bullets", [
                    "<b>Credentialed scanning changes the picture.</b> Logging in revealed installed software and registry settings that the network-only scan could not see, including the Critical VMware issue and two High findings.",
                    "<b>Patches versus configuration.</b> Seven findings are resolved by vendor updates. Five are configuration problems (TLS 1.0, TLS 1.1, two certificates and one registry value) that need a lab image standard because updates alone will not change them.",
                    "<b>Classification matters.</b> The uncredentialed desktop scan misidentified the operating system. Findings should be validated before acting on device labels.",
                    "<b>Scanner placement matters.</b> Because Nessus ran on the Kali host, that host was treated as localhost. A separate scanner would provide a more realistic external view.",
                    "<b>Rescanning closes the loop.</b> Every remediation should be followed by a credentialed rescan to confirm the finding is cleared.",
                ]),
            ]),
            ("Recommendations", [
                ("bullets", [
                    "1. Update VMware Workstation on the Windows lab desktop to 26H1u1 or later.",
                    "2. Update Wazuh on the Kali VM so bundled Node.js is 18.20.6 or later and bundled JDK is 21.0.12.1 or later.",
                    "3. Update Dell SupportAssist OS Recovery to 5.5.16.3 or later.",
                    "4. Enable EnableCertPaddingCheck through Group Policy on all lab desktops.",
                    "5. Fix or remove the OpManager console: disable TLS 1.0 and 1.1 and install a certificate from an internal authority.",
                    "6. Replace Wazuh's default enrollment certificate and require agents to verify it.",
                    "7. Rescan after fixes and scan the Kali VM from a separate host to get a real outside view.",
                ]),
            ]),
            ("What this project demonstrates", [
                ("bullets", [
                    "<b>Vulnerability management:</b> planned and ran uncredentialed and credentialed scans, triaged findings by severity and produced prioritized remediation.",
                    "<b>Credentialed scanning and validation:</b> verified login and registry access through plugin output rather than assuming the scan worked.",
                    "<b>Risk communication:</b> translated scan output into an executive-friendly summary and concrete update or configuration actions.",
                    "<b>Evidence discipline:</b> separated observed scan data from interpretation and documented scanner-placement limitations.",
                ]),
            ]),
        ],
    },
    {
        "slug": "isec2078-android-forensics-public-release",
        "footer": "ISEC 2078 · Android Forensics",
        "title": "The Leaked Bid",
        "subtitle": "Android forensic examination of a company phone in a fictional tender-leak case",
        "meta": [
            ("Course", "ISEC 2078, Mobile and Wireless Security · NSCC Institute of Technology"),
            ("Assignment", "Assignment 5, Part 1: Case BMS-2026-031 (fictional case)"),
            ("Date", "October 2026 (extraction dated 23 October 2026)"),
            ("Edition", "Sanitized public release: exhibits, credentials and identifiers removed"),
            ("Original", "15-page forensic case workbook with timeline and tool verification"),
            ("Tools", "DB Browser for SQLite · PowerShell · EXIF review · ALEAPP"),
        ],
        "notice": "<b>Sanitized public release.</b> All people, companies, phone numbers, email addresses and documents in this case are fictional. Personal identifiers, passcodes, Wi-Fi keys, the evidence hash and raw exhibit screenshots have been removed from this edition. The original is available to instructors and authorized reviewers on request.",
        "sections": [
            ("Case background", [
                ("p", "Bluenose Marine Supply, a Halifax company, lost the Port of Halifax tender 2026-117. The winning bid from competitor Tidewater Marine came in just under Bluenose's confidential price. The same week, Sales Coordinator Jordan Avery resigned and handed back a company Android phone. Management asked whether the price was leaked from inside the company."),
                ("p", "The phone was company property and the employee had signed a policy allowing company devices to be inspected. IT had already made a logical extraction of the phone's file system. The task was to establish what the phone could prove, what it could not prove, and to report facts in local time with the source file for each finding."),
            ]),
            ("Evidence handling and method", [
                ("bullets", [
                    "<b>Integrity first:</b> recalculated the SHA-256 hash of the extraction archive with PowerShell and compared it with the hash IT recorded. The values matched, proving the archive was unchanged before analysis (hash value redacted).",
                    "<b>Device and time zone:</b> Google Pixel 7, Android 14, time zone America/Halifax (ADT, UTC-3 in October 2026). All reported times were converted to Halifax local time.",
                    "<b>Manual examination:</b> SQLite databases opened in DB Browser for SQLite; XML, text and image metadata inspected directly; GPS coordinates mapped; the extracted PDF opened and reviewed.",
                    "<b>Tool cross-check:</b> ALEAPP was run on the same extraction archive and its output compared with manual findings; the archive hash was checked again afterwards and was unchanged.",
                    "<b>Source citation:</b> every finding below was tied to a specific database table, row, file or metadata field.",
                ]),
            ]),
            ("Key findings", [
                ("p", "<b>Tender photo taken at the office.</b> A camera image taken on 16 October 2026 at 13:12:04 local time shows a whiteboard with confidential tender pricing, stamped \"CONFIDENTIAL - DO NOT COPY\". EXIF GPS places the phone at the Bluenose office in downtown Halifax. The filename encodes UTC while EXIF stores local time with a -03:00 offset, a three-hour difference that must be reconciled when building a timeline."),
                ("p", "<b>Communication with the competitor.</b> First contact with Sam Kowalczyk at Tidewater occurred on 15 October at 10:44 ADT by text message. The same day, Sam offered a senior role in exchange for information about the Bluenose bid. On 16 October at 13:18, six minutes after the photo was taken, Jordan texted: \"Got it. Sending tonight. Not over company email.\" That evening the phone shows searches for sending photos privately and for sending large files without an account, followed by a visit to WeTransfer. No WhatsApp data was present in the extraction, so that channel could not be ruled out."),
                ("p", "<b>Corroborated lunch meeting.</b> On 17 October, texts invited Jordan to lunch at Tidewater's office. A photo captioned \"lunch w/ S.\" was taken at 12:41:52 in downtown Dartmouth. Wi-Fi records in WifiConfigStore.xml show the phone joined Tidewater-Guest at 13:49, corroborated by another photo taken nearby at 13:49:01. Browser history also shows a map search for Tidewater Marine Dartmouth. A later text claiming \"dentist ran late\" contradicts the other independent sources."),
                ("p", "<b>Offer letter downloaded.</b> On 20 October at 09:33, a PDF offer letter was downloaded from a personal Gmail inbox and saved to the Downloads folder. It offered a senior account manager role, an annual salary and a signing bonus payable on award of the Port of Halifax tender to Tidewater Marine. The PDF metadata and file contents were reviewed as documentary evidence."),
                ("p", "<b>Searches after the fact.</b> Between 21 and 22 October the phone recorded searches asking whether deleting Android texts is permanent, whether an employer can see photos on a work phone, and how to factory reset a Pixel 7. The extraction dated 23 October still contained all 20 text messages, all four photos and the full browser history, showing the searches happened but no reset or deletion was carried out."),
            ]),
            ("Wi-Fi security finding", [
                ("p", "WifiConfigStore.xml stored every saved network together with its pre-shared key in plaintext (network names and key values redacted here). That included the company network, a home network and open hotspots. The company network used a shared pre-shared key with Protected Management Frames not required."),
                ("p", "<b>Why it matters:</b> anyone with the phone or this extraction could recover the company Wi-Fi password and join the internal network. The home password would expose a personal network as well."),
                ("bullets", [
                    "Rotate the company Wi-Fi pre-shared key immediately.",
                    "Replace the shared key with WPA3-Enterprise / 802.1X (RADIUS) so each user has a revocable credential.",
                    "Require Protected Management Frames and use MDM to push and withdraw Wi-Fi profiles so departing employees lose access automatically.",
                    "Keep company and personal accounts and networks separate, and stop recording confidential bid figures where a phone camera can capture them.",
                ]),
            ]),
            ("Timeline highlights (Halifax local time)", [
                ("table", ["When (2026)", "Event", "Source"],
                 [["14 Oct, 08:30", "Manager texts: tender pricing is confidential and must stay inside the team.", "SMS database"],
                  ["15 Oct, 10:44", "First contact from Tidewater's sales director by SMS.", "SMS and call-log databases"],
                  ["15 Oct, 16:45", "Competitor offers a senior role in exchange for pricing information.", "SMS database"],
                  ["16 Oct, 13:12", "Photo of confidential tender whiteboard taken at the Bluenose office.", "Photo EXIF and GPS"],
                  ["16 Oct, 13:18", "\"Got it. Sending tonight. Not over company email.\" sent to the competitor.", "SMS database"],
                  ["16 Oct, 20:02 to 20:04", "Searches for private large-file sending, then visits WeTransfer.", "Chrome history"],
                  ["17 Oct, 12:41", "Lunch photo taken in downtown Dartmouth near Tidewater's office.", "Photo EXIF and GPS"],
                  ["17 Oct, 13:49", "Phone joins Tidewater-Guest Wi-Fi; second photo taken nearby.", "Wi-Fi config and photo EXIF"],
                  ["20 Oct, 09:33", "Offer letter downloaded from personal Gmail to the Downloads folder.", "Chrome downloads; PDF file"],
                  ["21 to 22 Oct", "Searches about deleting texts, employer visibility and factory reset. Not carried out.", "Chrome search terms"],
                  ["23 Oct", "Extraction made; employee returns the phone to IT.", "Case brief and extraction"]],
                 [0.17, 0.57, 0.26]),
            ]),
            ("Conclusion for management", [
                ("p", "<b>What the phone shows:</b> Jordan Avery photographed Bluenose's confidential tender pricing at the office, texted a competitor offering to send it privately, searched for ways to send it without it appearing in the gallery, visited WeTransfer the same evening, met the competitor the next day, and later downloaded an offer letter with a bonus tied to the tender award. The evidence supports a conclusion that confidential pricing was shared with the competitor."),
                ("p", "<b>What the phone cannot prove:</b> it does not prove exactly which file was transmitted through WeTransfer, whether Jordan accepted the offer, or that the leak is the reason Bluenose lost the tender. Investigators should state those limits plainly."),
            ]),
            ("Tool verification and lessons learned", [
                ("bullets", [
                    "<b>ALEAPP was fast:</b> it parsed the whole extraction in under a second and produced sortable tables for all 20 SMS messages, 13 calls, accounts, Chrome history, downloads, search terms and Wi-Fi profiles.",
                    "<b>ALEAPP missed the images:</b> its report contained no EXIF dates, GPS coordinates or image content. The single most important exhibit, the whiteboard photo, was invisible in its output. It also did not surface the offer-letter PDF contents.",
                    "<b>Time zones can mislead:</b> ALEAPP displays UTC; the case required Halifax local time. Comparing the two without noting the offset would produce an inconsistent timeline.",
                    "<b>Cross-checking is essential:</b> every key finding was checked against direct database queries, metadata, file hashes or the original file. One tool is never enough for a defensible conclusion.",
                ]),
            ]),
            ("Skills demonstrated", [
                ("bullets", [
                    "<b>Digital forensics:</b> evidence integrity verification, database and metadata analysis, timeline reconstruction and source-cited findings.",
                    "<b>Mobile platform knowledge:</b> Android storage layout, SQLite application databases, EXIF metadata, Wi-Fi configuration and browser history artifacts.",
                    "<b>Security analysis:</b> identified a real-world Wi-Fi credential exposure in the extraction and recommended WPA3-Enterprise, PMF and MDM controls.",
                    "<b>Forensic writing:</b> separated what the evidence proves from what it cannot prove, in plain language for management.",
                ]),
            ]),
        ],
    },
]

# The meta values in report 1 contain an HTML entity; normalise only the ones
# that were written for plain text.
for r in REPORTS:
    r["meta"] = [(a, b.replace("&amp;&amp;", "&amp;")) for a, b in r["meta"]]


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def build_report(report: dict) -> None:
    slug = report["slug"]
    out_path = OUT / f"{slug}.pdf"
    margin_x = 0.68 * inch
    top = 0.55 * inch
    bottom = 0.62 * inch
    width = letter[0] - 2 * margin_x

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.5)
        canvas.line(margin_x, 0.47 * inch, letter[0] - margin_x, 0.47 * inch)
        canvas.setFont("Arial", 7.4)
        canvas.setFillColor(GREY)
        canvas.drawString(margin_x, 0.31 * inch, f"Brad Sutton | {report['footer']} | Sanitized public release")
        canvas.drawRightString(letter[0] - margin_x, 0.31 * inch, f"Page {doc.page}")
        canvas.restoreState()

    doc = BaseDocTemplate(
        str(out_path), pagesize=letter,
        leftMargin=margin_x, rightMargin=margin_x, topMargin=top, bottomMargin=bottom,
        title=f"{report['title']} - Public Release", author="Brad Sutton",
        subject="Sanitized public release of an NSCC academic security project",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="report", frames=[frame], onPage=footer)])

    story: list = []
    story.append(Spacer(1, 6))
    story.append(p("BRAD SUTTON  ·  ACADEMIC SECURITY SERIES  ·  PUBLIC RELEASE", "eyebrow"))
    story.append(p(report["title"], "title"))
    story.append(p(report["subtitle"], "subtitle"))
    story.append(meta_table(report["meta"], width))
    story.append(Spacer(1, 9))
    story.append(callout(report["notice"], width))
    story.append(Spacer(1, 4))

    for heading, blocks in report["sections"]:
        story.append(Spacer(1, 8))
        story.append(SectionBand(heading, width))
        story.append(Spacer(1, 5))
        for block in blocks:
            kind = block[0]
            if kind == "p":
                story.append(p(block[1], "body"))
            elif kind == "bullets":
                for b in bullets(block[1]):
                    story.append(b)
                story.append(Spacer(1, 3))
            elif kind == "callout":
                story.append(Spacer(1, 2))
                story.append(callout(block[1], width))
                story.append(Spacer(1, 3))
            elif kind == "table":
                _, headers, rows, fracs = block
                widths = [width * f for f in fracs]
                story.append(make_table(headers, rows, widths, bold_first=(len(headers) == 2 and len(rows) > 2 and fracs[0] <= 0.25)))
                story.append(Spacer(1, 6))
            elif kind == "space":
                story.append(Spacer(1, block[1]))

    # Closing note
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=0.6, color=LINE, spaceBefore=0, spaceAfter=6))
    story.append(p("Prepared by Brad Sutton · NSCC Institute of Technology · Portfolio documentation: bradjsutt.github.io/projects/", "small"))
    story.append(p("This sanitized edition is shared for portfolio and educational review. It is not the original submission and is not intended as a guide for unauthorized activity. Requests for the full original can be made to the author for instructor or authorized reviewer access.", "small"))

    doc.build(story)


def main() -> None:
    register_fonts()
    OUT.mkdir(parents=True, exist_ok=True)
    for r in REPORTS:
        build_report(r)
        print("built", r["slug"])


if __name__ == "__main__":
    main()
