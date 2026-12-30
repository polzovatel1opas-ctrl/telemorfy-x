import os, re
from pathlib import Path
J = Path("TMessagesProj/src/main/java")

def sub(f, old, new):
    s = f.read_text()
    assert s.count(old) == 1, f"{f.name}: {old!r}"
    f.write_text(s.replace(old, new))

java = r'''public class Morfy {
    private static volatile org.json.JSONObject badges;
    private static android.content.SharedPreferences store() {
        return ApplicationLoader.applicationContext.getSharedPreferences("morfy", 0);
    }
    public static String[] badge(long id) {
        try {
            org.json.JSONObject j = badges;
            if (j == null) badges = j = new org.json.JSONObject(store().getString("badges", "{}"));
            org.json.JSONArray b = j.getJSONObject("badges").optJSONArray(String.valueOf(id));
            if (b == null) return null;
            return new String[]{j.getJSONObject("emoji").getString(b.getString(0)), b.getString(1)};
        } catch (Exception e) { return null; }
    }
    static void loadBadges() {
        new Thread(() -> {
            try (java.util.Scanner s = new java.util.Scanner(new java.net.URL(
                    "https://raw.githubusercontent.com/@REPO@/main/badges.json").openStream(), "UTF-8")) {
                String text = s.useDelimiter("\\A").next();
                org.json.JSONObject j = new org.json.JSONObject(text);
                store().edit().putString("badges", text).apply();
                badges = j;
                AndroidUtilities.runOnUIThread(() -> NotificationCenter.getInstance(UserConfig.selectedAccount)
                    .postNotificationName(NotificationCenter.updateInterfaces, MessagesController.UPDATE_MASK_EMOJI_STATUS));
            } catch (Exception e) {}
        }).start();
    }
'''.replace("@REPO@", os.environ["GITHUB_REPOSITORY"])
m = J / "org/telegram/messenger/Morfy.java"
sub(m, "public class Morfy {\n", java)
sub(m, "checked = true;\n", "checked = true;\n        loadBadges();\n")

b = J / "com/exteragram/messenger/badges/BadgesController.kt"
s, n = re.subn(r'if \(obj is TLRPC\.User && obj\.id in listOf<Long>\(.*?\n        }\n',
    lambda x: '''val morfyId = if (obj is TLRPC.User) obj.id else if (obj is TLRPC.Chat) -obj.id else 0L
        org.telegram.messenger.Morfy.badge(morfyId)?.let { return BadgeDTO(it[0].toLong(), it[1]) }
''', b.read_text(), flags=re.S)
assert n == 1, "старый значок не найден"
b.write_text(s)

# по нажатию на наш значок: подпись вместо окна доната
sub(b, "        user ?: return\n        val isDev = isDeveloper(user)\n", '''        user ?: return
        if (org.telegram.messenger.Morfy.badge(user.id) != null) {
            val mine = getBadge(user) ?: return
            showBadgeBulletin(fragment, mine, formatBadgeText(mine, UserObject.getUserName(user), ""), resourcesProvider, fragment.currentAccount, null, null)
            return
        }
        val isDev = isDeveloper(user)
''')
sub(b, "val btn = showButton ?: !(isExtera || isTrusted)",
    "val btn = org.telegram.messenger.Morfy.badge(-chat.id) == null && (showButton ?: !(isExtera || isTrusted))")
