import re
from pathlib import Path
M = Path("TMessagesProj/src/main")
J = M / "java"
P = J / "org/telegram/messenger"

def sub(f, old, new):
    s = f.read_text()
    assert s.count(old) == 1, f"{f.name}: {old!r} x{s.count(old)}"
    f.write_text(s.replace(old, new))

DEV = "947877479L"

# шапка профиля: пункт меню и значок перед ником
p = J / "org/telegram/ui/ProfileActivity.java"
a = "otherItem.removeAllSubItems();\n        animatingItem = null;\n"
sub(p, a, a + '''        if (org.telegram.messenger.UserConfig.getInstance(currentAccount).getClientUserId() == %s && (userId != 0 || chatId != 0)) {
            otherItem.addSubItem(7777, R.drawable.msg_fave, "Верифицировать");
        }
''' % DEV)
a = "} else if (id == block_contact) {\n                    onBlockContactClicked(false);"
sub(p, a, '''} else if (id == 7777) {
                    getParentActivity().startActivity(new android.content.Intent(getParentActivity(), org.telegram.messenger.MorfyActivity.class)
                        .putExtra("target", userId != 0 ? userId : -chatId));
                ''' + a)

s = p.read_text()
right = "nameTextView.setRightDrawable(rightDrawable1);"
parts = s.split(right)
assert len(parts) == 3, f"имя в профиле: {len(parts) - 1}"
def before(peer):
    return '''if (badge != null && org.telegram.messenger.Morfy.badge(%s) != null) {
                    Drawable mine = getBadgeDrawable(badge, true);
                    if (rightDrawable1 == mine) rightDrawable1 = null;
                    if (rightDrawable2 == mine) rightDrawable2 = null;
                    %s
                }
                ''' % (peer, "%s")
user = before("user.id") % "leftIcon = mine;"
chat = before("-chat.id") % ""
s = parts[0] + user + right + parts[1] + chat + right + parts[2]
a = "                    nameTextView.setLeftDrawable(null);\n                }\n                profileStatusText = appendCommunityHiddenRow"
assert s.count(a) == 1, "имя канала"
s = s.replace(a, '''                    nameTextView.setLeftDrawable(null);
                }
                if (badge != null && org.telegram.messenger.Morfy.badge(-chat.id) != null) {
                    nameTextView.setLeftDrawableOutside(false);
                    nameTextView.setLeftDrawable(getBadgeDrawable(badge, true));
                }
                profileStatusText = appendCommunityHiddenRow''')
p.write_text(s)

# раздел telemorfy в настройках
k = J / "com/exteragram/messenger/preferences/MainPreferencesActivity.kt"
sub(k, "        SOURCE_CODE;\n", "        SOURCE_CODE,\n        TELEMORFY;\n")
a = "        items.add(uButton(PreferenceItem.GENERAL_CATEGORY,"
sub(k, a, '        items.add(uButton(PreferenceItem.TELEMORFY, "telemorfy", R.drawable.msg_fave))\n' + a)
a = "            PreferenceItem.GENERAL_CATEGORY -> presentFragment("
sub(k, a, '''            PreferenceItem.TELEMORFY -> parentActivity?.let {
                it.startActivity(android.content.Intent(it, org.telegram.messenger.MorfyActivity::class.java))
            }
''' + a)

# отдельный значок на рабочем столе убираем
f = M / "AndroidManifest.xml"
s, n = re.subn(r'<activity android:name="org\.telegram\.messenger\.MorfyActivity".*?</activity>',
    '<activity android:name="org.telegram.messenger.MorfyActivity" android:exported="false"\n    android:label="telemorfy" android:theme="@android:style/Theme.DeviceDefault"/>',
    f.read_text(), flags=re.S)
assert n == 1, "манифест"
f.write_text(s)

# экран верификации
q = P / "MorfyActivity.java"
a = '        title("Приватность");'
sub(q, a, '''        long target = getIntent().getLongExtra("target", 0);
        if (target != 0 && UserConfig.getInstance(UserConfig.selectedAccount).getClientUserId() == DEV) {
            verify(target);
            setContentView(scroll);
            return;
        }

''' + a)
a = "    private void developer() {"
sub(q, a, '''    private void verify(long target) {
        boolean channel = target < 0;
        title(channel ? "Верификация канала" : "Верификация");
        label("ID: " + Math.abs(target));
        token = field("GitHub токен");
        token.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        token.setText(getSharedPreferences("morfy_dev", 0).getString("token", ""));
        id = new EditText(this);
        id.setText(String.valueOf(Math.abs(target)));
        name = new EditText(this);
        text = field("Кем верифицирован");
        label("Нажмите на значок, чтобы выдать:");
        JSONObject emoji = null;
        try {
            emoji = new JSONObject(getSharedPreferences("morfy", 0).getString("badges", "{}")).optJSONObject("emoji");
        } catch (JSONException e) {}
        java.util.Iterator<String> keys = emoji == null ? java.util.Collections.singletonList("crown").iterator() : emoji.keys();
        while (keys.hasNext()) {
            String k = keys.next();
            button(k, () -> { name.setText(k); give(channel); });
        }
        button("Забрать значок", () -> take(channel));
    }

''' + a)

# дубли прокси
sub(P / "Morfy.java", "if (s != null) SharedConfig.proxyList.add(new SharedConfig.ProxyInfo(s));",
    '''if (s == null) continue;
                        boolean has = false;
                        for (SharedConfig.ProxyInfo old : SharedConfig.proxyList) has |= s.equals(old.settings);
                        if (!has) SharedConfig.proxyList.add(new SharedConfig.ProxyInfo(s));''')
