import json, os, re, zipfile
from pathlib import Path
M = Path("TMessagesProj/src/main")
J = M / "java"
P = J / "org/telegram/messenger"

def sub(f, old, new):
    s = f.read_text()
    assert s.count(old) == 1, f"{f.name}: {old!r}"
    f.write_text(s.replace(old, new))

z = zipfile.ZipFile("../assets.zip")
def asset(name):
    return z.read(next(n for n in z.namelist() if n.endswith(name)))

(M / "res/drawable-nodpi").mkdir(parents=True, exist_ok=True)
(M / "res/drawable-nodpi/morfy_icon.png").write_bytes(asset("icon.png"))
for f in [M / "AndroidManifest.xml", *Path("TMessagesProj/config").glob("*/AndroidManifest.xml")]:
    f.write_text(re.sub(r'@mipmap/ic_launcher(_round)?"', '@drawable/morfy_icon"', f.read_text()))

cfg = J / "com/exteragram/messenger/ExteraConfig.kt"
sub(cfg, "downloadSpeedBoost by IntegerPref(0)", "downloadSpeedBoost by IntegerPref(2)")
sub(cfg, "uploadSpeedBoost by BooleanPref(false)", "uploadSpeedBoost by BooleanPref(true)")
sub(cfg, "forceSnow by BooleanPref(false)", "forceSnow by BooleanPref(true)")

ids = ", ".join(x + "L" for x in "947877479".split(",") if x)
b = J / "com/exteragram/messenger/badges/BadgesController.kt"
old = "        try {\n            val (id, isUser) = when (obj) {"
sub(b, old, '''        if (obj is TLRPC.User && obj.id in listOf<Long>(%s)) {
            return BadgeDTO(5452008215409629764L, "Разработчик telemorfy. Отметка telemorfy, не Telegram")
        }
''' % ids + old)

c = P.parent / "tgnet/ConnectionsManager.java"
ghost = '''if (org.telegram.messenger.Morfy.on("read") && (object instanceof TLRPC.TL_messages_readHistory
                || object instanceof TLRPC.TL_channels_readHistory)) return;
        if (org.telegram.messenger.Morfy.on("typing") && (object instanceof TLRPC.TL_messages_setTyping
                || object instanceof TLRPC.TL_messages_setEncryptedTyping)) return;
        if (org.telegram.messenger.Morfy.on("online") && object instanceof org.telegram.tgnet.tl.TL_account.updateStatus)
            ((org.telegram.tgnet.tl.TL_account.updateStatus) object).offline = true;
        '''
c.write_text(re.sub(r'if \(org\.telegram\.messenger\.Morfy\.on\("ghost"\)\).*?(?=if \(org\.telegram\.messenger\.Morfy\.on\("stories"\))',
    lambda m: ghost, c.read_text(), flags=re.S))
sub(P / "MorfyActivity.java", 'add("ghost", "Призрак: прочтение, набор, онлайн");',
    'add("read", "Не отправлять прочтение");\n        add("typing", "Скрывать набор текста");\n        add("online", "Скрывать онлайн");')

code = r'''public class Morfy {
    private static boolean checked;
    static String get(String u) throws Exception {
        try (java.util.Scanner s = new java.util.Scanner(new java.net.URL(u).openStream(), "UTF-8")) {
            return s.useDelimiter("\\A").hasNext() ? s.next() : "";
        }
    }
    public static void start(android.app.Activity a) {
        if (checked) return;
        checked = true;
        new Thread(() -> {
            try {
                String list = get("https://raw.githubusercontent.com/@REPO@/main/proxies.txt").trim();
                if (!list.isEmpty() && !on("noBridge")) AndroidUtilities.runOnUIThread(() -> {
                    SharedConfig.loadProxyList();
                    for (String line : ("tg://socks?server=127.0.0.1&port=1080\n" + list).split("\n")) {
                        org.telegram.utils.proxy.ProxySettings s =
                            org.telegram.utils.proxy.ProxySettings.fromUri(android.net.Uri.parse(line.trim()));
                        if (s != null) SharedConfig.proxyList.add(new SharedConfig.ProxyInfo(s));
                    }
                    SharedConfig.proxyRotationEnabled = true;
                });
            } catch (Exception e) {}
            try {
                String tag = new org.json.JSONObject(get("https://api.github.com/repos/@REPO@/releases/latest")).getString("tag_name");
                if (Integer.parseInt(tag.substring(1)) <= @RUN@) return;
                a.runOnUiThread(() -> {
                    if (!a.isFinishing()) new android.app.AlertDialog.Builder(a)
                        .setTitle("Вышло обновление telemorfy")
                        .setPositiveButton("Скачать", (d, w) -> a.startActivity(new android.content.Intent(
                            android.content.Intent.ACTION_VIEW,
                            android.net.Uri.parse("https://github.com/@REPO@/releases/latest/download/telemorfy.apk"))))
                        .setNegativeButton("Позже", null).show();
                });
            } catch (Exception e) {}
        }).start();
    }
'''
code = code.replace("@REPO@", os.environ["GITHUB_REPOSITORY"]).replace("@RUN@", os.environ["GITHUB_RUN_NUMBER"])
sub(P / "Morfy.java", "public class Morfy {\n", code)
a = "final android.content.SharedPreferences ny = "
sub(J / "org/telegram/ui/LaunchActivity.java", a, "org.telegram.messenger.Morfy.start(this);\n        " + a)

keys = {"background": "windowBackgroundWhite actionBarDefault chat_messagePanelBackground",
        "bubble_in": "chat_inBubble", "bubble_out": "chat_outBubble",
        "text": "windowBackgroundWhiteBlackText chats_name actionBarDefaultTitle chat_messageTextIn chat_messageTextOut chat_messagePanelText",
        "accent": "chats_actionBackground chat_messagePanelSend windowBackgroundWhiteBlueText4"}
for n, col in json.loads(asset("themes.json")).items():
    txt = "".join(f"{k}={col[g]}\n" for g, v in keys.items() for k in v.split())
    Path(f"telemorfy_{n}.attheme").write_bytes(txt.encode() + b"WPS\n" + asset(f"wall_{n}.png") + b"\nWPE\n")
