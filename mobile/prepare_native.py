"""Reproduce application branding on generated native platforms."""
from pathlib import Path
from PIL import Image, ImageOps
import plistlib
import json
import re
import prepare_links
MOBILE=Path(__file__).resolve().parent
SOURCE=MOBILE.parent/"static/icons"
COLOR="#101013"
VERSION=json.loads((MOBILE/"package.json").read_text())["version"]
if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", VERSION):
    raise ValueError("Invalid mobile version")
major, minor, patch = map(int, VERSION.split("."))
BUILD=major*10000+minor*100+patch
if not 0<BUILD<2100000000:
    raise ValueError("Invalid native build number")
icon=Image.open(SOURCE/"playbed-512.png").convert("RGB")
maskable=Image.open(SOURCE/"playbed-maskable-512.png").convert("RGB")
def resize(image,size):
    return image.resize(size,Image.Resampling.LANCZOS)
def splash(path):
    w,h=Image.open(path).size
    frame=Image.new("RGB",(w,h),COLOR)
    size=round(min(w,h)*.26)
    frame.paste(resize(icon,(size,size)),((w-size)//2,(h-size)//2))
    frame.save(path)
def android():
    res=MOBILE/"android/app/src/main/res"
    if not res.exists():return
    for folder in res.glob("mipmap-*"):
        for path in folder.glob("ic_launcher*.png"):
            size=Image.open(path).size
            image=maskable if "foreground" in path.name else icon
            resize(image,size).save(path)
    for path in res.glob("drawable*/splash.png"):splash(path)
    for color in res.glob("values/ic_launcher_background.xml"):
        color.write_text(color.read_text().replace("#FFFFFF",COLOR))
    # Also set the drawable background used on API 26+ devices.
    bg=res/"drawable/ic_launcher_background.xml"
    if bg.exists():bg.write_text('<?xml version="1.0" encoding="utf-8"?><shape xmlns:android="http://schemas.android.com/apk/res/android"><solid android:color="#101013"/></shape>\n')
    styles=res/"values/styles.xml"
    s=styles.read_text().replace('<item name="android:background">@drawable/splash</item>','<item name="windowSplashScreenBackground">#101013</item>\n        <item name="windowSplashScreenAnimatedIcon">@mipmap/ic_launcher</item>\n        <item name="postSplashScreenTheme">@style/AppTheme.NoActionBar</item>')
    styles.write_text(s)
    manifest=MOBILE/"android/app/src/main/AndroidManifest.xml"
    manifest.write_text(manifest.read_text().replace('android:allowBackup="true"','android:allowBackup="false"\n        android:usesCleartextTraffic="false"'))
    gradle=MOBILE/"android/app/build.gradle"
    gradle_text=re.sub(r'versionName "[^"]+"',f'versionName "{VERSION}"',gradle.read_text())
    gradle.write_text(re.sub(r"versionCode \d+", f"versionCode {BUILD}", gradle_text))
def ios():
    app=MOBILE/"ios/App/App"
    if not app.exists():return
    for path in (app/"Assets.xcassets/AppIcon.appiconset").glob("*.png"):
        resize(icon,Image.open(path).size).save(path)
    for path in (app/"Assets.xcassets/Splash.imageset").glob("*.png"):splash(path)
    info=app/"Info.plist"
    data=plistlib.loads(info.read_bytes())
    data["CFBundleDevelopmentRegion"]="fr"
    info.write_bytes(plistlib.dumps(data,sort_keys=False))
    project=app.parent/"App.xcodeproj/project.pbxproj"
    project_text=re.sub(r"MARKETING_VERSION = [^;]+;", f"MARKETING_VERSION = {VERSION};",project.read_text())
    project.write_text(re.sub(r"CURRENT_PROJECT_VERSION = [^;]+;", f"CURRENT_PROJECT_VERSION = {BUILD};",project_text))
if __name__=="__main__":
    android();ios();prepare_links.android();prepare_links.ios();print("Icônes, écrans d'ouverture et versions natives configurés.")
