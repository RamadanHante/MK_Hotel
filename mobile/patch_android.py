"""Run once after `flutter create`: adds internet permission + allows http:// servers, removes the default test."""
import os

m = "android/app/src/main/AndroidManifest.xml"
s = open(m, encoding="utf-8").read()
if "android.permission.INTERNET" not in s:
    s = s.replace("<application", '<uses-permission android:name="android.permission.INTERNET"/>\n    <application', 1)
if "usesCleartextTraffic" not in s:
    s = s.replace("<application", '<application android:usesCleartextTraffic="true"', 1)
open(m, "w", encoding="utf-8").write(s)
if os.path.exists("test/widget_test.dart"):
    os.remove("test/widget_test.dart")
print("Android manifest patched.")
