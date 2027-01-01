package org.telegram.messenger.mzgram;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.Toast;

import org.json.JSONObject;
import org.telegram.messenger.ApplicationLoader;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

/**
 * BDtel remote settings.
 *
 * Reads config/bdtel.json from the BDtel admin site (GitHub Pages) on app
 * start and applies a few settings: the deleted/edited mark texts, ghost mode,
 * keeping deleted messages, and a one-time notice shown to the user.
 * A network error never blocks or crashes the app: the saved settings stay.
 */
public class BDtelRemote {

    private static final String TAG = "BDtelRemote";
    public static final String CONFIG_URL = "https://behnamk8787-ship-it.github.io/MZGram-Android/config/bdtel.json";
    private static final String PREFERENCES_NAME = "mzgram_config";

    public static void refresh() {
        try {
            Thread t = new Thread(BDtelRemote::run, "BDtelRemote");
            t.setDaemon(true);
            t.start();
        } catch (Throwable e) {
            Log.e(TAG, "start failed", e);
        }
    }

    private static void run() {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(CONFIG_URL).openConnection();
            c.setConnectTimeout(8000);
            c.setReadTimeout(8000);
            c.setRequestMethod("GET");
            c.setRequestProperty("Cache-Control", "no-cache");
            StringBuilder sb = new StringBuilder();
            try (BufferedReader r = new BufferedReader(new InputStreamReader(c.getInputStream(), StandardCharsets.UTF_8))) {
                String line;
                while ((line = r.readLine()) != null) {
                    sb.append(line);
                }
            }
            apply(new JSONObject(sb.toString()));
        } catch (Throwable e) {
            Log.w(TAG, "config fetch failed: " + e);
        } finally {
            if (c != null) {
                c.disconnect();
            }
        }
    }

    private static void apply(JSONObject json) {
        try {
            Context ctx = ApplicationLoader.applicationContext;
            if (ctx == null) {
                return;
            }
            SharedPreferences prefs = ctx.getSharedPreferences(PREFERENCES_NAME, Context.MODE_PRIVATE);
            SharedPreferences.Editor ed = prefs.edit();
            boolean changed = false;

            if (json.has("deleted_mark")) {
                String v = json.optString("deleted_mark", MZGramConfig.DEFAULT_DELETED_MARK);
                ed.putString("deletedMark", v);
                MZGramConfig.deletedMark = v;
                changed = true;
            }
            if (json.has("edited_mark")) {
                String v = json.optString("edited_mark", MZGramConfig.DEFAULT_EDITED_MARK);
                ed.putString("editedMark", v);
                MZGramConfig.editedMark = v;
                changed = true;
            }
            if (json.has("ghost_mode")) {
                boolean v = json.optBoolean("ghost_mode", false);
                ed.putBoolean("ghostMode", v);
                MZGramConfig.ghostMode = v;
                changed = true;
            }
            if (json.has("save_deleted")) {
                boolean v = json.optBoolean("save_deleted", true);
                ed.putBoolean("saveDeletedMessages", v);
                MZGramConfig.saveDeletedMessages = v;
                changed = true;
            }
            if (changed) {
                ed.apply();
            }

            String notice = json.optString("notice", "");
            if (!notice.isEmpty() && !notice.equals(prefs.getString("bdtelLastNotice", ""))) {
                prefs.edit().putString("bdtelLastNotice", notice).apply();
                final String text = notice;
                new Handler(Looper.getMainLooper()).post(() -> {
                    try {
                        Toast.makeText(ctx, text, Toast.LENGTH_LONG).show();
                    } catch (Throwable ignore) {
                    }
                });
            }
        } catch (Throwable e) {
            Log.e(TAG, "apply failed", e);
        }
    }
}
