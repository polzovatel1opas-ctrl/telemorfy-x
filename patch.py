from pathlib import Path
M = Path("TMessagesProj/src/main")
J = M / "java/org/telegram"
P = J / "messenger"

def sub(f, old, new):
    s = f.read_text()
    assert s.count(old) == 1, f"{f.name}: {old!r}"
    f.write_text(s.replace(old, new))

(P / "Morfy.java").write_text('''package org.telegram.messenger;
public class Morfy {
    private static boolean started;
    public static boolean on(String k) {
        return ApplicationLoader.applicationContext.getSharedPreferences("morfy", 0).getBoolean(k, false);
    }
    public static void init() {
        if (started || ApplicationLoader.applicationContext == null) return;
        android.content.SharedPreferences p = ApplicationLoader.applicationContext.getSharedPreferences("mainconfig", 0);
        if (!on("noBridge")) {
            started = true;
            Bridge.start();
            p.edit().putBoolean("proxy_enabled", true).putString("proxy_ip", "127.0.0.1").putInt("proxy_port", 1080)
                .putString("proxy_user", "").putString("proxy_pass", "").putString("proxy_secret", "").commit();
        } else if ("127.0.0.1".equals(p.getString("proxy_ip", ""))) {
            p.edit().putBoolean("proxy_enabled", false).commit();
        }
    }
}
''')

(P / "MorfyActivity.java").write_text('''package org.telegram.messenger;
import android.widget.*;
public class MorfyActivity extends android.app.Activity {
    private LinearLayout l;
    @Override protected void onCreate(android.os.Bundle b) {
        super.onCreate(b);
        l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(48, 96, 48, 48);
        add("noBridge", "Отключить обход (перезапустить)");
        add("ghost", "Призрак: прочтение, набор, онлайн");
        add("stories", "Сторис незаметно");
        add("keepDeleted", "Сохранять удалённые");
        TextView t = new TextView(this);
        t.setText("Призрак и сохранение удалённых нарушают правила Telegram API: возможна блокировка аккаунта.\\n\\ntelemorfy основан на exteraGram: https://github.com/exteraSquad/exteraGram");
        l.addView(t);
        setContentView(l);
    }
    private void add(String key, String title) {
        Switch s = new Switch(this);
        s.setText(title);
        s.setPadding(0, 24, 0, 24);
        s.setChecked(Morfy.on(key));
        s.setOnCheckedChangeListener((v, x) -> getSharedPreferences("morfy", 0).edit().putBoolean(key, x).apply());
        l.addView(s);
    }
}
''')

