import html, re, urllib.request
from pathlib import Path
P = Path("TMessagesProj/src/main/java/org/telegram/messenger")

def sub(f, old, new):
    s = f.read_text()
    assert s.count(old) == 1, f"{f.name}: {old!r} x{s.count(old)}"
    f.write_text(s.replace(old, new))

# прокси на момент сборки, чтобы было чем подключиться при первом запуске
seed = []
try:
    req = urllib.request.Request("https://t.me/s/ProxyMTProto", headers={"User-Agent": "telemorfy-build"})
    page = html.unescape(urllib.request.urlopen(req, timeout=30).read().decode())
    found = re.findall(r'(?:tg://|https://t\.me/)(?:proxy|socks)\?[A-Za-z0-9%&=._~+/\-]+', page)
    seed = list(dict.fromkeys(found))[-30:]
except Exception as e:
    print("прокси при сборке не получены:", e)
print("вшито прокси:", len(seed))
items = ", ".join('"%s"' % x for x in seed)

m = P / "Morfy.java"
sub(m, "        if (polling) return;\n        polling = true;\n",
    "        if (polling) return;\n        polling = true;\n        startProxies();\n")
sub(m, "    static void setBadges(", '''    private static final String[] SEED = {%s};
    private static final java.util.HashSet<String> added = new java.util.HashSet<>();

    static int proxyCount() { return added.size(); }
    private static void addProxies(java.util.Collection<String> links) {
        if (on("noBridge")) return;
        SharedConfig.loadProxyList();
        for (String link : links) {
            if (added.size() >= 60 || !added.add(link)) continue;
            try {
                org.telegram.utils.proxy.ProxySettings s = org.telegram.utils.proxy.ProxySettings.fromUri(
                    android.net.Uri.parse(link.replace("https://t.me/", "tg://")));
                if (s == null) continue;
                boolean has = false;
                for (SharedConfig.ProxyInfo old : SharedConfig.proxyList) has |= s.equals(old.settings);
                if (!has) SharedConfig.proxyList.add(new SharedConfig.ProxyInfo(s));
            } catch (Exception e) {}
        }
        SharedConfig.proxyRotationEnabled = true;
    }
    private static void startProxies() {
        java.util.LinkedHashSet<String> links = new java.util.LinkedHashSet<>();
        for (String l : store().getString("proxies", "").split("\\n")) if (!l.isEmpty()) links.add(l);
        java.util.Collections.addAll(links, SEED);
        addProxies(links);
        final android.os.Handler h = new android.os.Handler(android.os.Looper.getMainLooper());
        h.postDelayed(new Runnable() {
            @Override public void run() {
                proxies(error -> {});
                h.postDelayed(this, 600000);
            }
        }, 8000);
    }
    private static void collect(String text, java.util.Set<String> out) {
        if (text == null) return;
        java.util.regex.Matcher x = java.util.regex.Pattern.compile(
            "(?:tg://|https://t\\\\.me/)(?:proxy|socks)\\\\?[A-Za-z0-9%%&=._~+/\\\\-]+").matcher(text);
        while (x.find()) out.add(x.group());
    }
    private static Object field(Object o, String name) throws Exception {
        return o == null ? null : o.getClass().getField(name).get(o);
    }
    static void proxies(Done d) {
        final int acc = UserConfig.selectedAccount;
        if (!UserConfig.getInstance(acc).isClientActivated()) { d.done("нет аккаунта"); return; }
        final MessagesController mc = MessagesController.getInstance(acc);
        mc.getUserNameResolver().resolve("ProxyMTProto", id -> {
            if (id == null || id >= 0) { d.done("канал с прокси не найден"); return; }
            TLRPC.TL_messages_getHistory req = new TLRPC.TL_messages_getHistory();
            req.peer = mc.getInputPeer(id.longValue());
            req.limit = 30;
            ConnectionsManager.getInstance(acc).sendRequest(req, (response, error) -> AndroidUtilities.runOnUIThread(() -> {
                if (!(response instanceof TLRPC.messages_Messages)) { d.done("нет связи с каналом"); return; }
                java.util.LinkedHashSet<String> links = new java.util.LinkedHashSet<>();
                for (TLRPC.Message msg : ((TLRPC.messages_Messages) response).messages) {
                    collect(msg.message, links);
                    if (msg.entities != null) for (TLRPC.MessageEntity e : msg.entities) collect(e.url, links);
                    try {
                        Object rows = field(field(msg, "reply_markup"), "rows");
                        if (rows != null) for (Object row : (java.util.List<?>) rows)
                            for (Object button : (java.util.List<?>) field(row, "buttons"))
                                try { collect((String) field(button, "url"), links); } catch (Exception ignore) {}
                    } catch (Exception ignore) {}
                }
                if (links.isEmpty()) { d.done("в канале не нашлось ссылок"); return; }
                store().edit().putString("proxies", android.text.TextUtils.join("\\n", links)).apply();
                addProxies(links);
                d.done(null);
            }));
        });
    }
    static void setBadges(''' % items)

