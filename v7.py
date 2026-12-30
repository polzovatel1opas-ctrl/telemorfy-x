from pathlib import Path
P = Path("TMessagesProj/src/main/java/org/telegram/messenger")

def sub(f, old, new):
    s = f.read_text()
    assert s.count(old) == 1, f"{f.name}: {old!r} x{s.count(old)}"
    f.write_text(s.replace(old, new))

m = P / "Morfy.java"
sub(m, "static void loadBadges() {", "static void loadBadges(android.app.Activity a) {")
sub(m, "loadBadges();", "loadBadges(a);")
post = ".postNotificationName(NotificationCenter.updateInterfaces, MessagesController.UPDATE_MASK_EMOJI_STATUS));"
sub(m, post, post + "\n                AndroidUtilities.runOnUIThread(() -> news(a));")
# тег виден в подписи значка
sub(m, "b.getString(1)};", '''b.getString(1) + (j.has("tags") && j.getJSONObject("tags").has(String.valueOf(id))
                ? " · тег telemorfy: " + j.getJSONObject("tags").getString(String.valueOf(id)) : "")};''')
sub(m, "    static void setBadges(", '''    static void news(android.app.Activity a) {
        try {
            org.json.JSONObject n = badges.getJSONObject("news");
            long at = n.getLong("at");
            if (a.isFinishing() || at <= store().getLong("news_seen", 0)) return;
            store().edit().putLong("news_seen", at).apply();
            new android.app.AlertDialog.Builder(a).setTitle("Объявление telemorfy")
                .setMessage(n.getString("text")).setPositiveButton("Ок", null).show();
        } catch (Exception e) {}
    }
    static void setBadges(''')

q = P / "MorfyActivity.java"
a = '        title("Связь и обновления");'
sub(q, a, '''        title("Теги telemorfy");
        EditText find = field("Тег из 3 символов");
        button("Открыть профиль по тегу", () -> open(value(find).toLowerCase(java.util.Locale.ROOT)));

''' + a)
a = '        title("Прокси для всех");'
sub(q, a, '''        title("Тег из 3 символов");
        tagControls(null);

        title("Объявление всем");
        EditText news = field("Текст объявления");
        button("Отправить всем", () -> {
            String s = value(news);
            if (s.isEmpty()) { toast("Напишите текст"); return; }
            badges(j -> j.put("news", new JSONObject().put("at", System.currentTimeMillis()).put("text", s)));
        });

''' + a)
a = 'button("Забрать значок", () -> take(channel));'
sub(q, a, a + '\n        title("Тег из 3 символов");\n        tagControls(channel);')
a = "    private void developer() {"
sub(q, a, '''    private void tagControls(Boolean fixed) {
        EditText tag = field("Тег: латиница, цифры, _");
        CheckBox wallet = new CheckBox(this);
        wallet.setText("Я проверил: TON-карта активна, кошелёк привязан");
        l.addView(wallet);
        for (boolean channel : fixed == null ? new boolean[]{false, true} : new boolean[]{fixed}) {
            String who = fixed != null ? "" : channel ? " каналу" : " человеку";
            button("Выдать тег" + who, () -> {
                String k = key(channel), v = value(tag).toLowerCase(java.util.Locale.ROOT);
                if (k == null) return;
                if (!v.matches("[a-z0-9_]{3}")) { toast("Ровно 3 символа: a-z, 0-9, _"); return; }
                if (!wallet.isChecked()) { toast("Сначала проверьте кошелёк"); return; }
                badges(j -> {
                    JSONObject tags = j.optJSONObject("tags");
                    if (tags == null) j.put("tags", tags = new JSONObject());
                    java.util.Iterator<String> it = tags.keys();
                    while (it.hasNext()) {
                        String other = it.next();
                        if (!other.equals(k) && tags.getString(other).equals(v)) throw new Exception("тег занят");
                    }
                    tags.put(k, v);
                    JSONObject b = j.getJSONObject("badges");
                    if (!b.has(k)) b.put(k, new JSONArray().put("crown").put("Участник telemorfy"));
                });
            });
            button("Забрать тег" + who, () -> {
                String k = key(channel);
                if (k != null) badges(j -> { if (j.has("tags")) j.getJSONObject("tags").remove(k); });
            });
        }
    }

    private void open(String tag) {
        try {
            JSONObject tags = new JSONObject(getSharedPreferences("morfy", 0).getString("badges", "{}")).getJSONObject("tags");
            java.util.Iterator<String> it = tags.keys();
            while (it.hasNext()) {
                String k = it.next();
                if (!tags.getString(k).equals(tag)) continue;
                String link = k.startsWith("-") ? "tg://openmessage?chat_id=" + k.substring(1) : "tg://openmessage?user_id=" + k;
                startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(link))
                    .setPackage(getPackageName()));
                return;
            }
        } catch (Exception e) {}
        toast("Тег не найден");
    }

''' + a)
