"""Read-only, offline author checklist; never executes or approves a candidate."""
from __future__ import annotations

import argparse
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

from sdk.candidate_snapshot import SnapshotError, candidate_snapshot
from sdk.raster_profile import RASTER_EXTENSIONS, MAX_PACKAGE_PIXELS, RasterError, inspect
from studio.pipeline import (
    FILE, HASH, MAX_FILE, MAX_MANIFEST, PackageError, read_limited, strict_object,
    validate_package,
)

# Deliberately narrow authoring conventions, not a CSP parser or publication gate.
_REQUIRED = {
    "default-src": ["'none'"],
    "script-src": ["'self'"],
    "style-src": ["'self'"],
    "base-uri": ["'none'"],
    "form-action": ["'none'"],
}
_OPTIONAL = {
    "connect-src": (["'none'"],),
    "object-src": (["'none'"],),
    "img-src": (["'none'"], ["'self'"]),
    "font-src": (["'none'"], ["'self'"]),
    "media-src": (["'none'"], ["'self'"]),
    "style-src-attr": (["'none'"], ["'unsafe-inline'"]),
}
_URL_ATTRS = {"src", "href", "poster", "action", "formaction", "data", "xlink:href",
              "background", "cite", "longdesc", "ping", "srcset", "imagesrcset",
              "manifest", "profile", "codebase", "archive", "attributionsrc"}
_ACTIVE_TAGS = {"base", "iframe", "frame", "frameset", "object", "embed", "portal",
                "applet", "style", "foreignobject", "annotation-xml", "animate", "set",
                "animatemotion", "animatetransform", "discard"}
_COMPLEX_TAGS = {"template", "noscript", "svg", "math"}
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
         "meta", "param", "source", "track", "wbr"}
_HEAD = {"meta", "title", "link", "script"}
_RAW_TEXT = {"title", "textarea", "script", "style", "xmp", "iframe", "noembed", "noframes", "plaintext"}
_REFUSED = {"template", "noscript", "xmp", "noembed", "noframes", "plaintext", "form"}
_ASCII_WS = " \t\n\r\f"
_MAX_FINDINGS = 200
_MAX_DEPTH = 256
_MAX_TOKENS = 100_000

class MarkupLimit(ValueError):
    """The local profile is too complex for bounded static inspection."""



