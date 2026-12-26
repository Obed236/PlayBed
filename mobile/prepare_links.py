"""Add narrowly scoped HTTPS app links to Capacitor-generated native projects."""
from pathlib import Path
import plistlib
import re
import xml.etree.ElementTree as ET

MOBILE = Path(__file__).resolve().parent
NS = "http://schemas.android.com/apk/res/android"
A = "{" + NS + "}"
HOST = "playbed.fr"
PATH = "/mobile/invitation/"

def android(root=MOBILE):
    path = root / "android/app/src/main/AndroidManifest.xml"
    if not path.exists():
        return
    ET.register_namespace("android", NS)
    tree = ET.parse(path)
    activity = next(a for a in tree.findall("application/activity")
                    if a.get(A+"name", "").endswith("MainActivity"))
    for intent in activity.findall("intent-filter"):
        if any(d.get(A+"host")==HOST and d.get(A+"pathPrefix")==PATH
               for d in intent.findall("data")):
            return
    intent = ET.SubElement(activity, "intent-filter", {A+"autoVerify": "true"})
    ET.SubElement(intent, "action", {A+"name":"android.intent.action.VIEW"})
    for name in ("DEFAULT", "BROWSABLE"):
        ET.SubElement(intent, "category", {A+"name":"android.intent.category."+name})
    ET.SubElement(intent,"data",{A+"scheme":"https",A+"host":HOST,A+"pathPrefix":PATH})
    ET.indent(tree, space="    ")
    tree.write(path,encoding="utf-8",xml_declaration=True)

def ios(root=MOBILE):
    app=root/"ios/App/App"
    if not app.exists():
        return
    path=app/"App.entitlements"
    value=plistlib.loads(path.read_bytes()) if path.exists() else {}
    domains=value.setdefault("com.apple.developer.associated-domains",[])
    if "applinks:"+HOST not in domains:
        domains.append("applinks:"+HOST)
    path.write_bytes(plistlib.dumps(value))
    project=app.parent/"App.xcodeproj/project.pbxproj"
    text=project.read_text()
    if "CODE_SIGN_ENTITLEMENTS = App/App.entitlements;" not in text:
        pattern=r"(?m)^(\s*)PRODUCT_BUNDLE_IDENTIFIER = fr\.playbed\.app;"
        text,count=re.subn(pattern,r"\1CODE_SIGN_ENTITLEMENTS = App/App.entitlements;\n\1PRODUCT_BUNDLE_IDENTIFIER = fr.playbed.app;",text)
        if count!=2:
            raise RuntimeError("Verify the iOS app target's Debug and Release settings in Xcode.")
        project.write_text(text)

if __name__=="__main__":
    android();ios()
