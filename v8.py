from pathlib import Path
J = Path("TMessagesProj/src/main/java/org/telegram")
P = J / "messenger"

def sub(f, old, new):
    s = f.read_text()
    assert s.count(old) == 1, f"{f.name}: {old!r} x{s.count(old)}"
    f.write_text(s.replace(old, new))

m = P / "Morfy.java"
sub(m, "loadBadges(a);", "sync(a);")
sub(m, "    static void setBadges(", r'''    static final String CHANNEL = "logitelemorfy";
    private static boolean polling;
    interface Done { void done(String error); }
    interface Change { void apply(org.json.JSONObject j) throws Exception; }

    static org.json.JSONObject data() {
        try {
            org.json.JSONObject j = new org.json.JSONObject(store().getString("badges", "{}"));
            if (!j.has("emoji")) j.put("emoji", new org.json.JSONObject().put("crown", "5452008215409629764"));
            if (!j.has("badges")) j.put("badges", new org.json.JSONObject()
                .put("947877479", new org.json.JSONArray().put("crown").put("Разработчик telemorfy")));
            return j;
        } catch (Exception e) { return new org.json.JSONObject(); }
    }
    private static void changed() {
        NotificationCenter.getInstance(UserConfig.selectedAccount)
            .postNotificationName(NotificationCenter.updateInterfaces, MessagesController.UPDATE_MASK_EMOJI_STATUS);
    }
    static void sync(android.app.Activity a) {
        if (polling) return;
        polling = true;
        try {
            org.json.JSONObject j = data();
            if (!store().getBoolean("seed8", false)) {
                if (!j.getJSONObject("badges").has("5636406424")) j.getJSONObject("badges")
                    .put("5636406424", new org.json.JSONArray().put("crown").put("Верифицирован telemorfy"));
                setBadges(j.toString());
                store().edit().putBoolean("seed8", true).apply();
            }
        } catch (Exception e) {}
        final android.os.Handler h = new android.os.Handler(android.os.Looper.getMainLooper());
        h.postDelayed(new Runnable() {
            @Override public void run() {
                fetch(error -> news(a));
                h.postDelayed(this, 30000);
            }
        }, 3000);
    }
    static void fetch(Done d) {
        final int acc = UserConfig.selectedAccount;
        if (!UserConfig.getInstance(acc).isClientActivated()) { d.done("нет аккаунта"); return; }
        final MessagesController mc = MessagesController.getInstance(acc);
        mc.getUserNameResolver().resolve(CHANNEL, id -> {
            if (id == null || id >= 0) { d.done("канал не найден"); return; }
            TLRPC.TL_messages_getHistory req = new TLRPC.TL_messages_getHistory();
            req.peer = mc.getInputPeer(id.longValue());
            req.limit = 20;
            ConnectionsManager.getInstance(acc).sendRequest(req, (response, error) -> AndroidUtilities.runOnUIThread(() -> {
                if (!(response instanceof TLRPC.messages_Messages)) { d.done("нет связи с каналом"); return; }
                for (TLRPC.Message msg : ((TLRPC.messages_Messages) response).messages) {
                    if (msg.message == null || !msg.message.startsWith("TM1\n")) continue;
                    String text = msg.message.substring(4);
                    try {
                        if (!text.equals(store().getString("badges", ""))) { setBadges(text); changed(); }
                    } catch (Exception e) { continue; }
                    break;
                }
                d.done(null);
            }));
        });
    }
    static void publish(Change change, Done d) {
        fetch(problem -> {
            if (problem != null) { d.done(problem); return; }
            try {
                org.json.JSONObject j = data();
                change.apply(j);
                final String json = j.toString();
                if (json.length() > 4000) { d.done("список слишком большой"); return; }
                final int acc = UserConfig.selectedAccount;
                final MessagesController mc = MessagesController.getInstance(acc);
                mc.getUserNameResolver().resolve(CHANNEL, id -> {
                    if (id == null || id >= 0) { d.done("канал не найден"); return; }
                    TLRPC.TL_messages_sendMessage req = new TLRPC.TL_messages_sendMessage();
                    req.peer = mc.getInputPeer(id.longValue());
                    req.message = "TM1\n" + json;
                    req.random_id = new java.util.Random().nextLong();
                    ConnectionsManager.getInstance(acc).sendRequest(req, (response, error) -> {
                        if (response instanceof TLRPC.Updates) mc.processUpdates((TLRPC.Updates) response, false);
                        AndroidUtilities.runOnUIThread(() -> {
                            if (error != null) { d.done(error.text); return; }
                            try { setBadges(json); changed(); d.done(null); }
                            catch (Exception e) { d.done(e.getMessage()); }
                        });
                    });
                });
            } catch (Exception e) { d.done(e.getMessage()); }
        });
    }
    static void setBadges(''')