(P / "Bridge.java").write_text(r'''package org.telegram.messenger;
import java.io.*;
import java.net.*;
import java.util.*;
import javax.crypto.Cipher;
import javax.crypto.spec.*;
import javax.net.ssl.*;
public class Bridge {
    static final String WORKER = "";
    public static void start() {
        new Thread(() -> {
            try (ServerSocket s = new ServerSocket(1080, 50, InetAddress.getByName("127.0.0.1"))) {
                while (true) { Socket c = s.accept(); new Thread(() -> serve(c)).start(); }
            } catch (Exception e) {}
        }).start();
    }
    static void serve(Socket c) {
        try (Socket client = c) {
            DataInputStream in = new DataInputStream(client.getInputStream());
            OutputStream out = client.getOutputStream();
            in.readByte();
            in.readFully(new byte[in.readUnsignedByte()]);
            out.write(new byte[]{5, 0});
            byte[] h = new byte[4];
            in.readFully(h);
            byte[] a = new byte[h[3] == 1 ? 4 : h[3] == 4 ? 16 : in.readUnsignedByte()];
            in.readFully(a);
            int port = in.readUnsignedShort();
            String host = h[3] == 3 ? new String(a) : InetAddress.getByAddress(a).getHostAddress();
            out.write(new byte[]{5, 0, 0, 1, 0, 0, 0, 0, 0, 0});
            byte[] init = new byte[64];
            in.readFully(init);
            Cipher aes = Cipher.getInstance("AES/CTR/NoPadding");
            aes.init(Cipher.ENCRYPT_MODE, new SecretKeySpec(init, 8, 32, "AES"), new IvParameterSpec(init, 40, 16));
            byte[] p = aes.update(init);
            int dc = (short) ((p[60] & 255) | p[61] << 8);
            SSLSocket ws = route(Math.abs(dc), dc < 0);
            if (ws != null) relay(in, out, ws, init, aes, p[56] & 255);
            else direct(in, out, host, port, init);
        } catch (Exception e) {}
    }
    static SSLSocket route(int dc, boolean media) {
        String host = "kws" + dc + (media ? "-1" : "") + ".web.telegram.org";
        if (dc == 2 || dc == 4)
            for (String sni : new String[]{host, "sprinthost.ru"})
                for (String ip : new String[]{"149.154.167.220", "149.154.167.99"})
                    try { return open(ip, sni, host, "/apiws"); } catch (IOException e) {}
        if (!WORKER.isEmpty() && dc >= 1 && dc <= 5)
            try { return open(WORKER, WORKER, WORKER, "/?dc=" + dc); } catch (IOException e) {}
        return null;
    }
    static SSLSocket open(String ip, String sni, String host, String path) throws IOException {
        Socket raw = new Socket();
        try {
            raw.connect(new InetSocketAddress(ip, 443), 4000);
            raw.setSoTimeout(5000);
            SSLSocket s = (SSLSocket) ((SSLSocketFactory) SSLSocketFactory.getDefault()).createSocket(raw, sni, 443, true);
            s.startHandshake();
            if (!HttpsURLConnection.getDefaultHostnameVerifier().verify(host, s.getSession())) throw new IOException("cert");
            s.getOutputStream().write(("GET " + path + " HTTP/1.1\r\nHost: " + host + "\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                + "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: binary\r\n\r\n").getBytes());
            StringBuilder r = new StringBuilder();
            while (r.indexOf("\r\n\r\n") < 0) {
                int b = s.getInputStream().read();
                if (b < 0 || r.length() > 4096) throw new IOException("eof");
                r.append((char) b);
            }
            if (!r.toString().startsWith("HTTP/1.1 101")) throw new IOException("ws");
            s.setSoTimeout(0);
            return s;
        } catch (IOException e) {
            raw.close();
            throw e;
        }
    }
    static void relay(DataInputStream in, OutputStream out, SSLSocket ws, byte[] init, Cipher aes, int tag) throws IOException {
        try (SSLSocket s = ws) {
            OutputStream w = new BufferedOutputStream(s.getOutputStream());
            DataInputStream r = new DataInputStream(s.getInputStream());
            send(w, 2, init);
            new Thread(() -> {
                try { while (true) send(w, 2, packet(in, aes, tag)); } catch (Exception e) {}
                try { s.close(); } catch (IOException e) {}
            }).start();
            while (true) {
                int op = r.readUnsignedByte() & 15;
                long n = r.readUnsignedByte() & 127;
                if (n == 126) n = r.readUnsignedShort(); else if (n == 127) n = r.readLong();
                if (op == 8 || n < 0 || n > 1 << 24) break;
                byte[] d = new byte[(int) n];
                r.readFully(d);
                if (op == 9) send(w, 10, d); else if (op < 3) out.write(d);
            }
        }
    }
    static byte[] packet(DataInputStream in, Cipher aes, int tag) throws IOException {
        byte[] head = new byte[tag == 0xef ? 1 : 4];
        in.readFully(head);
        byte[] p = aes.update(head);
        int n;
        if (tag != 0xef) n = le(p) & 0x7fffffff;
        else if ((p[0] & 127) == 127) {
            byte[] x = new byte[3];
            in.readFully(x);
            n = le(aes.update(x)) * 4;
            head = new byte[]{head[0], x[0], x[1], x[2]};
        } else n = (p[0] & 127) * 4;
        if (n < 0 || n > 1 << 24) throw new IOException("size");
        byte[] all = Arrays.copyOf(head, head.length + n);
        in.readFully(all, head.length, n);
        aes.update(all, head.length, n);
        return all;
    }
    static int le(byte[] b) {
        int v = 0;
        for (int i = 0; i < b.length; i++) v |= (b[i] & 255) << 8 * i;
        return v;
    }
    static void send(OutputStream w, int op, byte[] d) throws IOException {
        synchronized (w) {
            w.write(0x80 | op);
            if (d.length < 126) w.write(0x80 | d.length);
            else if (d.length < 65536) { w.write(254); w.write(d.length >> 8); w.write(d.length); }
            else { w.write(255); for (int i = 56; i >= 0; i -= 8) w.write((int) ((long) d.length >>> i)); }
            byte[] m = new byte[4], x = d.clone();
            new Random().nextBytes(m);
            for (int i = 0; i < x.length; i++) x[i] ^= m[i & 3];
            w.write(m);
            w.write(x);
            w.flush();
        }
    }
    static void direct(InputStream in, OutputStream out, String host, int port, byte[] init) throws IOException {
        try (Socket s = new Socket()) {
            s.connect(new InetSocketAddress(host, port), 8000);
            s.getOutputStream().write(init);
            new Thread(() -> {
                try { pipe(in, s.getOutputStream()); } catch (IOException e) {}
                try { s.close(); } catch (IOException e) {}
            }).start();
            pipe(s.getInputStream(), out);
        }
    }
    static void pipe(InputStream in, OutputStream out) throws IOException {
        byte[] b = new byte[16384];
        for (int n; (n = in.read(b)) > 0;) out.write(b, 0, n);
    }
}
''')