class MarkupChecklist(HTMLParser):
    def __init__(self, filename, declared):
        super().__init__(convert_charrefs=True)
        self.filename = filename
        self.declared = declared
        self.findings = []
        self.stack = []
        self.html_seen = False
        self.head_seen = False
        self.body_seen = False
        self.html_closed = False
        self.doctype_seen = False
        self.charset_seen = False
        self.seen_resource = False
        self.policies = 0
        self.tokens = 0

    def finding(self, code, message, severity="error"):
        if len(self.findings) >= _MAX_FINDINGS:
            raise MarkupLimit("Nombre maximal d’observations atteint.")
        self.findings.append(dict(severity=severity, code=code, file=self.filename,
                                  line=self.getpos()[0], message=message))

    def event(self):
        self.tokens += 1
        if self.tokens > _MAX_TOKENS or len(self.stack) >= _MAX_DEPTH:
            raise MarkupLimit("Complexité du document hors profil.")

    def policy(self, content):
        self.policies += 1
        if self.policies > 1:
            self.finding("csp-multiple", "Une seule politique meta est attendue.")
        if self.stack != ["html", "head"] or self.body_seen or self.seen_resource:
            self.finding("csp-order", "Placer la politique CSP directement dans head avant les ressources.")
        directives = {}
        for raw in content.split(";"):
            parts = re.split(r"[ \t\n\r\f]+", raw.strip(_ASCII_WS)) if raw.strip(_ASCII_WS) else []
            if not parts:
                continue
            name, *sources = parts
            name = name.lower()
            if name in directives:
                self.finding("csp-duplicate", "Directive CSP répétée.")
            directives[name] = sources
        for name, sources in _REQUIRED.items():
            if directives.get(name) != sources:
                self.finding("csp-required", f"Directive attendue : {name} {' '.join(sources)}.")
        for name, sources in directives.items():
            if name in _REQUIRED:
                continue
            if name not in _OPTIONAL or sources not in _OPTIONAL[name]:
                self.finding("csp-outside-profile", "Directive hors profil local du SDK.")
            elif name == "style-src-attr" and sources == ["'unsafe-inline'"]:
                self.finding("csp-style-attr", "Styles en attribut autorisés : justification manuelle requise.", "warning")

    def handle_decl(self, decl):
        self.event()
        if self.doctype_seen or self.html_seen or decl.lower().strip(_ASCII_WS) != "doctype html":
            self.finding("document-structure", "Doctype HTML simple et unique attendu en tête.")
        self.doctype_seen = True

    def unknown_decl(self, data):
        self.event()
        self.finding("document-structure", "Déclaration HTML ambiguë hors profil.")

    def handle_pi(self, data):
        self.event()
        self.finding("document-structure", "Instruction de traitement hors profil.")

    def handle_comment(self, data):
        self.event()
        if "--" in data or data.startswith((">", "->")) or data.endswith("<!-"):
            self.finding("document-structure", "Commentaire HTML ambigu hors profil.")

    def start(self, tag, attrs, self_closing=False):
        self.event()
        parent = self.stack[-1] if self.stack else None
        foreign = any(t in self.stack for t in ("svg", "math"))
        if parent in _RAW_TEXT:
            self.finding("document-structure", "Balisage imbriqué dans un contexte de texte brut.")
        if tag == "html":
            if self.html_seen or self.stack or self.html_closed or not self.doctype_seen:
                self.finding("document-structure", "Élément html explicite et unique attendu après le doctype.")
            self.html_seen = True
        elif tag == "head":
            if self.head_seen or self.body_seen or self.stack != ["html"]:
                self.finding("document-structure", "Élément head explicite et unique attendu dans html.")
            self.head_seen = True
        elif tag == "body":
            if self.body_seen or not self.head_seen or self.stack != ["html"]:
                self.finding("document-structure", "Élément body explicite et unique attendu après head.")
            self.body_seen = True
        elif not self.stack or parent == "html" or (parent == "head" and tag not in _HEAD):
            self.finding("document-structure", "Élément au mauvais emplacement dans le document.")
        if self_closing and tag not in _VOID and not foreign and tag not in ("svg", "math"):
            self.finding("document-structure", "Balise non vide autofermante hors profil HTML.")
        names = [name for name, _ in attrs]
        if len(set(names)) != len(names):
            self.finding("duplicate-attribute", "Attribut HTML dupliqué.")
        a = dict(attrs)
        if tag in _ACTIVE_TAGS or tag in _REFUSED:
            self.finding("markup-outside-profile", f"Élément {tag} hors profil local du SDK.")
        if tag in _COMPLEX_TAGS:
            self.finding("complex-markup", f"Élément {tag} : relire ce contenu manuellement.", "warning")
        if tag == "meta" and "charset" in a:
            if self.charset_seen or self.stack != ["html", "head"] or self.seen_resource or (a["charset"] or "").lower() != "utf-8":
                self.finding("document-encoding", "Une déclaration UTF-8 unique et précoce est attendue.")
            self.charset_seen = True
        if tag == "meta" and "http-equiv" in a:
            kind = (a["http-equiv"] or "").strip(_ASCII_WS).lower()
            if kind == "content-security-policy":
                self.policy(a.get("content") or "")
            else:
                self.finding("meta-http-equiv", "Directive meta http-equiv hors profil.")
        if tag == "script":
            if not a.get("src"):
                self.finding("inline-script", "Script en ligne refusé dans le profil SDK.")
            if (a.get("type") or "").strip(_ASCII_WS).lower() not in {"", "module", "text/javascript", "application/javascript"}:
                self.finding("script-type", "Type de script hors profil local du SDK.")
        if tag == "style" or tag == "script" or any(name in _URL_ATTRS for name in names):
            self.seen_resource = True
        for name, value in attrs:
            if name.startswith("on") or name in {"srcdoc", "ping", "attributionsrc", "manifest", "profile", "codebase", "archive"}:
                self.finding("active-attribute", "Attribut de contenu actif hors profil.")
            if name == "style":
                self.finding("inline-style", "Style en attribut : préférer une classe CSS.", "warning")
            if name in _URL_ATTRS:
                if tag == "a" and name == "href" and value and value.startswith("#"):
                    continue
                if not value or not FILE.fullmatch(value) or value not in self.declared:
                    self.finding("resource-path", "Référence non déclarée ou hors dossier plat.")
                elif tag == "script" and name == "src" and not value.endswith(".js"):
                    self.finding("script-extension", "Un script doit référencer un fichier JS.")
                elif tag == "link" and name == "href" and (a.get("rel") or "").lower() == "stylesheet" and not value.endswith(".css"):
                    self.finding("style-extension", "Une feuille de style doit référencer un fichier CSS.")
            # SVG presentation attributes can load references via CSS url().
            if (foreign or tag in {"svg", "math"}) and name in {"fill", "stroke", "filter", "clip-path", "mask", "marker", "marker-start", "marker-mid", "marker-end", "cursor"} and value:
                if re.search(r"url\s*\(", value, re.I) and re.fullmatch(r"url\(#[a-zA-Z0-9_-]+\)", value) is None:
                    self.finding("resource-path", "Référence graphique hors fragment local.")
        if tag == "link" and (a.get("rel") or "").lower() not in {"stylesheet", "icon"}:
            self.finding("link-outside-profile", "Relation link hors profil local du SDK.")
        if tag not in _VOID and not self_closing:
            self.stack.append(tag)

    def handle_starttag(self, tag, attrs):
        self.start(tag, attrs)

    def handle_startendtag(self, tag, attrs):
        self.start(tag, attrs, self_closing=True)

    def handle_endtag(self, tag):
        self.event()
        if not self.stack or self.stack[-1] != tag:
            self.finding("document-structure", "Balise de fermeture mal imbriquée ou inattendue.")
            return
        self.stack.pop()
        if tag == "html":
            self.html_closed = True

    def handle_data(self, data):
        self.event()
        if data.strip(_ASCII_WS):
            if self.stack and self.stack[-1] == "script":
                self.finding("inline-script-body", "Corps de script en ligne hors profil SDK.")
            if not self.stack or self.stack[-1] in {"html", "head"}:
                self.finding("document-structure", "Texte non autorisé hors du contenu explicite.")

    def finish(self):
        if not (self.doctype_seen and self.html_seen and self.head_seen and self.body_seen and self.html_closed) or self.stack:
            self.finding("document-structure", "Document HTML explicite, équilibré et complet attendu.")
        if self.policies == 0:
            self.finding("missing-csp", "Politique CSP meta absente.")
        return self.findings