# импорты для запросов
s = m.read_text()
if "import org.telegram.tgnet" not in s:
    s = s.replace("package org.telegram.messenger;\n", "package org.telegram.messenger;\nimport org.telegram.tgnet.TLRPC;\nimport org.telegram.tgnet.ConnectionsManager;\n", 1)
    m.write_text(s)

# пункт меню в профиле: у всех карточка, у владельца ещё управление
p = J / "ui/ProfileActivity.java"
sub(p, '''if (org.telegram.messenger.UserConfig.getInstance(currentAccount).getClientUserId() == 947877479L && (userId != 0 || chatId != 0)) {
            otherItem.addSubItem(7777, R.drawable.msg_fave, "Верифицировать");''',
'''if ((userId != 0 || chatId != 0) && (org.telegram.messenger.UserConfig.getInstance(currentAccount).getClientUserId() == 947877479L
                || org.telegram.messenger.Morfy.badge(userId != 0 ? userId : -chatId) != null)) {
            otherItem.addSubItem(7777, R.drawable.msg_fave, "telemorfy");''')

(P / "MorfyActivity.java").write_text(r'''package org.telegram.messenger;
import android.widget.*;
import android.graphics.drawable.GradientDrawable;
import org.json.*;

public class MorfyActivity extends android.app.Activity {
    private static final long DEV = 947877479L;
    private static final int BG = 0xFF0F1014, CARD = 0xFF1B1D24, ACCENT = 0xFF8B5CF6, TEXT = 0xFFF4F4F5, HINT = 0xFF8E909A;
    private LinearLayout root, box;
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

    private void render() {
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(14), dp(40), dp(14), dp(40));
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(BG);
        scroll.addView(root);
        box = root;
        TextView head = text("♛ telemorfy", 28, ACCENT);
        head.setPadding(dp(6), 0, 0, dp(6));
        if (target != 0) profile(); else home();
        setContentView(scroll);
    }

    private void home() {
        card("Приватность");
        toggle("read", "Не отправлять прочтение");
        toggle("typing", "Скрывать набор текста");
        toggle("online", "Скрывать онлайн");
        toggle("stories", "Сторис незаметно");
        toggle("keepDeleted", "Сохранять удалённые");
        text("Эти функции нарушают правила Telegram API: возможна блокировка аккаунта.", 12, HINT);

        card("Найти по тегу");
        EditText find = field("Тег из 3 символов");
        button("Открыть профиль", () -> open(value(find).toLowerCase(java.util.Locale.ROOT)));

        card("Связь и обновления");
        toggle("noBridge", "Отключить обход (перезапустить)");
        button("Проверить обновление", () -> { Morfy.recheck(this); toast("Проверяю"); });
        button("Обновить значки сейчас", () -> Morfy.fetch(error -> {
            toast(error == null ? "Значки обновлены" : error);
            if (error == null) render();
        }));

        if (dev()) {
            editor(null);
            emojiCard();
            card("Объявление всем");
            EditText news = field("Текст объявления");
            button("Отправить", () -> {
                String s = value(news);
                if (s.isEmpty()) { toast("Напишите текст"); return; }
                change(j -> j.put("news", new JSONObject().put("at", System.currentTimeMillis()).put("text", s)));
            });
            members();
        }
        box = root;
        text("\ntelemorfy основан на exteraGram: https://github.com/exteraSquad/exteraGram", 12, HINT);
    }

    private void profile() {
        String k = String.valueOf(target);
        JSONObject j = Morfy.data();
        JSONObject all = j.optJSONObject("badges");
        JSONArray badge = all == null ? null : all.optJSONArray(k);
        JSONObject tags = j.optJSONObject("tags");
        String tag = tags == null ? "" : tags.optString(k);
        card("Карточка telemorfy");
        if (badge == null) {
            text("Значка пока нет", 16, HINT);
        } else {
            text(badge.optString(1), 18, TEXT);
            text("ID: " + Math.abs(target), 14, HINT);
        }
        if (!tag.isEmpty()) {
            text("Тег telemorfy: " + tag, 24, ACCENT);
            JSONObject dates = j.optJSONObject("dates");
            if (dates != null && dates.has(k))
                text("Выдан " + new java.text.SimpleDateFormat("dd.MM.yyyy", java.util.Locale.ROOT).format(new java.util.Date(dates.optLong(k))), 14, HINT);
            text("Действует только внутри telemorfy, это не юзернейм Telegram.", 12, HINT);
            button("Копировать тег", () -> {
                ((android.content.ClipboardManager) getSystemService(CLIPBOARD_SERVICE))
                    .setPrimaryClip(android.content.ClipData.newPlainText("tag", tag));
                toast("Скопировано");
            });
        }
        if (!dev()) return;
        editor(k);
        if (!tag.isEmpty()) {
            card("Передать тег");
            EditText to = field("ID нового владельца");
            button("Передать", () -> {
                String n = value(to);
                if (!n.matches("-?[0-9]+")) { toast("Нужен числовой ID"); return; }
                change(x -> {
                    JSONObject t = x.getJSONObject("tags");
                    t.remove(k);
                    put(x, n, t, tag);
                });
            });
        }
    }

    private void editor(String fixed) {
        card(fixed == null ? "Выдать значок и тег" : "Управление");
        EditText id = fixed == null ? field("ID (канал: с минусом, без -100)") : null;
        EditText caption = field("Кем верифицирован");
        text("Значок", 13, HINT);
        final String[] chosen = {"crown"};
        LinearLayout chips = new LinearLayout(this);
        HorizontalScrollView row = new HorizontalScrollView(this);
        row.addView(chips);
        box.addView(row);
        JSONObject emoji = Morfy.data().optJSONObject("emoji");
        java.util.List<Button> all = new java.util.ArrayList<>();
        java.util.Iterator<String> keys = emoji == null ? java.util.Collections.singletonList("crown").iterator() : emoji.keys();
        while (keys.hasNext()) {
            String name = keys.next();
            Button c = new Button(this);
            c.setText(name);
            c.setTextColor(TEXT);
            c.setBackground(shape(name.equals("crown") ? ACCENT : BG));
            c.setOnClickListener(v -> {
                chosen[0] = name;
                for (Button o : all) o.setBackground(shape(o == c ? ACCENT : BG));
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.setMargins(0, dp(4), dp(8), dp(4));
            chips.addView(c, lp);
            all.add(c);
        }
        button("Выдать значок", () -> {
            String k = fixed != null ? fixed : value(id);
            if (!k.matches("-?[0-9]+")) { toast("Нужен числовой ID"); return; }
            String t = value(caption).isEmpty() ? "Верифицирован telemorfy" : value(caption);
            change(j -> j.getJSONObject("badges").put(k, new JSONArray().put(chosen[0]).put(t)));
        });
        button("Забрать значок", () -> {
            String k = fixed != null ? fixed : value(id);
            change(j -> j.getJSONObject("badges").remove(k));
        });
        EditText tag = field("Тег: 3 символа a-z, 0-9, _");
        CheckBox wallet = new CheckBox(this);
        wallet.setText("TON-карта активна и кошелёк привязан (проверено)");
        wallet.setTextColor(TEXT);
        box.addView(wallet);
        button("Выдать тег", () -> {
            String k = fixed != null ? fixed : value(id), v = value(tag).toLowerCase(java.util.Locale.ROOT);
            if (!k.matches("-?[0-9]+")) { toast("Нужен числовой ID"); return; }
            if (!v.matches("[a-z0-9_]{3}")) { toast("Ровно 3 символа"); return; }
            if (!wallet.isChecked()) { toast("Сначала проверьте кошелёк"); return; }
            change(j -> {
                JSONObject t = j.optJSONObject("tags");
                if (t == null) j.put("tags", t = new JSONObject());
                put(j, k, t, v);
            });
        });
        button("Забрать тег", () -> {
            String k = fixed != null ? fixed : value(id);
            change(j -> { if (j.has("tags")) j.getJSONObject("tags").remove(k); });
        });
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

    private void emojiCard() {
        card("Новый значок");
        EditText name = field("Название: crown, heart...");
        EditText id = field("ID премиум-эмодзи");
        button("Сохранить", () -> {
            String n = value(name), e = value(id);
            if (n.isEmpty() || !e.matches("[0-9]+")) { toast("Нужны название и числовой ID"); return; }
            change(j -> j.getJSONObject("emoji").put(n, e));
        });
    }

    private void members() {
        card("Участники");
        JSONObject j = Morfy.data();
        JSONObject all = j.optJSONObject("badges"), tags = j.optJSONObject("tags");
        if (all == null) return;
        java.util.Iterator<String> it = all.keys();
        while (it.hasNext()) {
            String k = it.next();
            JSONArray v = all.optJSONArray(k);
            if (v == null) continue;
            String tag = tags == null ? "" : tags.optString(k);
            button(k + (tag.isEmpty() ? "" : " · " + tag) + "\n" + v.optString(1), () -> {
                target = Long.parseLong(k);
                render();
            });
        }
    }

    private void change(Morfy.Change c) {
        if (busy) return;
        busy = true;
        toast("Отправляю");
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

    private int dp(int v) { return (int) (v * getResources().getDisplayMetrics().density); }
    private static String value(EditText e) { return e.getText().toString().trim(); }
    private void toast(String s) { Toast.makeText(this, s, Toast.LENGTH_SHORT).show(); }
    private GradientDrawable shape(int color) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(color);
        d.setCornerRadius(dp(14));
        return d;
    }
    private void card(String title) {
        box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(16), dp(14), dp(16), dp(14));
        box.setBackground(shape(CARD));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, dp(8), 0, dp(8));
        root.addView(box, lp);
        text(title, 17, ACCENT);
    }
    private TextView text(String s, int size, int color) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(size);
        t.setTextColor(color);
        t.setPadding(0, dp(3), 0, dp(3));
        box.addView(t);
        return t;
    }
    private EditText field(String hint) {
        EditText e = new EditText(this);
        e.setHint(hint);
        e.setSingleLine(true);
        e.setTextColor(TEXT);
        e.setHintTextColor(HINT);
        e.setBackground(shape(BG));
        e.setPadding(dp(12), dp(12), dp(12), dp(12));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, dp(6), 0, dp(2));
        box.addView(e, lp);
        return e;
    }
    private void button(String s, Runnable r) {
        Button b = new Button(this);
        b.setText(s);
        b.setAllCaps(false);
        b.setTextColor(TEXT);
        b.setBackground(shape(ACCENT));
        b.setOnClickListener(v -> r.run());
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, dp(6), 0, 0);
        box.addView(b, lp);
    }
    private void toggle(String key, String s) {
        Switch w = new Switch(this);
        w.setText(s);
        w.setTextColor(TEXT);
        w.setPadding(0, dp(10), 0, dp(10));
        w.setChecked(Morfy.on(key));
        w.setOnCheckedChangeListener((v, x) -> getSharedPreferences("morfy", 0).edit().putBoolean(key, x).apply());
        box.addView(w);
    }
}
''')
