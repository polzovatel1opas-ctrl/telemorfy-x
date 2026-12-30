import os
from pathlib import Path
P = Path("TMessagesProj/src/main/java/org/telegram/messenger")

def sub(f, old, new):
    s = f.read_text()
    assert s.count(old) == 1, f"{f.name}: {old!r}"
    f.write_text(s.replace(old, new))

m = P / "Morfy.java"
sub(m, "public class Morfy {\n", '''public class Morfy {
    static void setBadges(String text) throws Exception {
        badges = new org.json.JSONObject(text);
        store().edit().putString("badges", text).apply();
    }
    static void recheck(android.app.Activity a) {
        checked = false;
        start(a);
    }
''')

code = r'''package org.telegram.messenger;
import android.widget.*;
import java.net.*;
import org.json.*;

public class MorfyActivity extends android.app.Activity {
    private static final long DEV = 947877479L;
    private static final String API = "https://api.github.com/repos/@REPO@/contents/";
    private LinearLayout l;
    private EditText token, id, name, emojiId, text, proxies;
    private TextView list;

    private interface Edit { String apply(String old) throws Exception; }
    private interface Change { void apply(JSONObject j) throws Exception; }

    @Override protected void onCreate(android.os.Bundle b) {
        super.onCreate(b);
        ApplicationLoader.postInitApplication();
        l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(48, 96, 48, 96);
        ScrollView scroll = new ScrollView(this);
        scroll.addView(l);

        title("Приватность");
        toggle("read", "Не отправлять прочтение");
        toggle("typing", "Скрывать набор текста");
        toggle("online", "Скрывать онлайн");
        toggle("stories", "Сторис незаметно");
        toggle("keepDeleted", "Сохранять удалённые");
        label("Эти функции нарушают правила Telegram API: аккаунт могут заблокировать.");

        title("Связь и обновления");
        toggle("noBridge", "Отключить обход (перезапустить)");
        button("Проверить обновление", () -> {
            Morfy.recheck(this);
            toast("Проверяю. Если есть новая версия, появится окно");
        });

        if (UserConfig.getInstance(UserConfig.selectedAccount).getClientUserId() == DEV) developer();

        label("\ntelemorfy основан на exteraGram: https://github.com/exteraSquad/exteraGram");
        setContentView(scroll);
    }

    private void developer() {
        title("Разработчик");
        token = field("GitHub токен (хранится только на этом телефоне)");
        token.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        token.setText(getSharedPreferences("morfy_dev", 0).getString("token", ""));

        title("Значки");
        id = field("ID человека или канала");
        name = field("Эмодзи: crown, heart, puzzle...");
        text = field("Подпись (пусто: Верифицирован telemorfy)");
        button("Выдать человеку", () -> give(false));
        button("Выдать каналу", () -> give(true));
        button("Забрать у человека", () -> take(false));
        button("Забрать у канала", () -> take(true));
        emojiId = field("ID премиум-эмодзи");
        button("Сохранить эмодзи под этим названием", () -> {
            String n = value(name), e = value(emojiId);
            if (n.isEmpty() || !e.matches("[0-9]+")) { toast("Нужны название и числовой ID"); return; }
            badges(j -> j.getJSONObject("emoji").put(n, e));
        });
        list = label("");
        button("Показать список", () -> list.setText(getSharedPreferences("morfy", 0).getString("badges", "{}")));

        title("Прокси для всех");
        proxies = field("Ссылки tg://proxy, по одной на строку");
        proxies.setSingleLine(false);
        button("Опубликовать прокси", () -> {
            String p = value(proxies);
            if (!p.startsWith("tg://") && !p.startsWith("https://t.me/")) { toast("Вставьте ссылки прокси"); return; }
            publish("proxies.txt", old -> p + "\n", done -> {});
        });
    }

    private String key(boolean channel) {
        String v = value(id);
        if (channel && v.startsWith("-100")) v = v.substring(4);
        if (v.startsWith("-")) v = v.substring(1);
        if (!v.matches("[0-9]+")) { toast("Введите числовой ID"); return null; }
        return channel ? "-" + v : v;
    }

    private void give(boolean channel) {
        String k = key(channel);
        if (k == null) return;
        String n = value(name).isEmpty() ? "crown" : value(name);
        String t = value(text).isEmpty() ? "Верифицирован telemorfy" : value(text);
        badges(j -> {
            if (!j.getJSONObject("emoji").has(n)) throw new Exception("нет эмодзи " + n);
            j.getJSONObject("badges").put(k, new JSONArray().put(n).put(t));
        });
    }

    private void take(boolean channel) {
        String k = key(channel);
        if (k != null) badges(j -> j.getJSONObject("badges").remove(k));
    }

    private void badges(Change c) {
        publish("badges.json", old -> {
            JSONObject j = new JSONObject(old);
            c.apply(j);
            return j.toString(2);
        }, done -> {
            try { Morfy.setBadges(done); } catch (Exception e) {}
        });
    }

    private void publish(String file, Edit edit, java.util.function.Consumer<String> after) {
        String t = value(token);
        if (t.isEmpty()) { toast("Сначала вставьте токен"); return; }
        getSharedPreferences("morfy_dev", 0).edit().putString("token", t).apply();
        new Thread(() -> {
            try {
                JSONObject cur = new JSONObject(request("GET", file, t, null));
                String old = new String(android.util.Base64.decode(cur.getString("content"), android.util.Base64.DEFAULT), "UTF-8");
                String next = edit.apply(old);
                JSONObject body = new JSONObject()
                    .put("message", "update " + file + " [skip ci]")
                    .put("sha", cur.getString("sha"))
                    .put("content", android.util.Base64.encodeToString(next.getBytes("UTF-8"), android.util.Base64.NO_WRAP));
                request("PUT", file, t, body.toString());
                runOnUiThread(() -> { after.accept(next); toast("Опубликовано"); });
            } catch (Exception e) {
                runOnUiThread(() -> toast("Ошибка: " + e.getMessage()));
            }
        }).start();
    }

    private static String request(String method, String file, String t, String body) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(API + file).openConnection();
        c.setRequestMethod(method);
        c.setRequestProperty("Authorization", "Bearer " + t);
        c.setRequestProperty("Accept", "application/vnd.github+json");
        if (body != null) {
            c.setDoOutput(true);
            c.getOutputStream().write(body.getBytes("UTF-8"));
        }
        int status = c.getResponseCode();
        if (status >= 300) throw new Exception("GitHub " + status);
        try (java.util.Scanner s = new java.util.Scanner(c.getInputStream(), "UTF-8")) {
            return s.useDelimiter("\\A").hasNext() ? s.next() : "";
        }
    }

    private static String value(EditText e) { return e.getText().toString().trim(); }
    private void toast(String s) { Toast.makeText(this, s, Toast.LENGTH_LONG).show(); }
    private TextView label(String s) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setPadding(0, 16, 0, 16);
        l.addView(t);
        return t;
    }
    private void title(String s) { label(s).setTextSize(20); }
    private EditText field(String hint) {
        EditText e = new EditText(this);
        e.setHint(hint);
        e.setSingleLine(true);
        l.addView(e);
        return e;
    }
    private void button(String s, Runnable r) {
        Button b = new Button(this);
        b.setText(s);
        b.setOnClickListener(v -> r.run());
        l.addView(b);
    }
    private void toggle(String key, String s) {
        Switch w = new Switch(this);
        w.setText(s);
        w.setPadding(0, 24, 0, 24);
        w.setChecked(Morfy.on(key));
        w.setOnCheckedChangeListener((v, x) -> getSharedPreferences("morfy", 0).edit().putBoolean(key, x).apply());
        l.addView(w);
    }
}
'''
(P / "MorfyActivity.java").write_text(code.replace("@REPO@", os.environ["GITHUB_REPOSITORY"]))

# tm5: название и текст обновления
import re
for f in Path("TMessagesProj/src/main/res").glob("values*/*.xml"):
    s = f.read_text()
    n = re.sub(r'(<(?:string|item)\b[^>]*>)([^<]*)',
        lambda x: x[1] + re.sub(r'(?<![/@\w.])exteraGram(?![\w/]|\.\w)', 'telemorfy', x[2]), s)
    if n != s:
        f.write_text(n)
sub(m, '.setTitle("Вышло обновление telemorfy")',
    '.setTitle("Вышло обновление telemorfy")\n                        .setMessage("Вышла новая версия")')