MANUAL_REVIEW = [
    "Vérifier la provenance et les droits des ressources.",
    "Vérifier l’intégrité réelle et le rendu des images ; les en-têtes seuls ne prouvent pas leur décodage sûr.",
    "Relire tout le JavaScript, le CSS et les données, dont les chemins construits dynamiquement.",
    "Tester les règles avec un oracle indépendant, les entrées invalides, la fin et la reprise.",
    "Tester clavier, tactile, petits écrans et préférence de mouvement réduit.",
    "Après revue du code seulement, utiliser un navigateur isolé avec sandbox activé et sans accès extérieur.",
    "Vérifier les doublons et la mécanique distincte avec studio.pipeline et une revue éditoriale.",
]


def verify(folder):
    report = {
        "schema": 1, "scope": "sdk-author-checklist", "publication_allowed": False,
        "candidate_executed": False, "package": None, "manifest_sha256": None,
        "source_capture": "not-captured",
        "checks": {"pipeline": "not-run", "html-profile": "not-run", "raster-profile": "not-run"},
        "raster_assets": [], "raster_pixels": 0,
        "findings": [], "manual_review_required": MANUAL_REVIEW.copy(),
    }
    try:
        with candidate_snapshot(folder) as snapshot:
            report["source_capture"] = "bounded-private-temp-copy"
            package = validate_package(snapshot)
            raw = read_limited(snapshot / "manifest.json", MAX_MANIFEST)
            manifest = json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object)
            report["package"] = package
            report["manifest_sha256"] = sha256(raw).hexdigest()
            declared = manifest.get("files") if isinstance(manifest, dict) else None
            if not isinstance(declared, dict) or not all(isinstance(name, str) and FILE.fullmatch(name)
                    and isinstance(digest, str) and HASH.fullmatch(digest) for name, digest in declared.items()):
                raise ValueError("capture manifest changed")
            report["checks"]["pipeline"] = "passed"
            try:
                for filename, digest in sorted(declared.items()):
                    if not filename.endswith(".html"):
                        continue
                    content = read_limited(snapshot / filename, MAX_FILE)
                    if sha256(content).hexdigest() != digest:
                        raise ValueError("file changed")
                    parser = MarkupChecklist(filename, declared)
                    decoded = content.decode("utf-8")
                    if any(ord(c) < 32 and c not in _ASCII_WS for c in decoded):
                        parser.finding("document-encoding", "Caractère de contrôle hors profil HTML.")
                    try:
                        parser.feed(decoded)
                        parser.close()
                        parser.finish()
                    except MarkupLimit:
                        parser.findings.append(dict(severity="error", code="markup-limit", file=filename,
                            message="Document trop complexe pour le profil statique limité du SDK."))
                    report["findings"].extend(parser.findings)
            except (OSError, ValueError, UnicodeError, RecursionError, KeyError, TypeError, AssertionError):
                report["findings"].append(dict(severity="error", code="read-failed",
                                               message="Lecture HTML impossible ou capture modifiée pendant le contrôle."))
            report["checks"]["html-profile"] = (
                "failed" if any(item["severity"] == "error" for item in report["findings"])
                else "warnings" if report["findings"] else "passed"
            )
            raster_files = [(name, digest) for name, digest in sorted(declared.items())
                            if name.rsplit(".", 1)[-1] in RASTER_EXTENSIONS]
            report["checks"]["raster-profile"] = "passed" if raster_files else "not-applicable"
            for filename, digest in raster_files:
                extension = filename.rsplit(".", 1)[-1]
                try:
                    content = read_limited(snapshot / filename, MAX_FILE)
                    if sha256(content).hexdigest() != digest:
                        raise ValueError("file changed")
                    width, height = inspect(extension, content)
                    pixels = width * height
                    report["raster_assets"].append(dict(file=filename, format=extension,
                                                         width=width, height=height, pixels=pixels))
                    report["raster_pixels"] += pixels
                except RasterError as error:
                    report["checks"]["raster-profile"] = "failed"
                    report["findings"].append(dict(severity="error", code=error.code,
                                                   file=filename, message=str(error)))
                except (OSError, ValueError, UnicodeError, RecursionError, KeyError, TypeError, AssertionError):
                    report["checks"]["raster-profile"] = "failed"
                    report["findings"].append(dict(severity="error", code="read-failed", file=filename,
                                                   message="Lecture raster impossible ou empreinte modifiée."))
            if report["raster_pixels"] > MAX_PACKAGE_PIXELS:
                report["checks"]["raster-profile"] = "failed"
                report["findings"].append(dict(severity="error", code="image-budget", message=str(RasterError("image-budget"))))
            try:
                if read_limited(snapshot / "manifest.json", MAX_MANIFEST) != raw or validate_package(snapshot) != package:
                    raise ValueError("package changed")
            except (OSError, ValueError, UnicodeError, RecursionError, KeyError, TypeError, AssertionError):
                report["checks"]["html-profile"] = "failed"
                if raster_files:
                    report["checks"]["raster-profile"] = "failed"
                report["findings"].append(dict(severity="error", code="read-failed",
                                               message="Capture modifiée ou illisible pendant le contrôle."))
    except (OSError, ValueError, UnicodeError, RecursionError) as error:
        report["checks"]["pipeline"] = "failed"
        report["findings"].append(dict(severity="error", code="pipeline-rejected",
                                       message=(str(error) if isinstance(error, (PackageError, SnapshotError)) else
                                                "Paquet ou chemin illisible, lien ou changement détecté. Consulter le diagnostic local.")))
        return report
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Dossier local d'un candidat scellé")
    args = parser.parse_args(argv)
    report = verify(args.folder)
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return int("failed" in report["checks"].values())


if __name__ == "__main__":
    sys.exit(main())