log = '        if (BuildVars.LOGS_ENABLED) {\n            FileLog.d("send request " + object'
sub(J / "tgnet/ConnectionsManager.java", log, '''        if (org.telegram.messenger.Morfy.on("ghost")) {
            if (object instanceof TLRPC.TL_messages_readHistory
                    || object instanceof TLRPC.TL_channels_readHistory
                    || object instanceof TLRPC.TL_messages_setTyping
                    || object instanceof TLRPC.TL_messages_setEncryptedTyping) return;
            if (object instanceof org.telegram.tgnet.tl.TL_account.updateStatus)
                ((org.telegram.tgnet.tl.TL_account.updateStatus) object).offline = true;
        }
        if (org.telegram.messenger.Morfy.on("stories")
                && (object instanceof org.telegram.tgnet.tl.TL_stories.TL_stories_readStories
                || object instanceof org.telegram.tgnet.tl.TL_stories.TL_stories_incrementStoryViews)) return;
''' + log)

for nxt in ("TL_updateDeleteQuickReplyMessages", "TL_updateChannel"):
    tail = "\n            } else if (baseUpdate instanceof TL_update.%s)" % nxt
    sub(P / "MessagesController.java", "arrayList.addAll(update.messages);" + tail,
        'if (!Morfy.on("keepDeleted")) arrayList.addAll(update.messages);' + tail)

a = "public static void postInitApplication() {"
sub(P / "ApplicationLoader.java", a, a + "\n        Morfy.init();")
c = "protected void onCreate(Bundle savedInstanceState) {"
sub(J / "ui/LaunchActivity.java", c, c + '''
        final android.content.SharedPreferences ny = getSharedPreferences("morfy", 0);
        if (!ny.getBoolean("greeted", false)) new android.os.Handler().postDelayed(() -> {
            if (!isFinishing()) new android.app.AlertDialog.Builder(this)
                .setTitle("С Новым годом! ❄️")
                .setMessage("Это приложение — мой подарок тебе. Пусть мы всегда будем на связи.")
                .setPositiveButton("Спасибо", (d, w) -> ny.edit().putBoolean("greeted", true).apply())
                .show();
        }, 2000);''')
sub(M / "res/values/extera.xml", '>exteraGram</string>', '>telemorfy</string>')
sub(M / "AndroidManifest.xml", "</application>",
'''<activity android:name="org.telegram.messenger.MorfyActivity" android:exported="true"
    android:label="telemorfy: настройки" android:theme="@android:style/Theme.DeviceDefault">
  <intent-filter>
    <action android:name="android.intent.action.MAIN"/>
    <category android:name="android.intent.category.LAUNCHER"/>
  </intent-filter>
</activity>
</application>''')
g = Path("TMessagesProj/google-services.json")
g.write_text(g.read_text().replace("com.exteragram.messenger", "app.telemorfy.client"))