(P / "MorfyActivity.java").write_text(r'''package org.telegram.messenger;
import android.app.AlertDialog;
import android.widget.*;
import android.view.View;
import org.json.*;
import org.telegram.ui.ActionBar.Theme;

public class MorfyActivity extends android.app.Activity {
    private static final long DEV = 947877479L;
    private LinearLayout root;
    private long target;
    private boolean busy;

    @Override protected void onCreate(android.os.Bundle b) {
        super.onCreate(b);
        ApplicationLoader.postInitApplication();
        target = getIntent().getLongExtra("target", 0);
        render();
        Morfy.fetch(error -> { if (error == null && !isFinishing()) render(); });
    }

    private boolean dev() { return UserConfig.getInstance(UserConfig.selectedAccount).getClientUserId() == DEV; }
    private static int color(int key) { return Theme.getColor(key); }

    private void render() {
        LinearLayout page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setBackgroundColor(color(Theme.key_windowBackgroundGray));
        page.setFitsSystemWindows(true);
        getWindow().setStatusBarColor(color(Theme.key_actionBarDefault));

        TextView bar = new TextView(this);
        bar.setText("←    " + (target != 0 ? "Профиль telemorfy" : "telemorfy"));
        bar.setTextSize(20);
        bar.setTextColor(color(Theme.key_actionBarDefaultTitle));
        bar.setBackgroundColor(color(Theme.key_actionBarDefault));
        bar.setPadding(dp(18), dp(16), dp(18), dp(16));
        bar.setOnClickListener(v -> onBackPressed());
        page.addView(bar);

        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        ScrollView scroll = new ScrollView(this);
        scroll.addView(root);
        page.addView(scroll, new LinearLayout.LayoutParams(-1, -1));
        if (target != 0) profile(); else home();
        setContentView(page);
    }

    private void home() {
        header("Приватность");
        toggle("read", "Не отправлять прочтение", false);
        toggle("typing", "Скрывать набор текста", false);
        toggle("online", "Скрывать онлайн", false);
        toggle("stories", "Сторис незаметно", false);
        toggle("keepDeleted", "Сохранять удалённые", false);
        note("Эти функции нарушают правила Telegram API: возможна блокировка аккаунта.");

        header("Обход блокировок");
        toggle("noBridge", "Обход включён", true);
        row("Обновить прокси", "Добавлено: " + Morfy.proxyCount(), () -> Morfy.proxies(error -> {
            toast(error == null ? "Прокси обновлены" : error);
            if (error == null) render();
        }));
        note("После выключения обхода перезапустите приложение.");

        header("Теги и значки");
        row("Найти по тегу", "", () -> ask("Тег из 3 символов", "", s -> open(s.toLowerCase(java.util.Locale.ROOT))));
        row("Обновить значки", "", () -> Morfy.fetch(error -> {
            toast(error == null ? "Готово" : error);
            if (error == null) render();
        }));
        row("Проверить обновление", "", () -> { Morfy.recheck(this); toast("Проверяю"); });

        if (dev()) {
            header("Управление");
            row("Выдать значок или тег", "", () -> ask("ID (канал: с минусом, без -100)", "", s -> {
                if (!s.matches("-?[0-9]+")) { toast("Нужен числовой ID"); return; }
                target = Long.parseLong(s);
                render();
            }));
            row("Новый значок", "", () -> ask("Название: crown, heart...", "", name ->
                ask("ID премиум-эмодзи", "", id -> {
                    if (!id.matches("[0-9]+")) { toast("Нужен числовой ID"); return; }
                    change(j -> j.getJSONObject("emoji").put(name, id));
                })));
            row("Объявление всем", "", () -> ask("Текст объявления", "", s ->
                change(j -> j.put("news", new JSONObject().put("at", System.currentTimeMillis()).put("text", s)))));

            header("Участники");
            JSONObject j = Morfy.data();
            JSONObject all = j.optJSONObject("badges"), tags = j.optJSONObject("tags");
            if (all != null) {
                java.util.Iterator<String> it = all.keys();
                while (it.hasNext()) {
                    String k = it.next();
                    JSONArray v = all.optJSONArray(k);
                    if (v == null) continue;
                    String tag = tags == null ? "" : tags.optString(k);
                    row(v.optString(1), tag.isEmpty() ? k : tag + " · " + k, () -> {
                        target = Long.parseLong(k);
                        render();
                    });
                }
            }
        }
        note("telemorfy основан на exteraGram: https://github.com/exteraSquad/exteraGram");
    }

    private void profile() {
        String k = String.valueOf(target);
        JSONObject j = Morfy.data();
        JSONObject all = j.optJSONObject("badges"), tags = j.optJSONObject("tags"), dates = j.optJSONObject("dates");
        JSONArray badge = all == null ? null : all.optJSONArray(k);
        String tag = tags == null ? "" : tags.optString(k);

        header("Информация");
        info(badge == null ? "Значка нет" : badge.optString(1), "Статус telemorfy");
        info(String.valueOf(Math.abs(target)), "ID");
        if (!tag.isEmpty()) {
            row(tag, "Тег telemorfy · нажмите, чтобы скопировать", () -> {
                ((android.content.ClipboardManager) getSystemService(CLIPBOARD_SERVICE))
                    .setPrimaryClip(android.content.ClipData.newPlainText("tag", tag));
                toast("Скопировано");
            });
            if (dates != null && dates.has(k))
                info(new java.text.SimpleDateFormat("dd.MM.yyyy", java.util.Locale.ROOT).format(new java.util.Date(dates.optLong(k))), "Тег выдан");
            note("Тег действует только внутри telemorfy, это не юзернейм Telegram.");
        }
        if (!dev()) return;

        header("Значок");
        row("Выдать значок", "", this::giveBadge);
        if (badge != null) row("Забрать значок", "", () -> confirm("Забрать значок?", () ->
            change(x -> x.getJSONObject("badges").remove(k))));

        header("Тег");
        row("Выдать тег", "3 символа", () -> ask("Тег: a-z, 0-9, _", "", s -> {
            String v = s.toLowerCase(java.util.Locale.ROOT);
            if (!v.matches("[a-z0-9_]{3}")) { toast("Ровно 3 символа"); return; }
            confirm("TON-карта активна и кошелёк привязан? Вы это проверили?", () -> change(x -> {
                JSONObject t = x.optJSONObject("tags");
                if (t == null) x.put("tags", t = new JSONObject());
                put(x, k, t, v);
            }));
        }));
        if (!tag.isEmpty()) {
            row("Передать тег", "", () -> ask("ID нового владельца", "", n -> {
                if (!n.matches("-?[0-9]+")) { toast("Нужен числовой ID"); return; }
                change(x -> {
                    JSONObject t = x.getJSONObject("tags");
                    t.remove(k);
                    put(x, n, t, tag);
                });
            }));
            row("Забрать тег", "", () -> confirm("Забрать тег?", () ->
                change(x -> x.getJSONObject("tags").remove(k))));
        }
    }

    private void giveBadge() {
        JSONObject emoji = Morfy.data().optJSONObject("emoji");
        java.util.List<String> names = new java.util.ArrayList<>();
        if (emoji != null) {
            java.util.Iterator<String> it = emoji.keys();
            while (it.hasNext()) names.add(it.next());
        }
        if (names.isEmpty()) names.add("crown");
        final String k = String.valueOf(target);
        dialog().setTitle("Какой значок?").setItems(names.toArray(new String[0]), (d, i) ->
            ask("Кем верифицирован", "Верифицирован telemorfy", caption ->
                change(x -> x.getJSONObject("badges").put(k, new JSONArray().put(names.get(i)).put(caption))))).show();
    }

    private static void put(JSONObject j, String k, JSONObject tags, String tag) throws Exception {
        java.util.Iterator<String> it = tags.keys();
        while (it.hasNext()) {
            String other = it.next();
            if (!other.equals(k) && tags.getString(other).equals(tag)) throw new Exception("тег занят");
        }
        tags.put(k, tag);
        JSONObject dates = j.optJSONObject("dates");
        if (dates == null) j.put("dates", dates = new JSONObject());
        dates.put(k, System.currentTimeMillis());
        JSONObject b = j.getJSONObject("badges");
        if (!b.has(k)) b.put(k, new JSONArray().put("crown").put("Участник telemorfy"));
    }

    private void change(Morfy.Change c) {
        if (busy) return;
        busy = true;
        Morfy.publish(c, error -> {
            busy = false;
            toast(error == null ? "Готово" : "Ошибка: " + error);
            if (error == null && !isFinishing()) render();
        });
    }

    private void open(String tag) {
        JSONObject tags = Morfy.data().optJSONObject("tags");
        if (tags != null) {
            java.util.Iterator<String> it = tags.keys();
            while (it.hasNext()) {
                String k = it.next();
                if (!tags.optString(k).equals(tag)) continue;
                String link = k.startsWith("-") ? "tg://openmessage?chat_id=" + k.substring(1) : "tg://openmessage?user_id=" + k;
                startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(link))
                    .setPackage(getPackageName()));
                return;
            }
        }
        toast("Тег не найден");
    }

    @Override public void onBackPressed() {
        if (target != 0 && getIntent().getLongExtra("target", 0) == 0) { target = 0; render(); }
        else super.onBackPressed();
    }

    private AlertDialog.Builder dialog() {
        int bg = color(Theme.key_windowBackgroundWhite);
        boolean dark = android.graphics.Color.red(bg) + android.graphics.Color.green(bg) + android.graphics.Color.blue(bg) < 384;
        return new AlertDialog.Builder(this, dark ? android.R.style.Theme_DeviceDefault_Dialog_Alert
            : android.R.style.Theme_DeviceDefault_Light_Dialog_Alert);
    }
    private void ask(String title, String value, java.util.function.Consumer<String> then) {
        AlertDialog.Builder b = dialog();
        EditText e = new EditText(b.getContext());
        e.setText(value);
        b.setTitle(title).setView(e).setNegativeButton("Отмена", null).setPositiveButton("Ок", (d, w) -> {
            String s = e.getText().toString().trim();
            if (!s.isEmpty()) then.accept(s);
        }).show();
    }
    private void confirm(String text, Runnable then) {
        dialog().setMessage(text).setNegativeButton("Нет", null).setPositiveButton("Да", (d, w) -> then.run()).show();
    }

    private int dp(int v) { return (int) (v * getResources().getDisplayMetrics().density); }
    private void toast(String s) { Toast.makeText(this, s, Toast.LENGTH_SHORT).show(); }
    private TextView label(String s, int size, int key) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(size);
        t.setTextColor(color(key));
        return t;
    }
    private void header(String s) {
        TextView t = label(s, 15, Theme.key_windowBackgroundWhiteBlueHeader);
        t.setBackgroundColor(color(Theme.key_windowBackgroundWhite));
        t.setPadding(dp(21), dp(15), dp(21), dp(7));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.topMargin = dp(12);
        root.addView(t, lp);
    }
    private void note(String s) {
        TextView t = label(s, 13, Theme.key_windowBackgroundWhiteGrayText2);
        t.setPadding(dp(21), dp(8), dp(21), dp(8));
        root.addView(t);
    }
    private LinearLayout cell(String title, String sub) {
        LinearLayout c = new LinearLayout(this);
        c.setOrientation(LinearLayout.VERTICAL);
        c.setBackgroundColor(color(Theme.key_windowBackgroundWhite));
        c.setPadding(dp(21), dp(13), dp(21), dp(13));
        c.addView(label(title, 16, Theme.key_windowBackgroundWhiteBlackText));
        if (!sub.isEmpty()) c.addView(label(sub, 13, Theme.key_windowBackgroundWhiteGrayText2));
        root.addView(c);
        return c;
    }
    private void info(String title, String sub) { cell(title, sub); }
    private void row(String title, String sub, Runnable r) {
        LinearLayout c = cell(title, sub);
        android.util.TypedValue v = new android.util.TypedValue();
        getTheme().resolveAttribute(android.R.attr.selectableItemBackground, v, true);
        c.setForeground(getDrawable(v.resourceId));
        c.setOnClickListener(x -> r.run());
    }
    private void toggle(String key, String s, boolean inverted) {
        Switch w = new Switch(this);
        w.setText(s);
        w.setTextSize(16);
        w.setTextColor(color(Theme.key_windowBackgroundWhiteBlackText));
        w.setBackgroundColor(color(Theme.key_windowBackgroundWhite));
        w.setPadding(dp(21), dp(13), dp(21), dp(13));
        w.setChecked(Morfy.on(key) != inverted);
        w.setOnCheckedChangeListener((v, x) -> getSharedPreferences("morfy", 0).edit().putBoolean(key, x != inverted).apply());
        root.addView(w, new LinearLayout.LayoutParams(-1, -2));
    }
}
''')
