from pathlib import Path
J = Path("TMessagesProj/src/main/java/org/telegram")

def sub(f, old, new):
    s = f.read_text()
    assert s.count(old) == 1, f"{f.name}: {old!r} x{s.count(old)}"
    f.write_text(s.replace(old, new))

sub(J / "messenger/Morfy.java", "    static void setBadges(", '''    public static String tag(long id) {
        org.json.JSONObject t = data().optJSONObject("tags");
        String v = t == null ? "" : t.optString(String.valueOf(id));
        return v.isEmpty() ? null : v;
    }
    static void setBadges(''')

p = J / "ui/ProfileActivity.java"
# строка есть, даже если обычного юзернейма нет
sub(p, "if (user != null && username != null) {\n                    usernameRow = rowCount++;",
    "if (user != null && (username != null || org.telegram.messenger.Morfy.tag(user.id) != null)) {\n                    usernameRow = rowCount++;")
a = "containsQr = !myProfile;\n                        } else if (currentChat != null) {"
sub(p, a, '''String morfyTag = org.telegram.messenger.Morfy.tag(userId);
                            if (morfyTag != null) {
                                if (username == null) {
                                    text = morfyTag;
                                    value = "Тег telemorfy";
                                } else {
                                    value = value + " · telemorfy: " + morfyTag;
                                }
                            }
                            ''' + a)
# нажатие открывает карточку
a = "} else if (position == usernameRow) {\n                processOnClickOrPress(position, view, x, y);"
sub(p, a, '''} else if (position == usernameRow && userId != 0 && org.telegram.messenger.Morfy.tag(userId) != null) {
                getParentActivity().startActivity(new android.content.Intent(getParentActivity(), org.telegram.messenger.MorfyActivity.class)
                    .putExtra("target", userId));
            ''' + a)
